"""Scene presets combining music, virtual LED lighting, and optional SFX."""

from __future__ import annotations

from dataclasses import dataclass

from app.lighting import LightEffect


@dataclass(frozen=True)
class ScenePreset:
    id: str
    name: str
    subtitle: str
    sprite: str
    accent: str
    color: str
    brightness: int
    effect: LightEffect
    music: str | None
    sfx: str | None = None
    flash_color: str | None = None


SCENES: list[ScenePreset] = [
    ScenePreset(
        id="karczma",
        name="Karczma",
        subtitle="Ciepły blask kominka i gwar biesiadników",
        sprite="scene_karczma.png",
        accent="#f59e0b",
        color="#ff7b24",
        brightness=75,
        effect="flicker",
        music="tawerna-muzyka.mp3",
        sfx=None,
    ),
    ScenePreset(
        id="lochy",
        name="Lochy",
        subtitle="Chłód kamiennych korytarzy i cienie",
        sprite="scene_lochy.png",
        accent="#6366f1",
        color="#3b5bdb",
        brightness=45,
        effect="pulse",
        music="lochy_drone.wav",
        sfx=None,
    ),
    ScenePreset(
        id="walka",
        name="Walka z Bossem",
        subtitle="Krwawa aura i pulsujący rytm starcia",
        sprite="scene_walka.png",
        accent="#ef4444",
        color="#dc2626",
        brightness=95,
        effect="pulse",
        music="walka-loop-muzyka-1.wav",
        sfx="szczek-miecza-1.wav",
        flash_color="#fca5a5",
    ),
    ScenePreset(
        id="burza",
        name="Burza",
        subtitle="Ulewa, wiatr i oślepiające błyskawice",
        sprite="scene_burza.png",
        accent="#38bdf8",
        color="#0ea5e9",
        brightness=65,
        effect="flicker",
        music="deszcz-1.wav",
        sfx="grzmot-1.mp3",
        flash_color=" #f8fafc",
    ),
    ScenePreset(
        id="spokoj",
        name="Pauza / Cisza",
        subtitle="Wyciszenie muzyki i łagodne światło księżyca",
        sprite="scene_spokoj.png",
        accent="#94a3b8",
        color="#64748b",
        brightness=28,
        effect="solid",
        music=None,
        sfx=None,
    ),
    ScenePreset(
        id="las",
        name="Las",
        subtitle="Śpiew ptaków i inne odgłosy lasu",
        sprite="tree.png",
        accent="#94a3b8",
        color="#64748b",
        brightness=65,
        effect="solid",
        music="las-ambient-1.wav",
        sfx=None,
    ),
]

SCENE_MAP: dict[str, ScenePreset] = {scene.id: scene for scene in SCENES}
