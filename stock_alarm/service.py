"""Bestandsalarm: Konfiguration, Bestandsabfrage, Telegram-Versand und Zeitplaner.

Der Zeitplaner laeuft als Daemon-Thread in jedem Gunicorn-Worker. Per
Datei-Lock (flock) arbeitet immer nur einer davon; faellt dieser Worker weg,
uebernimmt ein anderer automatisch. Konfiguration und Versandstatus liegen
unter <DATA_DIR>/plugin-data/stock_alarm/ und ueberstehen damit Updates des
Plugins und des Containers.
"""

from __future__ import annotations

import asyncio
import contextlib
import fcntl
import hashlib
import html
import json
import logging
import os
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict, field
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import DATA_DIR, settings
from app.models.filament import Filament, Manufacturer
from app.models.plugin import InstalledPlugin
from app.models.spool import Spool, SpoolStatus
from app.models.user import User

from . import i18n

class _PluginLogger:
    """FilaMans Alembic-Migration (logging.fileConfig) deaktiviert beim Start alle
    bereits angelegten Logger. Darum vor jeder Ausgabe wieder einschalten."""

    def __getattr__(self, name: str):
        log = logging.getLogger("stock_alarm")
        log.disabled = False
        return getattr(log, name)


logger = _PluginLogger()

PLUGIN_KEY = "stock_alarm"
PLUGIN_DIR = Path(__file__).resolve().parent
STORE_DIR = DATA_DIR / "plugin-data" / PLUGIN_KEY
CONFIG_FILE = STORE_DIR / "config.json"
STATE_FILE = STORE_DIR / "state.json"
GROUPS_FILE = STORE_DIR / "groups.json"  # Ersatzgruppen
POLL_FILE = STORE_DIR / "telegram.json"   # Bot-Befehle: Offset, gesehene Chats, Pause
LOCK_FILE = STORE_DIR / "scheduler.lock"

CHECK_SECONDS = 60          # wie oft der Bestand geprueft wird
FIRST_CHECK_DELAY = 45      # Wartezeit nach dem Start (Startphase/Preflight abwarten)
TELEGRAM_LIMIT = 3900       # Telegram erlaubt 4096 Zeichen pro Nachricht

_file_lock = threading.Lock()


# --------------------------------------------------------------------------
# Konfiguration
# --------------------------------------------------------------------------

DAY_SETS: dict[str, frozenset[int]] = {
    "daily": frozenset(range(7)),
    "weekdays": frozenset(range(5)),
    "weekend": frozenset({5, 6}),
    "mon": frozenset({0}), "tue": frozenset({1}), "wed": frozenset({2}), "thu": frozenset({3}),
    "fri": frozenset({4}), "sat": frozenset({5}), "sun": frozenset({6}),
}


