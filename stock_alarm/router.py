"""API des Bestandsalarms – gemountet unter /api/v1/stock-alarm."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.api.deps import DBSession, PrincipalDep, RequirePermission

from . import commands, i18n, service

router = APIRouter(prefix="/stock-alarm", tags=["Plugin: Stock Alarm"])

ADMIN = "admin:plugins_manage"


def ui_lang(request: Request) -> str:
    """Sprache der Oberflaeche: Header X-Lang (von der Plugin-Seite) oder Accept-Language."""
    return i18n.norm(request.headers.get("x-lang") or request.headers.get("accept-language"))


def telegram_http_error(exc: "service.TelegramError", request: Request) -> HTTPException:
    return HTTPException(status_code=400, detail={"code": "telegram", "message": exc.render(ui_lang(request))})


class ScheduleEntry(BaseModel):
    days: str = "daily"
    time: str = "08:00"


class ConfigUpdate(BaseModel):
    enabled: bool = False
    bot_token: str | None = Field(None, description="Leer lassen = bisherigen Token behalten")
    clear_token: bool = False
    chat_id: str = ""
    schedules: list[ScheduleEntry] = Field(default_factory=list, max_length=20)
    notify_immediately: bool = True
    notify_all_clear: bool = False
    include_low_spools: bool = False
    commands_enabled: bool = True
    quiet_start: str = ""
    quiet_end: str = ""
    timezone: str = "Europe/Berlin"
    language: str = "auto"
    filaman_url: str = ""


class TokenBody(BaseModel):
    bot_token: str | None = None


def _status(cfg: service.Config, state: dict[str, Any], lang: str) -> dict[str, Any]:
    due = service.next_due(cfg, state)
    paused = service.paused_until()
    return {
        "ready": cfg.ready,
        "last_check_at": state.get("last_check_at"),
        "last_message_at": state.get("last_message_at"),
        "last_reason": state.get("last_reason"),
        "last_error": service.render_error(state.get("last_error"), lang),
        "next_due_at": due.isoformat() if due else None,
        "quiet_now": service.in_quiet_hours(cfg),
        "paused_until": (paused.isoformat() if paused and paused.year < 9000 else ("forever" if paused else None)),
    }


@router.get("/config")
async def get_config(principal=RequirePermission(ADMIN)):
    return service.load_config().public()


@router.put("/config")
async def put_config(body: ConfigUpdate, principal=RequirePermission(ADMIN)):
    # Wer speichert, gilt als Einrichter: bei Sprache "auto" folgen die
    # Telegram-Nachrichten dessen FilaMan-Sprache.
    current = service.load_config()
    data = body.model_dump(exclude={"bot_token", "clear_token"})
    data["owner_user_id"] = getattr(principal, "user_id", None) or current.owner_user_id
    if body.clear_token:
        data["bot_token"] = ""
    elif body.bot_token and body.bot_token.strip():
        data["bot_token"] = body.bot_token.strip()
    else:
        data["bot_token"] = current.bot_token
    cfg = service.save_config(service.Config.from_dict(data))
    if cfg.bot_token != current.bot_token:
        service.reset_bot_state(cfg.bot_token)
    if [ (e["days"], e["time"]) for e in cfg.schedules ] != [ (e["days"], e["time"]) for e in current.schedules ] or cfg.timezone != current.timezone or (cfg.ready and not current.ready):
        service.reset_schedule_marker()
    return cfg.public()


@router.get("/status")
async def get_status(request: Request, db: DBSession, principal: PrincipalDep):
    cfg = service.load_config()
    items = await service.find_low_stock(db, cfg.include_low_spools)
    return {"items": items, **_status(cfg, service.load_state(), ui_lang(request))}


@router.get("/filaments")
async def get_filaments(db: DBSession, principal: PrincipalDep):
    return {"items": await service.list_filaments(db)}


class GroupIn(BaseModel):
    id: int | None = None
    name: str = ""
    min_g: float | None = None
    members: list[int] = Field(default_factory=list)


class GroupsBody(BaseModel):
    groups: list[GroupIn] = Field(default_factory=list, max_length=200)


@router.get("/groups")
async def get_groups(principal: PrincipalDep):
    return {"groups": service.load_groups()}


@router.put("/groups")
async def put_groups(request: Request, body: GroupsBody, db: DBSession, principal=RequirePermission(ADMIN)):
    """Ersatzgruppen komplett ersetzen."""
    valid = {f["id"] for f in await service.list_filaments(db)}
    try:
        groups = service.normalize_groups([g.model_dump() for g in body.groups], valid)
    except service.GroupError as exc:
        raise HTTPException(status_code=400, detail={"code": "group", "message": i18n.tr(ui_lang(request), exc.key, **exc.kw)})
    service.save_groups(groups)
    return {"groups": groups}


@router.post("/send-now")
async def send_now(request: Request, db: DBSession, principal=RequirePermission(ADMIN)):
    """Aktuelle Liste sofort senden (setzt das Intervall neu)."""
    try:
        result = await service.run_check(db, force=True)
    except service.TelegramError as exc:
        raise telegram_http_error(exc, request)
    return {"sent": result["sent"], "count": len(result["items"])}


@router.post("/resume")
async def resume(principal=RequirePermission(ADMIN)):
    """Per /pause gesetzte Pause beenden."""
    service.update_poll(paused_until=None)
    service.reset_schedule_marker()
    return {"ok": True}


@router.post("/test")
async def send_test(request: Request, body: TokenBody, db: DBSession, principal=RequirePermission(ADMIN)):
    """Testnachricht – nutzt einen eben eingegebenen, noch nicht gespeicherten Token."""
    cfg = service.load_config()
    if body.bot_token and body.bot_token.strip():
        cfg.bot_token = body.bot_token.strip()
    try:
        lang = await service.resolve_lang(db, cfg)
        await service.send_telegram(cfg, [i18n.tr(lang, "msg.test")])
    except service.TelegramError as exc:
        raise telegram_http_error(exc, request)
    return {"ok": True}


@router.post("/detect-chat")
async def detect_chat(request: Request, body: TokenBody, principal=RequirePermission(ADMIN)):
    token = (body.bot_token or "").strip() or service.load_config().bot_token
    if not token:
        raise HTTPException(status_code=400, detail={"code": "telegram", "message": i18n.tr(ui_lang(request), "err.token_first")})
    try:
        chats = await service.detect_chats(token)
    except service.TelegramError as exc:
        raise telegram_http_error(exc, request)
    return {"chats": chats}


service.start_scheduler()
commands.start_poller()
