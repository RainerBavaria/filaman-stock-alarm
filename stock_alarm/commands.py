"""Telegram-Befehle – deutsch und englisch, beide Namen funktionieren immer:

/status · /bestand = /stock · /hersteller = /brands · /spulen = /spools
/pause · /weiter = /resume · /hilfe = /help

Ein Daemon-Thread pro Worker holt per Long-Polling (getUpdates) neue Nachrichten
ab – das klappt ohne Portfreigabe. Per Datei-Lock arbeitet nur ein Worker, denn
Telegram erlaubt nur einen gleichzeitigen getUpdates-Abruf. Antworten gehen
ausschliesslich an den eingetragenen Chat; andere Chats werden nur gemerkt
(fuer "Chat finden"), aber nie beantwortet.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import re
import threading
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.plugin import InstalledPlugin

from . import i18n
from . import service as s

logger = s.logger
tr = i18n.tr

THREAD_NAME = "stock_alarm-telegram"
POLL_TIMEOUT = 25          # Sekunden Long-Polling pro Anfrage
ERROR_PAUSE = 30           # Wartezeit nach Fehlern (z. B. 409 Conflict)
IDLE_PAUSE = 15            # Wartezeit, wenn Befehle aus sind
MAX_ROWS = 80              # max. Zeilen bei /bestand ohne Suchbegriff


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------

def _fmt_dt(dt: datetime, cfg: s.Config, lang: str) -> str:
    return i18n.fmt_dt(lang, dt.astimezone(ZoneInfo(cfg.timezone)))


def _matches(item: dict[str, Any], words: list[str], fields: tuple[str, ...]) -> bool:
    haystack = " ".join(str(item.get(f) or "") for f in fields).lower()
    return all(w in haystack for w in words)


def _filament_line(f: dict[str, Any], lang: str) -> str:
    grouped = bool(f.get("group"))
    low = not grouped and f["min_g"] and f["total_g"] < f["min_g"]
    line = f"{'⚠️' if low else '•'} {s._item_title(f)}: {s._g(f['total_g'], lang)}"
    if grouped:
        line += tr(lang, "stock.in_group", name=html.escape(f["group"]))
    elif f["min_g"]:
        line += tr(lang, "stock.min", min=s._g(f["min_g"], lang))
    if f["spool_count"] != 1:
        line += tr(lang, "stock.spools", n=f["spool_count"])
    return line


def parse_duration(text: str) -> timedelta | None:
    """'3d', '12h', '2w', '90m', '3' (= Tage). Ungueltig -> None."""
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*([mhdtw]?)\w*", text.strip().lower())
    if not m:
        return None
    value = float(m.group(1).replace(",", "."))
    unit = m.group(2) or "d"
    minutes = {"m": 1, "h": 60, "d": 1440, "t": 1440, "w": 10080}[unit] * value
    if minutes <= 0 or minutes > 60 * 24 * 365:
        return None
    return timedelta(minutes=minutes)


# --------------------------------------------------------------------------
# Befehle
# --------------------------------------------------------------------------

async def cmd_status(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    now = s._now()
    items = await s.find_low_stock(db, cfg.include_low_spools)
    pause = s.paused_until(now)
    if pause:
        footer = (tr(lang, "status.paused_until", when=_fmt_dt(pause, cfg, lang)) if pause.year < 9000
                  else tr(lang, "status.paused_forever"))
    elif not cfg.enabled:
        footer = tr(lang, "status.disabled")
    else:
        nxt = s.next_due(cfg, s.load_state(), now)
        footer = tr(lang, "status.next", when=_fmt_dt(nxt, cfg, lang)) if nxt else tr(lang, "status.no_slot")
    if not items:
        return [f"{tr(lang, 'msg.all_ok')}\n\n<i>{footer}</i>"]
    messages = s.build_messages(items, cfg, title=tr(lang, "list.title_status"), lang=lang)
    messages[-1] += f"\n\n<i>{footer}</i>"
    return messages


async def cmd_bestand(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    words = [w.lower() for w in args]
    query = html.escape(" ".join(args))
    filaments = await s.list_filaments(db)
    fields = ("manufacturer", "designation", "color_name", "material_type")
    hits = [f for f in filaments if _matches(f, words, fields)]
    if words:
        title = tr(lang, "stock.title_search", q=query)
    else:
        hits = [f for f in hits if f["total_g"] > 0 or f["min_g"]]
        title = tr(lang, "stock.title_all")
    if not hits:
        return [tr(lang, "stock.none", q=query)]
    hits.sort(key=lambda f: (f["manufacturer"].lower(), f["designation"].lower(), str(f["color_name"] or "").lower()))
    total = sum(f["total_g"] for f in hits)
    lines = [title, tr(lang, "stock.summary", n=len(hits), s=i18n.plural(lang, len(hits)), total=s._g(total, lang)),
             tr(lang, "stock.note"), ""]
    lines += [_filament_line(f, lang) for f in hits[:MAX_ROWS]]
    if len(hits) > MAX_ROWS:
        lines += ["", tr(lang, "stock.more", n=len(hits) - MAX_ROWS)]
    return s.chunk_lines(lines)


async def cmd_hersteller(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    filaments = await s.list_filaments(db)
    if args:
        words = [w.lower() for w in args]
        hits = [f for f in filaments if _matches(f, words, ("manufacturer",))]
        if not hits:
            names = sorted({f["manufacturer"] for f in filaments}, key=str.lower)
            return [tr(lang, "brand.none", q=html.escape(" ".join(args)), names=html.escape(", ".join(names)))]
        hits.sort(key=lambda f: (f["manufacturer"].lower(), f["material_type"] or "", f["designation"].lower()))
        lines: list[str] = []
        for name in sorted({f["manufacturer"] for f in hits}, key=str.lower):
            group = [f for f in hits if f["manufacturer"] == name]
            lines.append(tr(lang, "brand.group", name=html.escape(name), n=len(group),
                            s=i18n.plural(lang, len(group)), total=s._g(sum(f["total_g"] for f in group), lang)))
            lines += [_filament_line(f, lang) for f in group] + [""]
        return s.chunk_lines(lines)

    groups: dict[str, list[dict[str, Any]]] = {}
    for f in filaments:
        groups.setdefault(f["manufacturer"], []).append(f)
    lines = [tr(lang, "brand.title"), ""]
    for name in sorted(groups, key=str.lower):
        group = groups[name]
        low = sum(1 for f in group if not f.get("group") and f["min_g"] and f["total_g"] < f["min_g"])
        line = tr(lang, "brand.line", name=html.escape(name), n=len(group), s=i18n.plural(lang, len(group)),
                  total=s._g(sum(f["total_g"] for f in group), lang))
        if low:
            line += tr(lang, "brand.low", n=low)
        lines.append(line)
    lines += ["", tr(lang, "brand.details")]
    return s.chunk_lines(lines)


async def cmd_spulen(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    """Fast leere Spulen in Gebrauch + leere, noch nicht archivierte Spulen."""
    low = [i for i in await s.find_low_stock(db, True) if i["kind"] == "spool"]
    empty = await s.find_empty_spools(db)
    if not low and not empty:
        return [tr(lang, "spools.none")]
    lines: list[str] = []
    if low:
        lines += [tr(lang, "spools.title", n=len(low), s=i18n.plural(lang, len(low), "spool.plural")), ""]
        lines += [tr(lang, "list.spool_line", id=i["spool_id"], title=s._item_title(i), left=s._g(i["total_g"], lang))
                  for i in low]
    else:
        lines.append(tr(lang, "spools.no_low"))
    if empty:
        lines += ["", tr(lang, "spools.empty_title", n=len(empty), s=i18n.plural(lang, len(empty), "spool.plural")), ""]
        lines += [tr(lang, "spools.empty_line", id=i["spool_id"], title=s._item_title(i), left=s._g(i["total_g"], lang))
                  for i in empty]
        lines += ["", tr(lang, "spools.empty_hint")]
    return s.chunk_lines(lines)


async def cmd_pause(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    if not args:
        s.update_poll(paused_until=datetime(9999, 1, 1, tzinfo=s.timezone.utc).isoformat())
        return [tr(lang, "pause.forever")]
    duration = parse_duration(" ".join(args))
    if duration is None:
        return [tr(lang, "pause.bad")]
    until = s._now() + duration
    s.update_poll(paused_until=until.isoformat())
    return [tr(lang, "pause.until", when=_fmt_dt(until, cfg, lang))]


async def cmd_weiter(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    was_paused = s.paused_until() is not None
    s.update_poll(paused_until=None)
    s.reset_schedule_marker()   # verpasste Termine nicht nachholen
    return [tr(lang, "resume.done" if was_paused else "resume.none")]


async def cmd_hilfe(db, cfg: s.Config, args: list[str], lang: str) -> list[str]:
    return [tr(lang, "cmd.help")]


COMMANDS = {
    "status": cmd_status,
    "bestand": cmd_bestand, "stock": cmd_bestand, "suche": cmd_bestand, "search": cmd_bestand,
    "hersteller": cmd_hersteller, "brands": cmd_hersteller, "brand": cmd_hersteller, "manufacturer": cmd_hersteller,
    "spulen": cmd_spulen, "spule": cmd_spulen, "spools": cmd_spulen,
    "pause": cmd_pause,
    "weiter": cmd_weiter, "fortsetzen": cmd_weiter, "resume": cmd_weiter,
    "hilfe": cmd_hilfe, "help": cmd_hilfe, "start": cmd_hilfe,
}


def parse_command(text: str) -> tuple[str, list[str]] | None:
    """'/bestand@MeinBot Sunlu PETG' -> ('bestand', ['Sunlu', 'PETG'])."""
    text = (text or "").strip()
    if not text.startswith("/"):
        return None
    head, *args = text.split()
    name = head[1:].split("@", 1)[0].lower()
    return name, args


async def handle_updates(updates: list[dict[str, Any]], cfg: s.Config) -> list[tuple[str, list[str]]]:
    """Updates verarbeiten; liefert die Antworten als (chat_id, nachrichten)."""
    replies: list[tuple[str, list[str]]] = []
    seen = {c["id"]: c for c in s.load_poll().get("seen_chats") or []}
    engine = s.make_engine()
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            lang = await s.resolve_lang(db, cfg)
            for update in updates:
                msg = update.get("message") or update.get("channel_post")
                if not msg or "chat" not in msg:
                    continue
                info = s.chat_info(msg["chat"])
                seen[info["id"]] = info
                if info["id"] != cfg.chat_id or not cfg.commands_enabled:
                    continue   # fremde Chats nie beantworten
                parsed = parse_command(msg.get("text", ""))
                if not parsed:
                    continue
                name, args = parsed
                handler = COMMANDS.get(name)
                if handler is None:
                    replies.append((info["id"], [tr(lang, "cmd.unknown", name=html.escape(name))]))
                    continue
                try:
                    replies.append((info["id"], await handler(db, cfg, args, lang)))
                except Exception:
                    logger.exception("Bestandsalarm: Befehl /%s fehlgeschlagen", name)
                    await db.rollback()
                    replies.append((info["id"], [tr(lang, "cmd.failed")]))
    finally:
        await engine.dispose()
    s.update_poll(seen_chats=list(seen.values())[-10:])
    return replies


async def _context(cfg: s.Config) -> tuple[bool, str]:
    """(Plugin aktiv?, Sprache)"""
    engine = s.make_engine()
    try:
        async with async_sessionmaker(engine)() as db:
            active = await db.scalar(
                select(InstalledPlugin.is_active).where(InstalledPlugin.plugin_key == s.PLUGIN_KEY)
            )
            return active is not False, await s.resolve_lang(db, cfg)
    finally:
        await engine.dispose()


# --------------------------------------------------------------------------
# Empfangs-Thread
# --------------------------------------------------------------------------

class Poller(threading.Thread):
    def __init__(self) -> None:
        super().__init__(name=THREAD_NAME, daemon=True)
        self.stop_event = threading.Event()
        self.lock = s.FileLock(s.STORE_DIR / "telegram.lock")
        self._last_error = ""

    def _register_commands(self, token: str, lang: str) -> None:
        """Befehlsmenue in der aktuellen Sprache setzen (erneut bei Token-/Sprachwechsel)."""
        digest = hashlib.sha256(f"{token}|{lang}|{i18n.MENU[lang]}".encode()).hexdigest()[:16]
        if s.load_poll().get("commands_registered") == digest:
            return
        try:
            s._telegram_call(token, "setMyCommands", {
                "commands": [{"command": c, "description": d} for c, d in i18n.MENU[lang]],
            })
            s.update_poll(commands_registered=digest)
        except s.TelegramError as exc:
            logger.warning("Bestandsalarm: Befehlsmenü nicht gesetzt: %s", exc)

    def _cycle(self) -> float:
        """Ein Abruf. Liefert die Wartezeit bis zum naechsten Abruf."""
        cfg = s.load_config()
        if not (cfg.commands_enabled and cfg.bot_token and cfg.chat_id):
            return IDLE_PAUSE
        if not self.lock.acquire():
            return IDLE_PAUSE
        active, lang = asyncio.run(_context(cfg))
        if not active:
            return IDLE_PAUSE
        if s.load_poll().get("bot") != s.bot_id(cfg.bot_token):
            s.reset_bot_state(cfg.bot_token)   # neuer Bot: alter Offset gilt nicht
        self._register_commands(cfg.bot_token, lang)
        offset = s.load_poll().get("offset")
        payload: dict[str, Any] = {"timeout": POLL_TIMEOUT, "allowed_updates": ["message", "channel_post"]}
        if offset:
            payload["offset"] = offset
        try:
            updates = s._telegram_call(cfg.bot_token, "getUpdates", payload, timeout=POLL_TIMEOUT + 15) or []
        except s.TelegramError as exc:
            if str(exc) != self._last_error:
                logger.warning("Bestandsalarm: Telegram-Befehle nicht abrufbar: %s", exc)
                self._last_error = str(exc)
            return ERROR_PAUSE
        self._last_error = ""
        if not updates:
            return 0
        # Offset zuerst speichern: ein Befehl wird nie doppelt ausgefuehrt.
        s.update_poll(offset=max(u["update_id"] for u in updates) + 1)
        replies = asyncio.run(handle_updates(updates, cfg))
        for chat_id, messages in replies:
            try:
                s.send_sync(cfg.bot_token, chat_id, messages)
            except s.TelegramError as exc:
                logger.warning("Bestandsalarm: Antwort fehlgeschlagen: %s", exc)
        return 0

    def run(self) -> None:
        if self.stop_event.wait(s.FIRST_CHECK_DELAY):
            return
        try:
            while not self.stop_event.is_set():
                if not (s.PLUGIN_DIR / "plugin.json").is_file():
                    break
                try:
                    wait = self._cycle()
                except Exception:
                    logger.exception("Bestandsalarm: Fehler beim Befehlsempfang")
                    wait = ERROR_PAUSE
                if wait:
                    self.stop_event.wait(wait)
        finally:
            self.lock.release()


def start_poller() -> None:
    s.stop_threads(THREAD_NAME)
    Poller().start()