@dataclass
class Config:
    enabled: bool = False
    bot_token: str = ""
    chat_id: str = ""
    # Feste Sendezeiten: [{"days": "daily"|"weekdays"|"weekend"|"mon".."sun", "time": "HH:MM"}]
    schedules: list = field(default_factory=lambda: [{"days": "daily", "time": "08:00"}])
    notify_immediately: bool = True
    notify_all_clear: bool = False
    include_low_spools: bool = False
    quiet_start: str = ""       # "22:00" – leer = keine Ruhezeit
    quiet_end: str = ""         # "07:00"
    timezone: str = "Europe/Berlin"
    filaman_url: str = ""       # Basis-URL fuer Links in der Nachricht
    commands_enabled: bool = True   # Bot-Befehle wie /status beantworten
    language: str = "auto"          # Telegram-Sprache: auto (= FilaMan-Sprache des Einrichters), de, en
    owner_user_id: int | None = None  # wer den Alarm zuletzt gespeichert hat

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Config":
        cfg = cls()
        for key, value in (data or {}).items():
            if hasattr(cfg, key):
                setattr(cfg, key, value)
        return cfg.normalized()

    def normalized(self) -> "Config":
        self.enabled = bool(self.enabled)
        self.bot_token = str(self.bot_token or "").strip()
        self.chat_id = str(self.chat_id or "").strip()
        cleaned, seen = [], set()
        for entry in self.schedules if isinstance(self.schedules, list) else []:
            if not isinstance(entry, dict):
                continue
            days = str(entry.get("days") or "").strip().lower()
            hhmm = _clean_hhmm(entry.get("time"))
            if days in DAY_SETS and hhmm and (days, hhmm) not in seen:
                seen.add((days, hhmm))
                cleaned.append({"days": days, "time": hhmm})
        self.schedules = cleaned[:20]
        self.notify_immediately = bool(self.notify_immediately)
        self.notify_all_clear = bool(self.notify_all_clear)
        self.include_low_spools = bool(self.include_low_spools)
        self.commands_enabled = bool(self.commands_enabled)
        self.language = self.language if self.language in ("auto", *i18n.SUPPORTED) else "auto"
        try:
            self.owner_user_id = int(self.owner_user_id) if self.owner_user_id else None
        except (TypeError, ValueError):
            self.owner_user_id = None
        self.quiet_start = _clean_hhmm(self.quiet_start)
        self.quiet_end = _clean_hhmm(self.quiet_end)
        self.timezone = str(self.timezone or "Europe/Berlin").strip()
        try:
            ZoneInfo(self.timezone)
        except (ZoneInfoNotFoundError, ValueError):
            self.timezone = "Europe/Berlin"
        self.filaman_url = str(self.filaman_url or "").strip().rstrip("/")
        if self.filaman_url and not self.filaman_url.startswith(("http://", "https://")):
            self.filaman_url = "http://" + self.filaman_url
        return self

    @property
    def ready(self) -> bool:
        return bool(self.enabled and self.bot_token and self.chat_id)

    def public(self) -> dict[str, Any]:
        """Konfiguration fuer die Oberflaeche – ohne den Bot-Token im Klartext."""
        data = asdict(self)
        token = data.pop("bot_token")
        data["has_token"] = bool(token)
        data["token_hint"] = ("…" + token[-4:]) if len(token) > 8 else ""
        return data


def _clean_hhmm(value: Any) -> str:
    value = str(value or "").strip()
    if not value:
        return ""
    try:
        parsed = datetime.strptime(value, "%H:%M")
    except ValueError:
        return ""
    return parsed.strftime("%H:%M")


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, data: dict[str, Any], *, private: bool = False) -> None:
    STORE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    if private:
        with contextlib.suppress(OSError):
            os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def load_config() -> Config:
    with _file_lock:
        return Config.from_dict(_read_json(CONFIG_FILE))


def save_config(cfg: Config) -> Config:
    cfg = cfg.normalized()
    with _file_lock:
        _write_json(CONFIG_FILE, asdict(cfg), private=True)
    return cfg


def load_state() -> dict[str, Any]:
    with _file_lock:
        return _read_json(STATE_FILE)


def save_state(state: dict[str, Any]) -> None:
    with _file_lock:
        _write_json(STATE_FILE, state)


# --------------------------------------------------------------------------
# Ersatzgruppen: austauschbare Filamente mit gemeinsamem Mindestbestand
# --------------------------------------------------------------------------

def load_groups() -> list[dict[str, Any]]:
    with _file_lock:
        data = _read_json(GROUPS_FILE)
    return [g for g in data.get("groups") or [] if isinstance(g, dict)]


class GroupError(ValueError):
    """Ungueltige Gruppe; key ist ein i18n-Schluessel."""

    def __init__(self, key: str, **kw: Any) -> None:
        self.key, self.kw = key, kw
        super().__init__(key)


def normalize_groups(raw: list[dict[str, Any]], valid_ids: set[int]) -> list[dict[str, Any]]:
    groups: list[dict[str, Any]] = []
    used: dict[int, str] = {}
    next_id = max([int(g.get("id") or 0) for g in raw if str(g.get("id") or "").isdigit()] + [0]) + 1
    for g in raw:
        name = str(g.get("name") or "").strip()[:60]
        if not name:
            raise GroupError("err.group_name")
        try:
            min_g = float(g.get("min_g") or 0)
        except (TypeError, ValueError):
            min_g = 0.0
        min_g = max(min_g, 0.0)
        members: list[int] = []
        for m in g.get("members") or []:
            try:
                fid = int(m)
            except (TypeError, ValueError):
                continue
            if fid not in valid_ids or fid in members:
                continue
            if fid in used:
                raise GroupError("err.group_dup", id=fid, a=used[fid], b=name)
            used[fid] = name
            members.append(fid)
        gid = g.get("id")
        if not str(gid or "").isdigit():
            gid, next_id = next_id, next_id + 1
        groups.append({"id": int(gid), "name": name, "min_g": min_g, "members": members})
    return groups


