"""Texte fuer Telegram-Nachrichten und API-Meldungen (Deutsch / Englisch).

Unbekannte Sprachen (z. B. Franzoesisch) fallen auf Englisch zurueck.
"""

from __future__ import annotations

from typing import Any

SUPPORTED = ("de", "en")
FALLBACK = "en"


def norm(lang: Any) -> str:
    lang = str(lang or "").strip().lower()[:2]
    return lang if lang in SUPPORTED else FALLBACK


T: dict[str, dict[str, str]] = {
    # ---- Listen-Nachricht ----
    "list.title": {
        "de": "⚠️ <b>FilaMan – Mindestbestand unterschritten</b>",
        "en": "⚠️ <b>FilaMan – below minimum stock</b>",
    },
    "list.title_new": {
        "de": "🔔 <b>FilaMan – neu unter Mindestbestand</b>",
        "en": "🔔 <b>FilaMan – newly below minimum stock</b>",
    },
    "list.title_status": {"de": "📋 <b>FilaMan – Status</b>", "en": "📋 <b>FilaMan – status</b>"},
    "list.count": {
        "de": "{n} Filament{s} unter Mindestbestand:",
        "en": "{n} filament{s} below minimum stock:",
    },
    "list.plural": {"de": "e", "en": "s"},
    "list.line": {
        "de": "   {total} von {min} – es fehlen {missing}{spools}",
        "en": "   {total} of {min} – {missing} missing{spools}",
    },
    "list.spools": {"de": ", {n} Spule{s}", "en": ", {n} spool{s}"},
    "spool.plural": {"de": "n", "en": "s"},
    "list.low_spools": {"de": "🧵 {n} fast leere Spule{s}:", "en": "🧵 {n} nearly empty spool{s}:"},
    "list.spool_line": {"de": "• #{id} {title} – noch {left}", "en": "• #{id} {title} – {left} left"},
    "list.open": {"de": "FilaMan öffnen", "en": "Open FilaMan"},
    "list.group_tag": {"de": "Ersatzgruppe", "en": "substitute group"},
    "stock.in_group": {"de": " · Gruppe „{name}“", "en": " · group “{name}”"},
    "err.group_name": {"de": "Jede Gruppe braucht einen Namen.", "en": "Every group needs a name."},
    "err.group_dup": {
        "de": "Filament #{id} ist schon in der Gruppe „{a}“ und kann nicht auch in „{b}“ sein.",
        "en": "Filament #{id} is already in group “{a}” and can't also be in “{b}”.",
    },
    "msg.all_ok": {
        "de": "✅ <b>FilaMan</b>: Alle überwachten Filamente liegen über ihrem Mindestbestand.",
        "en": "✅ <b>FilaMan</b>: All monitored filaments are above their minimum stock.",
    },
    "msg.all_clear": {
        "de": "✅ <b>FilaMan</b>: Alle überwachten Filamente liegen wieder über ihrem Mindestbestand.",
        "en": "✅ <b>FilaMan</b>: All monitored filaments are back above their minimum stock.",
    },
    "msg.test": {
        "de": "👋 <b>FilaMan Stock Alarm</b>: Die Verbindung funktioniert.",
        "en": "👋 <b>FilaMan Stock Alarm</b>: The connection works.",
    },
    # ---- Fehler ----
    "err.missing": {
        "de": "Bot-Token und Chat-ID müssen eingetragen sein.",
        "en": "Bot token and chat ID are required.",
    },
    "err.token_first": {"de": "Bitte zuerst den Bot-Token eintragen.", "en": "Please enter the bot token first."},
    "err.http": {"de": "Telegram antwortet mit HTTP {code}", "en": "Telegram responded with HTTP {code}"},
    "err.unreachable": {"de": "Telegram nicht erreichbar: {reason}", "en": "Telegram unreachable: {reason}"},
    "err.telegram": {"de": "Telegram-Fehler: {reason}", "en": "Telegram error: {reason}"},
    "err.unknown": {"de": "Unbekannter Telegram-Fehler", "en": "Unknown Telegram error"},
    # ---- Befehle ----
    "cmd.help": {
        "de": (
            "🤖 <b>FilaMan Stock Alarm – Befehle</b>\n\n"
            "/status – was gerade unter Mindestbestand ist\n"
            "/bestand <i>Suche</i> – Bestand anzeigen, mehrere Begriffe kombinierbar:\n"
            "    /bestand PLA · /bestand Sunlu · /bestand Bambu Jade\n"
            "/hersteller – alle Hersteller mit Gesamtbestand\n"
            "/hersteller <i>Name</i> – alle Filamente eines Herstellers\n"
            "/spulen – fast leere und leere (nicht archivierte) Spulen\n"
            "/pause <i>Dauer</i> – automatische Listen pausieren:\n"
            "    /pause 3d · /pause 12h · /pause 2w · /pause (bis /weiter)\n"
            "/weiter – Pause beenden\n"
            "/hilfe – diese Übersicht\n\n"
            "ℹ️ Überwacht werden nur Filamente mit eingetragenem Mindestbestand. "
            "Feld leer = kein Alarm (z. B. für Filamente, die du nicht nachkaufst)."
        ),
        "en": (
            "🤖 <b>FilaMan Stock Alarm – commands</b>\n\n"
            "/status – what is below minimum stock right now\n"
            "/stock <i>search</i> – show stock, terms can be combined:\n"
            "    /stock PLA · /stock Sunlu · /stock Bambu Jade\n"
            "/brands – all manufacturers with total stock\n"
            "/brands <i>name</i> – all filaments of one manufacturer\n"
            "/spools – nearly empty and empty (not archived) spools\n"
            "/pause <i>duration</i> – pause scheduled lists:\n"
            "    /pause 3d · /pause 12h · /pause 2w · /pause (until /resume)\n"
            "/resume – end the pause\n"
            "/help – this overview\n\n"
            "ℹ️ Only filaments with a minimum stock set are monitored. "
            "Empty field = no alert (e.g. for filaments you won't buy again)."
        ),
    },
    "cmd.unknown": {"de": "Unbekannter Befehl /{name} – siehe /hilfe", "en": "Unknown command /{name} – see /help"},
    "cmd.failed": {
        "de": "⚠️ Da ist etwas schiefgelaufen – Details im FilaMan-Log.",
        "en": "⚠️ Something went wrong – see the FilaMan log for details.",
    },
    "status.paused_until": {
        "de": "⏸ Automatische Listen pausiert bis {when}",
        "en": "⏸ Scheduled lists paused until {when}",
    },
    "status.paused_forever": {
        "de": "⏸ Automatische Listen pausiert (bis /weiter)",
        "en": "⏸ Scheduled lists paused (until /resume)",
    },
    "status.disabled": {"de": "Automatische Listen sind ausgeschaltet.", "en": "Scheduled lists are turned off."},
    "status.next": {"de": "Nächste Liste: {when}", "en": "Next list: {when}"},
    "status.no_slot": {"de": "Keine Sendezeit eingestellt.", "en": "No send time set."},
    "stock.title_search": {"de": "🔎 <b>Bestand „{q}“</b>", "en": "🔎 <b>Stock “{q}”</b>"},
    "stock.title_all": {"de": "📦 <b>Bestand – alle Filamente</b>", "en": "📦 <b>Stock – all filaments</b>"},
    "stock.summary": {"de": "{n} Filament{s}, zusammen {total}", "en": "{n} filament{s}, {total} in total"},
    "stock.note": {
        "de": "<i>Ohne „min“ = kein Mindestbestand, wird nicht überwacht.</i>",
        "en": "<i>No “min” = no minimum stock, not monitored.</i>",
    },
    "stock.none": {"de": "Nichts gefunden für „{q}“.", "en": "Nothing found for “{q}”."},
    "stock.more": {
        "de": "… und {n} weitere – Suche eingrenzen, z. B. /bestand Sunlu PLA",
        "en": "… and {n} more – narrow your search, e.g. /stock Sunlu PLA",
    },
    "stock.min": {"de": " / min {min}", "en": " / min {min}"},
    "stock.spools": {"de": " ({n} Spulen)", "en": " ({n} spools)"},
    "brand.title": {"de": "🏭 <b>Hersteller</b>", "en": "🏭 <b>Manufacturers</b>"},
    "brand.line": {
        "de": "• <b>{name}</b>: {n} Filament{s}, {total}",
        "en": "• <b>{name}</b>: {n} filament{s}, {total}",
    },
    "brand.low": {"de": " – ⚠️ {n} unter Minimum", "en": " – ⚠️ {n} below minimum"},
    "brand.details": {"de": "Details: /hersteller <i>Name</i>", "en": "Details: /brands <i>name</i>"},
    "brand.group": {
        "de": "🏭 <b>{name}</b> – {n} Filament{s}, {total}",
        "en": "🏭 <b>{name}</b> – {n} filament{s}, {total}",
    },
    "brand.none": {
        "de": "Kein Hersteller passt zu „{q}“.\n\nVorhanden: {names}",
        "en": "No manufacturer matches “{q}”.\n\nAvailable: {names}",
    },
    "spools.none": {"de": "✅ Keine fast leeren oder leeren Spulen.", "en": "✅ No nearly empty or empty spools."},
    "spools.no_low": {"de": "✅ Keine fast leeren Spulen in Gebrauch.", "en": "✅ No nearly empty spools in use."},
    "spools.empty_title": {
        "de": "🗑 <b>{n} leere Spule{s}, noch nicht archiviert</b>",
        "en": "🗑 <b>{n} empty spool{s}, not archived yet</b>",
    },
    "spools.empty_line": {"de": "• #{id} {title} – {left}", "en": "• #{id} {title} – {left}"},
    "spools.empty_hint": {
        "de": "<i>Archivieren in FilaMan, dann verschwinden sie hier.</i>",
        "en": "<i>Archive them in FilaMan to remove them from this list.</i>",
    },
    "spools.title": {"de": "🧵 <b>{n} fast leere Spule{s}</b>", "en": "🧵 <b>{n} nearly empty spool{s}</b>"},
    "pause.forever": {
        "de": "⏸ Automatische Listen pausiert, bis du /weiter schickst. Befehle funktionieren weiter.",
        "en": "⏸ Scheduled lists paused until you send /resume. Commands keep working.",
    },
    "pause.bad": {
        "de": "Dauer nicht verstanden. Beispiele: /pause 3d · /pause 12h · /pause 2w",
        "en": "Couldn't read the duration. Examples: /pause 3d · /pause 12h · /pause 2w",
    },
    "pause.until": {
        "de": "⏸ Automatische Listen pausiert bis {when}. Vorher fortsetzen mit /weiter.",
        "en": "⏸ Scheduled lists paused until {when}. Resume earlier with /resume.",
    },
    "resume.none": {"de": "▶️ Es war keine Pause aktiv.", "en": "▶️ No pause was active."},
    "resume.done": {
        "de": "▶️ Pause beendet – die Listen kommen wieder zu den eingestellten Zeiten.",
        "en": "▶️ Pause ended – lists will arrive at the scheduled times again.",
    },
}

