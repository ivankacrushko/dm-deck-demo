"""FastAPI entrypoint for DM Deck — with role-based auth and filtered WebSocket broadcasts."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.audio import AudioEngine
from app.auth import VALID_ROLES, generate_token, verify_token
from app.database import CombatDatabase
from app.lighting import LightEffect, LightingState, MockLightingController
from app.scenes import SCENE_MAP, SCENES
from app.sprite_generator import ensure_sprites

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
STATIC_DIR = BASE_DIR / "static"
# In Docker the DB lives in /data (volume); locally fall back to project root
DB_PATH = Path(os.environ.get("DB_PATH", str(BASE_DIR / "dm_deck.db")))


# ─────────────────────────── WebSocket connection manager ─────────────────────

class RoleConnection:
    def __init__(self, ws: WebSocket, role: str) -> None:
        self.ws = ws
        self.role = role


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: list[RoleConnection] = []

    async def connect(self, ws: WebSocket, role: str) -> RoleConnection:
        await ws.accept()
        conn = RoleConnection(ws, role)
        self._connections.append(conn)
        return conn

    def disconnect(self, conn: RoleConnection) -> None:
        if conn in self._connections:
            self._connections.remove(conn)

    async def broadcast(
        self,
        event_type: str,
        payload_by_role: dict[str, Any] | None = None,
        payload_all: Any = None,
    ) -> None:
        """Broadcast a WebSocket message.

        If `payload_by_role` is provided it must map role strings to their
        respective payload.  `payload_all` is used for roles not in the map
        (or when the map is None).
        """
        stale: list[RoleConnection] = []
        for conn in list(self._connections):
            if payload_by_role and conn.role in payload_by_role:
                payload = payload_by_role[conn.role]
            else:
                payload = payload_all
            if payload is None:
                continue
            try:
                await conn.ws.send_json({"type": event_type, "payload": payload})
            except Exception:
                stale.append(conn)
        for c in stale:
            self.disconnect(c)


ws_manager = ConnectionManager()
audio_engine = AudioEngine(ASSETS_DIR)
lighting_controller = MockLightingController()
combat_db = CombatDatabase(DB_PATH)
active_scene_id: str | None = None


# ─────────────────────────── broadcast helpers ─────────────────────────────────

async def _broadcast_lighting(state: LightingState) -> None:
    await ws_manager.broadcast("lighting_update", payload_all=state.model_dump())


async def _broadcast_audio() -> None:
    await ws_manager.broadcast("audio_update", payload_all=audio_engine.get_state())


async def _broadcast_combat() -> None:
    dm_state = combat_db.get_combat_state(role="dm")
    player_state = combat_db.get_combat_state(role="player")
    await ws_manager.broadcast(
        "combat_update",
        payload_by_role={
            "dm": dm_state,
            "soundboard": dm_state,
            "player": player_state,
        },
    )


lighting_controller.set_listener(_broadcast_lighting)
audio_engine.set_change_callback(_broadcast_audio)


# ─────────────────────────── lifespan ─────────────────────────────────────────

@asynccontextmanager
async def lifespan(_: FastAPI):
    sprites = ensure_sprites(STATIC_DIR / "sprites")
    generated = audio_engine.init()
    print(
        f"[DM Deck] Ready — sprites={len(sprites)}, "
        f"audio_driver={audio_engine.driver}, generated_audio={generated}"
    )
    yield
    audio_engine.shutdown()


app = FastAPI(title="DM Deck — Konsola Mistrza Gry", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ─────────────────────────── request schemas ───────────────────────────────────

class PinRequest(BaseModel):
    role: str
    pin: str


class LightingRequest(BaseModel):
    color: str = Field(..., pattern=r"^#[0-9a-fA-F]{6}$")
    brightness: int = Field(..., ge=0, le=100)
    effect: LightEffect


class FlashRequest(BaseModel):
    color: str = Field(default="#f8fafc", pattern=r"^#[0-9a-fA-F]{6}$")
    duration_ms: int = Field(default=450, ge=100, le=2000)


class VolumeRequest(BaseModel):
    master: int | None = Field(default=None, ge=0, le=100)
    music: int | None = Field(default=None, ge=0, le=100)
    sfx: int | None = Field(default=None, ge=0, le=100)


class MusicPlayRequest(BaseModel):
    filename: str


class ParticipantCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    initiative: int = Field(..., ge=-20, le=99)
    max_hp: int = Field(..., ge=1, le=9999)
    is_player: bool = False
    is_hidden: bool = False


class HpAdjustRequest(BaseModel):
    delta: int = Field(..., ge=-999, le=999)


class StatusToggleRequest(BaseModel):
    status: str


class ExhaustionRequest(BaseModel):
    level: int = Field(..., ge=0, le=6)


class FlagsRequest(BaseModel):
    is_player: bool | None = None
    is_hidden: bool | None = None

class InitiativeUpdateRequest(BaseModel):
    initiative: int = Field(..., ge=-20, le=99)


# ─────────────────────────── auth helpers ─────────────────────────────────────

def _require_dm_or_soundboard(token: str | None, role: str = "dm") -> None:
    if not verify_token(role, token or ""):
        raise HTTPException(status_code=403, detail="Invalid or missing token")


# ─────────────────────────── full state payload ────────────────────────────────

def _full_state_payload(role: str = "dm") -> dict[str, Any]:
    return {
        "role": role,
        "active_scene": active_scene_id,
        "scenes": [asdict(s) for s in SCENES],
        "lighting": lighting_controller.get_state().model_dump(),
        "audio": audio_engine.get_state(),
        "combat": combat_db.get_combat_state(role=role),
    }


# ─────────────────────────── routes ───────────────────────────────────────────

@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "login.html")


@app.get("/dm")
async def dm_panel() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/player")
async def player_view() -> FileResponse:
    return FileResponse(STATIC_DIR / "player.html")


@app.get("/soundboard")
async def soundboard_view() -> FileResponse:
    return FileResponse(STATIC_DIR / "soundboard.html")


# --- Auth ---

@app.post("/api/auth/login")
async def login(req: PinRequest) -> JSONResponse:
    if req.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role")
    token = generate_token(req.role, req.pin)
    if token is None:
        raise HTTPException(status_code=401, detail="Incorrect PIN")
    return JSONResponse({"role": req.role, "token": token})


# --- State ---

@app.get("/api/state")
async def get_state(
    role: str = Query(default="player"),
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    if role in ("dm", "soundboard"):
        _require_dm_or_soundboard(token, role)
    return _full_state_payload(role=role)


# --- Scenes (DM + Soundboard) ---

@app.post("/api/scenes/{scene_id}")
async def activate_scene(
    scene_id: str,
    role: str = Query(default="dm"),
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    global active_scene_id
    _require_dm_or_soundboard(token, role)
    scene = SCENE_MAP.get(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Unknown scene")

    active_scene_id = scene.id
    await ws_manager.broadcast(
        "scene_update", payload_all={"active_scene": active_scene_id}
    )
    await lighting_controller.set_state(scene.color, scene.brightness, scene.effect)
    if scene.flash_color:
        await lighting_controller.trigger_flash(scene.flash_color, duration_ms=500)
    if scene.music:
        try:
            await audio_engine.play_music(scene.music, fade_ms=800)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
    else:
        await audio_engine.stop_music(fade_ms=600)
    if scene.sfx:
        try:
            audio_engine.play_sfx(scene.sfx)
        except FileNotFoundError:
            pass

    return _full_state_payload(role=role)


# --- Lighting (DM only) ---

@app.post("/api/lighting")
async def update_lighting(
    req: LightingRequest, token: str | None = Query(default=None)
) -> LightingState:
    global active_scene_id
    _require_dm_or_soundboard(token, "dm")
    active_scene_id = None
    await ws_manager.broadcast("scene_update", payload_all={"active_scene": None})
    return await lighting_controller.set_state(req.color, req.brightness, req.effect)


@app.post("/api/lighting/flash")
async def flash_lighting(
    req: FlashRequest, token: str | None = Query(default=None)
) -> dict[str, str]:
    _require_dm_or_soundboard(token, "dm")
    await lighting_controller.trigger_flash(req.color, req.duration_ms)
    await play_sfx('grzmot-1.mp3')
    return {"status": "flashed"}


# --- Audio (DM + Soundboard) ---

@app.post("/api/audio/music/play")
async def play_music(
    req: MusicPlayRequest,
    role: str = Query(default="dm"),
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, role)
    try:
        await audio_engine.play_music(req.filename, fade_ms=800)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return audio_engine.get_state()


@app.post("/api/audio/music/stop")
async def stop_music(
    role: str = Query(default="dm"),
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, role)
    await audio_engine.stop_music(fade_ms=600)
    return audio_engine.get_state()


@app.post("/api/audio/sfx/{filename}")
async def play_sfx(
    filename: str,
    role: str = Query(default="dm"),
    token: str | None = Query(default=None),
) -> dict[str, str]:
    _require_dm_or_soundboard(token, role)
    try:
        audio_engine.play_sfx(filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": "playing", "filename": filename}


@app.post("/api/audio/panic")
async def panic_stop(
    role: str = Query(default="dm"),
    token: str | None = Query(default=None),
) -> dict[str, str]:
    """Immediately silence all audio channels."""
    _require_dm_or_soundboard(token, role)
    import pygame
    if pygame.mixer.get_init():
        pygame.mixer.stop()
        pygame.mixer.music.stop()
    audio_engine.current_music = None
    audio_engine.is_playing_music = False
    await _broadcast_audio()
    return {"status": "panic_stop"}


@app.post("/api/audio/volume")
async def set_volume(
    req: VolumeRequest,
    role: str = Query(default="dm"),
    token: str | None = Query(default=None),
) -> dict[str, int]:
    _require_dm_or_soundboard(token, role)
    return await audio_engine.set_volumes(
        master=req.master, music=req.music, sfx=req.sfx
    )


# --- Combat (DM only write, player read-only via WS) ---

@app.get("/api/combat")
async def get_combat(
    role: str = Query(default="player"),
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    if role in ("dm", "soundboard"):
        _require_dm_or_soundboard(token, role)
    return combat_db.get_combat_state(role=role)


@app.post("/api/combat/participants")
async def add_participant(
    req: ParticipantCreateRequest, token: str | None = Query(default=None)
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    try:
        state = combat_db.add_participant(
            req.name, req.initiative, req.max_hp,
            is_player=req.is_player, is_hidden=req.is_hidden,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await _broadcast_combat()
    return state


@app.post("/api/combat/participants/{participant_id}/hp")
async def adjust_hp(
    participant_id: int,
    req: HpAdjustRequest,
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    try:
        state = combat_db.update_hp(participant_id, req.delta)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await _broadcast_combat()
    return state


@app.post("/api/combat/participants/{participant_id}/status")
async def toggle_status(
    participant_id: int,
    req: StatusToggleRequest,
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    try:
        state = combat_db.toggle_status(participant_id, req.status)
    except (KeyError, ValueError) as exc:
        status_code = 404 if isinstance(exc, KeyError) else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    await _broadcast_combat()
    return state


@app.post("/api/combat/participants/{participant_id}/exhaustion")
async def set_exhaustion(
    participant_id: int,
    req: ExhaustionRequest,
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    try:
        state = combat_db.set_exhaustion(participant_id, req.level)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await _broadcast_combat()
    return state


@app.post("/api/combat/participants/{participant_id}/flags")
async def set_flags(
    participant_id: int,
    req: FlagsRequest,
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    try:
        state = combat_db.set_flags(
            participant_id,
            is_player=req.is_player,
            is_hidden=req.is_hidden,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await _broadcast_combat()
    return state


@app.delete("/api/combat/participants/{participant_id}")
async def remove_participant(
    participant_id: int, token: str | None = Query(default=None)
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    state = combat_db.remove_participant(participant_id)
    await _broadcast_combat()
    return state


@app.post("/api/combat/next-turn")
async def next_turn(token: str | None = Query(default=None)) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    state = combat_db.next_turn()
    await _broadcast_combat()
    return state


@app.post("/api/combat/clear")
async def clear_combat(token: str | None = Query(default=None)) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    state = combat_db.clear_combat()
    await _broadcast_combat()
    return state

@app.post("/api/combat/end-encounter")
async def end_encounter(token: str | None = Query(default=None)) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    current_state = combat_db.get_combat_state(role="dm")

    # 1. Usuń tylko uczestników, którzy nie są graczami (is_player == False)
    for p in current_state.get("participants", []):
        if not p.get("is_player"):
            combat_db.remove_participant(p["id"])

    # 2. Zresetuj licznik rund i aktywną turę w SQLite (jeśli istnieją takie kolumny)
    import sqlite3
    with sqlite3.connect(DB_PATH) as conn:
        # Sprawdzamy nazwy tabel w bazie, aby bezpiecznie zresetować rundę na 1
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        for tbl in tables:
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
            if "round_number" in cols:
                conn.execute(f"UPDATE {tbl} SET round_number = 1")
            if "current_participant_id" in cols:
                # Ustaw aktywną turę na pierwszego pozostałego gracza (o najwyższej inicjatywie)
                remaining = combat_db.get_combat_state(role="dm").get("participants", [])
                first_id = remaining[0]["id"] if remaining else None
                conn.execute(f"UPDATE {tbl} SET current_participant_id = ?", (first_id,))

    state = combat_db.get_combat_state(role="dm")
    await _broadcast_combat()
    return state

@app.post("/api/combat/participants/{participant_id}/initiative")
async def update_initiative(
    participant_id: int,
    req: InitiativeUpdateRequest,
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    import sqlite3

    with sqlite3.connect(DB_PATH) as conn:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        updated_rows = 0
        for tbl in tables:
            cols = [c[1] for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
            if "initiative" in cols and "id" in cols:
                cur = conn.execute(
                    f"UPDATE {tbl} SET initiative = ? WHERE id = ?",
                    (req.initiative, participant_id),
                )
                updated_rows += cur.rowcount
        if updated_rows == 0:
            raise HTTPException(status_code=404, detail="Participant not found")

    state = combat_db.get_combat_state(role="dm")
    await _broadcast_combat()
    return state


@app.post("/api/combat/seed")
async def seed_combat(token: str | None = Query(default=None)) -> dict[str, Any]:
    _require_dm_or_soundboard(token, "dm")
    state = combat_db.seed_sample_combat()
    await _broadcast_combat()
    return state




# ─────────────────────────── WebSocket ────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(
    ws: WebSocket,
    role: str = Query(default="player"),
    token: str | None = Query(default=None),
) -> None:
    if role not in VALID_ROLES:
        await ws.close(code=4003, reason="Invalid role")
        return
    if role in ("dm", "soundboard") and not verify_token(role, token or ""):
        await ws.close(code=4001, reason="Unauthorized")
        return

    conn = await ws_manager.connect(ws, role)
    try:
        await ws.send_json({"type": "full_state", "payload": _full_state_payload(role=role)})
        while True:
            data = await ws.receive_json()
            if isinstance(data, dict) and data.get("type") == "ping":
                await ws.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(conn)
    except Exception:
        ws_manager.disconnect(conn)