def save_groups(groups: list[dict[str, Any]]) -> None:
    with _file_lock:
        _write_json(GROUPS_FILE, {"groups": groups})


def group_by_filament(groups: list[dict[str, Any]] | None = None) -> dict[int, dict[str, Any]]:
    return {fid: g for g in (groups if groups is not None else load_groups()) for fid in g["members"]}


def load_poll() -> dict[str, Any]:
    with _file_lock:
        return _read_json(POLL_FILE)


def update_poll(**changes: Any) -> dict[str, Any]:
    with _file_lock:
        data = _read_json(POLL_FILE)
        for key, value in changes.items():
            if value is None:
                data.pop(key, None)
            else:
                data[key] = value
        _write_json(POLL_FILE, data)
        return data


def bot_id(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()[:16] if token else ""


def reset_bot_state(token: str) -> None:
    """Update-IDs (offset) und gesehene Chats gehoeren zu einem Bot: bei
    Tokenwechsel verwerfen, sonst gehen Befehle an den neuen Bot verloren."""
    update_poll(bot=bot_id(token) or None, offset=None, seen_chats=None)


def paused_until(now: datetime | None = None) -> datetime | None:
    """Ende der Pause (per /pause), oder None wenn nicht pausiert."""
    until = _parse_dt(load_poll().get("paused_until"))
    if until and until > (now or _now()):
        return until
    return None


# --------------------------------------------------------------------------
# Bestandsabfrage (gleiche Regeln wie das FilaMan-Dashboard)
# --------------------------------------------------------------------------

async def resolve_lang(db: AsyncSession, cfg: Config) -> str:
    """Sprache fuer Telegram: fest eingestellt, sonst die FilaMan-Sprache des Einrichters."""
    if cfg.language in i18n.SUPPORTED:
        return cfg.language
    lang = None
    if cfg.owner_user_id:
        lang = await db.scalar(select(User.language).where(User.id == cfg.owner_user_id))
    if not lang:   # aeltere Installation: erster Benutzer (meist der Admin)
        lang = await db.scalar(select(User.language).order_by(User.id).limit(1))
    return i18n.norm(lang)


def stock_weight():
    """Bestandsgewicht einer Spule wie im FilaMan-Dashboard (ab 3.x):
    gespeichertes Restgewicht; fehlt es bei einer neuen Spule, das Netto-Gewicht
    des Filaments (raw_material_weight_g). Sonst 0. Braucht Joins auf Filament
    und SpoolStatus."""
    inferred = and_(
        Spool.remaining_weight_g.is_(None),
        SpoolStatus.key == "new",
        Filament.raw_material_weight_g > 0,
    )
    return func.coalesce(
        case((inferred, Filament.raw_material_weight_g), else_=Spool.remaining_weight_g), 0
    )


def _counted_spools():
    # Summe der Bestandsgewichte aller Spulen ohne archived/empty.
    return (
        select(
            Spool.filament_id.label("filament_id"),
            func.coalesce(func.sum(stock_weight()), 0).label("total"),
            func.count(Spool.id).label("spool_count"),
        )
        .join(SpoolStatus, Spool.status_id == SpoolStatus.id)
        .join(Filament, Spool.filament_id == Filament.id)
        .where(SpoolStatus.key.notin_(("archived", "empty")))
        .group_by(Spool.filament_id)
        .subquery()
    )


async def list_filaments(db: AsyncSession) -> list[dict[str, Any]]:
    """Alle Filamente mit Gesamtbestand und Mindestbestand (fuer die Tabelle)."""
    counted = _counted_spools()
    total = func.coalesce(counted.c.total, 0)
    rows = await db.execute(
        select(
            Filament.id,
            Filament.designation,
            Filament.material_type,
            Filament.manufacturer_color_name,
            Manufacturer.name,
            total.label("total"),
            func.coalesce(counted.c.spool_count, 0).label("spool_count"),
            Filament.low_stock_threshold_g,
            Filament.is_discontinued,
        )
        .join(Manufacturer, Filament.manufacturer_id == Manufacturer.id)
        .outerjoin(counted, counted.c.filament_id == Filament.id)
        .order_by(Manufacturer.name, Filament.designation, Filament.id)
    )
    by_fil = group_by_filament()
    return [
        {
            "id": r[0],
            "designation": r[1],
            "material_type": r[2],
            "color_name": r[3],
            "manufacturer": r[4],
            "total_g": round(float(r[5] or 0), 1),
            "spool_count": int(r[6] or 0),
            "min_g": float(r[7]) if r[7] else None,
            "discontinued": bool(r[8]),
            "group": by_fil[r[0]]["name"] if r[0] in by_fil else None,
            "group_id": by_fil[r[0]]["id"] if r[0] in by_fil else None,
        }
        for r in rows.all()
    ]


async def find_empty_spools(db: AsyncSession) -> list[dict[str, Any]]:
    """Leere, aber noch nicht archivierte Spulen: Status 'empty' oder 0 g Restgewicht."""
    rows = await db.execute(
        select(
            Spool.id,
            Filament.id,
            Filament.designation,
            Filament.material_type,
            Filament.manufacturer_color_name,
            Manufacturer.name,
            Spool.remaining_weight_g,
            SpoolStatus.key,
        )
        .join(Filament, Spool.filament_id == Filament.id)
        .join(Manufacturer, Filament.manufacturer_id == Manufacturer.id)
        .join(SpoolStatus, Spool.status_id == SpoolStatus.id)
        .where(SpoolStatus.key != "archived")
        .where((SpoolStatus.key == "empty") | (Spool.remaining_weight_g <= 0))
        .order_by(Manufacturer.name, Filament.designation, Spool.id)
    )
    return [
        {
            "key": f"e{r[0]}",
            "kind": "empty_spool",
            "spool_id": r[0],
            "filament_id": r[1],
            "designation": r[2],
            "material_type": r[3],
            "color_name": r[4],
            "manufacturer": r[5],
            "total_g": max(float(r[6] or 0), 0.0),
            "status": r[7],
        }
        for r in rows.all()
    ]


async def find_low_stock(db: AsyncSession, include_spools: bool = False) -> list[dict[str, Any]]:
    groups = load_groups()
    grouped_ids = list(group_by_filament(groups))
    counted = _counted_spools()
    total = func.coalesce(counted.c.total, 0)
    query = (
        select(
            Filament.id,
            Filament.designation,
            Filament.material_type,
            Filament.manufacturer_color_name,
            Manufacturer.name,
            total.label("total"),
            Filament.low_stock_threshold_g,
            func.coalesce(counted.c.spool_count, 0).label("spool_count"),
        )
        .join(Manufacturer, Filament.manufacturer_id == Manufacturer.id)
        .outerjoin(counted, counted.c.filament_id == Filament.id)
        .where(Filament.low_stock_threshold_g.isnot(None))
        .where(Filament.low_stock_threshold_g > 0)
        .where(total < Filament.low_stock_threshold_g)
        .order_by(total / Filament.low_stock_threshold_g, Filament.id)
    )
    if grouped_ids:   # Gruppenmitglieder zaehlen nur ueber ihre Gruppe
        query = query.where(Filament.id.notin_(grouped_ids))
    rows = await db.execute(query)
    items: list[dict[str, Any]] = [
        {
            "key": f"f{r[0]}",
            "kind": "filament",
            "filament_id": r[0],
            "designation": r[1],
            "material_type": r[2],
            "color_name": r[3],
            "manufacturer": r[4],
            "total_g": round(float(r[5] or 0), 1),
            "min_g": float(r[6]),
            "spool_count": int(r[7] or 0),
        }
        for r in rows.all()
    ]

    if groups:
        fil = {f["id"]: f for f in await list_filaments(db)}
        for g in groups:
            members = [fil[i] for i in g["members"] if i in fil]
            if not g["min_g"] or not members:
                continue
            total_g = round(sum(m["total_g"] for m in members), 1)
            if total_g < g["min_g"]:
                items.append({
                    "key": f"g{g['id']}",
                    "kind": "group",
                    "group_id": g["id"],
                    "name": g["name"],
                    "total_g": total_g,
                    "min_g": float(g["min_g"]),
                    "spool_count": sum(m["spool_count"] for m in members),
                    "members": [
                        {k: m[k] for k in ("id", "manufacturer", "designation", "color_name", "material_type", "total_g")}
                        for m in members
                    ],
                })
        items.sort(key=lambda i: (i["total_g"] / i["min_g"] if i["min_g"] else 0, i["key"]))

    if include_spools:
        spool_rows = await db.execute(
            select(
                Spool.id,
                Filament.id,
                Filament.designation,
                Filament.material_type,
                Filament.manufacturer_color_name,
                Manufacturer.name,
                Spool.remaining_weight_g,
                Spool.low_weight_threshold_g,
            )
            .join(Filament, Spool.filament_id == Filament.id)
            .join(Manufacturer, Filament.manufacturer_id == Manufacturer.id)
            .join(SpoolStatus, Spool.status_id == SpoolStatus.id)
            .where(SpoolStatus.key.notin_(("archived", "empty")))
            .where(Spool.remaining_weight_g.isnot(None))
            .where(Spool.remaining_weight_g > 0)
            .where(Spool.remaining_weight_g <= Spool.low_weight_threshold_g)
            .order_by(Spool.remaining_weight_g.asc())
        )
        items += [
            {
                "key": f"s{r[0]}",
                "kind": "spool",
                "spool_id": r[0],
                "filament_id": r[1],
                "designation": r[2],
                "material_type": r[3],
                "color_name": r[4],
                "manufacturer": r[5],
                "total_g": round(float(r[6] or 0), 1),
                "min_g": float(r[7] or 0),
            }
            for r in spool_rows.all()
        ]
    return items


# --------------------------------------------------------------------------
# Nachricht & Telegram
# --------------------------------------------------------------------------

def _g(value: float, lang: str = "de") -> str:
    return i18n.grams(lang, value)


def _item_title(item: dict[str, Any]) -> str:
    name = f"{item['manufacturer']} {item['designation']}".strip()
    extra = ", ".join(x for x in (item.get("color_name"), item.get("material_type")) if x)
    text = f"<b>{html.escape(name)}</b>"
    if extra:
        text += f" ({html.escape(extra)})"
    return text


def build_messages(items: list[dict[str, Any]], cfg: Config, *, title: str | None = None,
                   lang: str = "de") -> list[str]:
    tr = i18n.tr
    filaments = [i for i in items if i["kind"] in ("filament", "group")]
    spools = [i for i in items if i["kind"] == "spool"]
    base = cfg.filaman_url or settings.public_url

    lines: list[str] = [title or tr(lang, "list.title"), ""]
    if filaments:
        n = len(filaments)
        lines.append(tr(lang, "list.count", n=n, s=i18n.plural(lang, n)))
        for item in filaments:
            missing = max(item["min_g"] - item["total_g"], 0)
            if item["kind"] == "group":
                title_html = f"👥 <b>{html.escape(item['name'])}</b> ({tr(lang, 'list.group_tag')})"
            else:
                title_html = _item_title(item)
                if base:
                    title_html = f'<a href="{html.escape(base)}/filaments/{item["filament_id"]}">{title_html}</a>'
            sc = item["spool_count"]
            lines.append(f"• {title_html}")
            lines.append(tr(lang, "list.line", total=_g(item["total_g"], lang), min=_g(item["min_g"], lang),
                            missing=_g(missing, lang),
                            spools=tr(lang, "list.spools", n=sc, s=i18n.plural(lang, sc, "spool.plural"))))
            if item["kind"] == "group":
                lines.append("   " + " · ".join(
                    html.escape(" ".join(x for x in (m["manufacturer"], m["designation"]) if x))
                    + (f" ({html.escape(m['color_name'])})" if m.get("color_name") else "")
                    + f" {_g(m['total_g'], lang)}"
                    for m in item["members"]
                ))
        lines.append("")
    if spools:
        n = len(spools)
        lines.append(tr(lang, "list.low_spools", n=n, s=i18n.plural(lang, n, "spool.plural")))
        for item in spools:
            lines.append(tr(lang, "list.spool_line", id=item["spool_id"], title=_item_title(item),
                            left=_g(item["total_g"], lang)))
        lines.append("")
    if base:
        lines.append(f'<a href="{html.escape(base)}/">{tr(lang, "list.open")}</a>')

    return chunk_lines(lines)


def chunk_lines(lines: list[str]) -> list[str]:
    """In Telegram-taugliche Nachrichten schneiden (an Zeilengrenzen)."""
    messages, current = [], ""
    for line in lines:
        if len(current) + len(line) + 1 > TELEGRAM_LIMIT and current:
            messages.append(current.rstrip())
            current = ""
        current += line + "\n"
    if current.strip():
        messages.append(current.rstrip())
    return messages


class TelegramError(Exception):
    """Fehler mit uebersetzbarem Text: key aus i18n.T plus Parameter."""

    def __init__(self, key: str, **kw: Any) -> None:
        self.key = key
        self.kw = kw
        super().__init__(i18n.tr("en", key, **kw))

    def render(self, lang: str) -> str:
        return i18n.tr(lang, self.key, **self.kw)

    def as_state(self) -> dict[str, Any]:
        return {"key": self.key, "kw": self.kw}


def render_error(err: Any, lang: str) -> str | None:
    """last_error aus dem Status (alt: Text, neu: dict) in der UI-Sprache."""
    if not err:
        return None
    if isinstance(err, dict) and err.get("key") in i18n.T:
        return i18n.tr(lang, err["key"], **(err.get("kw") or {}))
    return str(err)


def _telegram_call(token: str, method: str, payload: dict[str, Any], timeout: float = 20) -> Any:
    # urllib statt httpx: httpx loggt die URL – und damit den Bot-Token – im INFO-Log.
    url = f"https://api.telegram.org/bot{token}/{method}"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
        except (ValueError, OSError):
            raise TelegramError("err.http", code=exc.code) from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise TelegramError("err.unreachable", reason=str(reason)) from None
    if not body.get("ok"):
        if body.get("description"):
            raise TelegramError("err.telegram", reason=body["description"])
        raise TelegramError("err.unknown")
    return body.get("result")


def send_sync(token: str, chat_id: str, messages: list[str]) -> None:
    for text in messages:
        _telegram_call(token, "sendMessage", {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        })


async def send_telegram(cfg: Config, messages: list[str]) -> None:
    if not cfg.bot_token or not cfg.chat_id:
        raise TelegramError("err.missing")
    await asyncio.to_thread(send_sync, cfg.bot_token, cfg.chat_id, messages)


def chat_info(chat: dict[str, Any]) -> dict[str, Any]:
    name = chat.get("title") or " ".join(
        x for x in (chat.get("first_name"), chat.get("last_name")) if x
    ) or chat.get("username") or ""
    return {"id": str(chat["id"]), "name": name, "type": chat.get("type")}


async def detect_chats(token: str) -> list[dict[str, Any]]:
    """Chats aus den letzten Bot-Updates lesen (nachdem man dem Bot geschrieben hat)."""
    chats: dict[str, dict[str, Any]] = {}
    # Laeuft der Befehls-Empfang, holt er die Nachrichten ab und merkt sich die Chats –
    # aber nur fuer genau diesen Bot (neu eingegebener Token = andere Chats).
    poll = load_poll()
    if poll.get("bot") == bot_id(token):
        for chat in poll.get("seen_chats") or []:
            chats[chat["id"]] = chat
    try:
        result = await asyncio.to_thread(_telegram_call, token, "getUpdates", {"limit": 50, "timeout": 0})
    except TelegramError:
        if chats:
            return list(chats.values())
        raise
    for update in result or []:
        for key in ("message", "channel_post", "my_chat_member", "edited_message"):
            chat = (update.get(key) or {}).get("chat")
            if chat:
                chats[str(chat["id"])] = chat_info(chat)
    return list(chats.values())


# --------------------------------------------------------------------------
# Entscheidungslogik
# --------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_dt(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def in_quiet_hours(cfg: Config, now: datetime | None = None) -> bool:
    if not cfg.quiet_start or not cfg.quiet_end or cfg.quiet_start == cfg.quiet_end:
        return False
    local = (now or _now()).astimezone(ZoneInfo(cfg.timezone)).time()
    start = time.fromisoformat(cfg.quiet_start)
    end = time.fromisoformat(cfg.quiet_end)
    if start < end:
        return start <= local < end
    return local >= start or local < end   # ueber Mitternacht, z.B. 22:00–07:00


def _slots_between(cfg: Config, start: datetime, end: datetime) -> list[datetime]:
    """Alle Sendezeitpunkte (UTC) im Bereich [start, end]."""
    tz = ZoneInfo(cfg.timezone)
    day = start.astimezone(tz).date()
    last_day = end.astimezone(tz).date()
    slots: list[datetime] = []
    while day <= last_day:
        for entry in cfg.schedules:
            if day.weekday() in DAY_SETS[entry["days"]]:
                local = datetime.combine(day, time.fromisoformat(entry["time"]), tzinfo=tz)
                slot = local.astimezone(timezone.utc)
                if start <= slot <= end:
                    slots.append(slot)
        day += timedelta(days=1)
    return sorted(set(slots))


def latest_slot(cfg: Config, now: datetime) -> datetime | None:
    slots = _slots_between(cfg, now - timedelta(days=8), now)
    return slots[-1] if slots else None


def next_slot(cfg: Config, now: datetime) -> datetime | None:
    slots = _slots_between(cfg, now + timedelta(seconds=1), now + timedelta(days=8))
    return slots[0] if slots else None


def next_due(cfg: Config, state: dict[str, Any], now: datetime | None = None) -> datetime | None:
    now = now or _now()
    pending = due_slot(cfg, state, now)
    return pending or next_slot(cfg, now)


def due_slot(cfg: Config, state: dict[str, Any], now: datetime) -> datetime | None:
    """Faelliger, noch nicht abgearbeiteter Sendezeitpunkt – sonst None."""
    slot = latest_slot(cfg, now)
    done = _parse_dt(state.get("slot_done"))
    if slot is None or done is None or slot <= done:
        return None
    return slot


def reset_schedule_marker(now: datetime | None = None) -> None:
    """Nach dem Speichern: bereits vergangene Zeiten nicht nachtraeglich senden."""
    now = now or _now()
    cfg = load_config()
    state = load_state()
    slot = latest_slot(cfg, now)
    state["slot_done"] = (slot or now).isoformat()
    save_state(state)


def decide(cfg: Config, state: dict[str, Any], items: list[dict[str, Any]], now: datetime) -> str | None:
    """Liefert 'reminder', 'new', 'all_clear' oder None."""
    if in_quiet_hours(cfg, now):
        return None
    current = {i["key"] for i in items}
    notified = set(state.get("notified_keys") or [])
    if not items:
        if cfg.notify_all_clear and state.get("had_items"):
            return "all_clear"
        return None
    if due_slot(cfg, state, now):
        return "reminder"
    if cfg.notify_immediately and (current - notified):
        return "new"
    return None


async def run_check(db: AsyncSession, *, force: bool = False) -> dict[str, Any]:
    """Einen Pruefdurchlauf machen und bei Bedarf senden."""
    cfg = load_config()
    state = load_state()
    now = _now()
    lang = await resolve_lang(db, cfg)
    items = await find_low_stock(db, cfg.include_low_spools)
    current = {i["key"] for i in items}

    if "slot_done" not in state:   # erster Lauf: nicht rueckwirkend senden
        state["slot_done"] = (latest_slot(cfg, now) or now).isoformat()
    pending_slot = None if (force or in_quiet_hours(cfg, now)) else due_slot(cfg, state, now)

    # Wieder aufgefuellte Eintraege vergessen, damit ein erneutes Unterschreiten meldet.
    notified = set(state.get("notified_keys") or []) & current

    paused = paused_until(now) is not None
    reason = "manual" if force else (None if paused else decide(cfg, {**state, "notified_keys": list(notified)}, items, now) if cfg.ready else None)
    sent = False
    if reason in ("manual", "reminder", "new") and items:
        title = None
        if reason == "new":
            new_items = [i for i in items if i["key"] not in notified]
            title = i18n.tr(lang, "list.title_new")
            await send_telegram(cfg, build_messages(new_items, cfg, title=title, lang=lang))
        else:
            await send_telegram(cfg, build_messages(items, cfg, lang=lang))
        notified = current
        if reason != "new":
            state["last_sent_at"] = now.isoformat()
        sent = True
    elif reason == "manual":
        await send_telegram(cfg, [i18n.tr(lang, "msg.all_ok")])
        sent = True
    elif reason == "all_clear":
        await send_telegram(cfg, [i18n.tr(lang, "msg.all_clear")])
        sent = True

    if pending_slot is not None and cfg.ready:
        state["slot_done"] = pending_slot.isoformat()   # auch wenn nichts zu melden war
    if sent:
        state["last_message_at"] = now.isoformat()
        state["last_reason"] = reason
    state["notified_keys"] = sorted(notified)
    if items:
        state["had_items"] = True
    elif sent and reason in ("all_clear", "manual"):
        state["had_items"] = False
    elif cfg.ready and cfg.notify_all_clear and state.get("had_items") and (paused or in_quiet_hours(cfg, now)):
        pass   # Entwarnung steht noch aus: nach Ruhezeit/Pause senden
    else:
        state["had_items"] = False
    state["last_check_at"] = now.isoformat()
    state.pop("last_error", None)
    save_state(state)
    return {"sent": sent, "reason": reason, "items": items}


# --------------------------------------------------------------------------
# Zeitplaner (ein Daemon-Thread pro Worker, aktiv ist nur der Lock-Inhaber)
# --------------------------------------------------------------------------

def make_engine():
    """Eigene DB-Verbindung fuer Hintergrund-Threads (eigene Event-Loop)."""
    url = settings.database_url
    kwargs: dict[str, Any] = {"poolclass": NullPool}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    return create_async_engine(url, **kwargs)


class FileLock:
    """Nicht blockierender Datei-Lock: nur ein Worker-Prozess darf arbeiten."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.fd: int | None = None

    def acquire(self) -> bool:
        if self.fd is not None:
            return True
        try:
            STORE_DIR.mkdir(parents=True, exist_ok=True)
            fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        except OSError:
            return False
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self.fd = fd
        return True

    def release(self) -> None:
        if self.fd is not None:
            with contextlib.suppress(OSError):
                fcntl.flock(self.fd, fcntl.LOCK_UN)
                os.close(self.fd)
            self.fd = None


def plugin_active_sync() -> bool:
    async def check() -> bool:
        engine = make_engine()
        try:
            async with async_sessionmaker(engine)() as db:
                active = await db.scalar(
                    select(InstalledPlugin.is_active).where(InstalledPlugin.plugin_key == PLUGIN_KEY)
                )
                return active is not False
        finally:
            await engine.dispose()
    return asyncio.run(check())


def stop_threads(name: str) -> None:
    for thread in threading.enumerate():
        if thread.name == name and isinstance(getattr(thread, "stop_event", None), threading.Event):
            thread.stop_event.set()


class Scheduler(threading.Thread):
    THREAD_NAME = "stock_alarm-scheduler"

    def __init__(self) -> None:
        super().__init__(name=self.THREAD_NAME, daemon=True)
        self.stop_event = threading.Event()
        self._lock_fd: int | None = None

    def stop(self) -> None:
        self.stop_event.set()

    def _acquire(self) -> bool:
        if self._lock_fd is not None:
            return True
        try:
            STORE_DIR.mkdir(parents=True, exist_ok=True)
            fd = os.open(LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o644)
        except OSError:
            return False
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self._lock_fd = fd
        return True

    def _release(self) -> None:
        if self._lock_fd is not None:
            with contextlib.suppress(OSError):
                fcntl.flock(self._lock_fd, fcntl.LOCK_UN)
                os.close(self._lock_fd)
            self._lock_fd = None

    async def _tick(self) -> None:
        engine = make_engine()
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as db:
                active = await db.scalar(
                    select(InstalledPlugin.is_active).where(InstalledPlugin.plugin_key == PLUGIN_KEY)
                )
                if active is False:
                    return
                if not load_config().ready:
                    return
                try:
                    await run_check(db)
                except TelegramError as exc:
                    state = load_state()
                    state["last_error"] = exc.as_state()
                    state["last_check_at"] = _now().isoformat()
                    save_state(state)
                    logger.warning("Bestandsalarm: Versand fehlgeschlagen: %s", exc)
        finally:
            await engine.dispose()

    def run(self) -> None:
        if self.stop_event.wait(FIRST_CHECK_DELAY):
            return
        try:
            while not self.stop_event.is_set():
                if not (PLUGIN_DIR / "plugin.json").is_file():
                    break  # Plugin wurde deinstalliert
                if self._acquire():
                    try:
                        asyncio.run(self._tick())
                    except Exception:
                        logger.exception("Bestandsalarm: Pruefung fehlgeschlagen")
                self.stop_event.wait(CHECK_SECONDS)
        finally:
            self._release()


def start_scheduler() -> None:
    # Beim Neuladen des Plugins (Update/Reaktivierung) den alten Thread beenden.
    stop_threads(Scheduler.THREAD_NAME)
    Scheduler().start()