# Befehlsmenue in Telegram (Name, Beschreibung)
MENU: dict[str, list[tuple[str, str]]] = {
    "de": [
        ("status", "Was ist unter Mindestbestand?"),
        ("bestand", "Bestand suchen, z. B. /bestand Sunlu PETG"),
        ("hersteller", "Hersteller-Übersicht oder /hersteller Name"),
        ("spulen", "Fast leere und leere Spulen"),
        ("pause", "Listen pausieren, z. B. /pause 3d"),
        ("weiter", "Pause beenden"),
        ("hilfe", "Alle Befehle"),
    ],
    "en": [
        ("status", "What is below minimum stock?"),
        ("stock", "Search stock, e.g. /stock Sunlu PETG"),
        ("brands", "Manufacturer overview or /brands name"),
        ("spools", "Nearly empty and empty spools"),
        ("pause", "Pause lists, e.g. /pause 3d"),
        ("resume", "End the pause"),
        ("help", "All commands"),
    ],
}

WEEKDAYS = {"de": ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"], "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]}
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def tr(lang: str, key: str, **kw: Any) -> str:
    entry = T[key]
    text = entry.get(norm(lang)) or entry[FALLBACK]
    return text.format(**kw) if kw else text


def plural(lang: str, n: int, key: str = "list.plural") -> str:
    return "" if n == 1 else tr(lang, key)


def grams(lang: str, value: float) -> str:
    if value >= 1000:
        text = f"{value / 1000:.2f}".rstrip("0").rstrip(".")
        return (text.replace(".", ",") if norm(lang) == "de" else text) + " kg"
    return f"{value:.0f} g"


def fmt_dt(lang: str, local) -> str:
    """local: datetime bereits in der Ziel-Zeitzone."""
    wd = WEEKDAYS[norm(lang)][local.weekday()]
    if norm(lang) == "de":
        return f"{wd} {local:%d.%m.} {local:%H:%M}"
    return f"{wd} {local.day} {MONTHS_EN[local.month - 1]} {local:%H:%M}"
