"""Multi-channel audio engine built on pygame.mixer."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Callable, Awaitable

import pygame

from app.audio_generator import AUDIO_EXTENSIONS, ensure_demo_audio_assets


class AudioEngine:
    """Manages looping background music with fade-out and overlapping SFX channels."""

    def __init__(self, assets_dir: Path) -> None:
        self.assets_dir = assets_dir
        self.music_dir = assets_dir / "music"
        self.sfx_dir = assets_dir / "sfx"
        self.driver = "default"
        self._sfx_cache: dict[str, pygame.mixer.Sound] = {}
        self._active_sfx_channels: list[pygame.mixer.Channel] = []
        self._music_transition_task: asyncio.Task | None = None

        self.master_volume: int = 85
        self.music_volume: int = 75
        self.sfx_volume: int = 90
        self.current_music: str | None = None
        self.is_playing_music: bool = False
        self._on_change: Callable[[], Awaitable[None]] | None = None

    def set_change_callback(self, callback: Callable[[], Awaitable[None]]) -> None:
        self._on_change = callback

    def init(self) -> dict[str, list[str]]:
        """Initialize pygame.mixer (with dummy driver fallback) and ensure demo assets."""
        generated = ensure_demo_audio_assets(self.music_dir, self.sfx_dir)
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            self.driver = os.environ.get("SDL_AUDIODRIVER", "system")
        except pygame.error:
            os.environ["SDL_AUDIODRIVER"] = "dummy"
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            self.driver = "dummy"

        pygame.mixer.set_num_channels(16)
        self._apply_volumes()
        return generated

    def shutdown(self) -> None:
        if self._music_transition_task and not self._music_transition_task.done():
            self._music_transition_task.cancel()
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.quit()

    def _effective_music_vol(self) -> float:
        return (self.master_volume / 100.0) * (self.music_volume / 100.0)

    def _effective_sfx_vol(self) -> float:
        return (self.master_volume / 100.0) * (self.sfx_volume / 100.0)

    def _apply_volumes(self) -> None:
        if not pygame.mixer.get_init():
            return
        pygame.mixer.music.set_volume(self._effective_music_vol())
        sfx_vol = self._effective_sfx_vol()
        still_active: list[pygame.mixer.Channel] = []
        for ch in self._active_sfx_channels:
            if ch.get_busy():
                ch.set_volume(sfx_vol)
                still_active.append(ch)
        self._active_sfx_channels = still_active

    def list_music(self) -> list[str]:
        if not self.music_dir.exists():
            return []
        return sorted(
            p.name
            for p in self.music_dir.iterdir()
            if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
        )

    def list_sfx(self) -> list[str]:
        if not self.sfx_dir.exists():
            return []
        return sorted(
            p.name
            for p in self.sfx_dir.iterdir()
            if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
        )

    async def play_music(self, filename: str, fade_ms: int = 800) -> None:
        """Cross-fade/fade-out current music track and start the new track in a loop."""
        target = (self.music_dir / filename).resolve()
        if not target.is_file() or target.parent != self.music_dir.resolve():
            raise FileNotFoundError(f"Music file not found: {filename}")

        if self._music_transition_task and not self._music_transition_task.done():
            self._music_transition_task.cancel()

        self.current_music = filename
        self.is_playing_music = True

        async def _transition() -> None:
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(fade_ms)
                await asyncio.sleep(fade_ms / 1000.0)
            if pygame.mixer.get_init():
                pygame.mixer.music.load(str(target))
                pygame.mixer.music.set_volume(self._effective_music_vol())
                pygame.mixer.music.play(loops=-1, fade_ms=450)
            if self._on_change:
                await self._on_change()

        self._music_transition_task = asyncio.create_task(_transition())
        if self._on_change:
            await self._on_change()

    async def stop_music(self, fade_ms: int = 600) -> None:
        """Fade out and stop background music."""
        if self._music_transition_task and not self._music_transition_task.done():
            self._music_transition_task.cancel()

        self.current_music = None
        self.is_playing_music = False

        async def _fade_stop() -> None:
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                pygame.mixer.music.fadeout(fade_ms)
                await asyncio.sleep(fade_ms / 1000.0)
                pygame.mixer.music.stop()
            if self._on_change:
                await self._on_change()

        self._music_transition_task = asyncio.create_task(_fade_stop())
        if self._on_change:
            await self._on_change()

    def play_sfx(self, filename: str) -> None:
        """Play a one-shot SFX overlapping music and other SFX."""
        target = (self.sfx_dir / filename).resolve()
        if not target.is_file() or target.parent != self.sfx_dir.resolve():
            raise FileNotFoundError(f"SFX file not found: {filename}")

        if not pygame.mixer.get_init():
            return

        sound = self._sfx_cache.get(filename)
        if sound is None:
            sound = pygame.mixer.Sound(str(target))
            self._sfx_cache[filename] = sound

        channel = pygame.mixer.find_channel(True)
        if channel is not None:
            channel.set_volume(self._effective_sfx_vol())
            channel.play(sound)
            self._active_sfx_channels = [
                ch for ch in self._active_sfx_channels if ch.get_busy()
            ]
            self._active_sfx_channels.append(channel)

    async def set_volumes(
        self,
        master: int | None = None,
        music: int | None = None,
        sfx: int | None = None,
    ) -> dict[str, int]:
        if master is not None:
            self.master_volume = max(0, min(100, int(master)))
        if music is not None:
            self.music_volume = max(0, min(100, int(music)))
        if sfx is not None:
            self.sfx_volume = max(0, min(100, int(sfx)))
        self._apply_volumes()
        if self._on_change:
            await self._on_change()
        return self.get_volumes()

    def get_volumes(self) -> dict[str, int]:
        return {
            "master": self.master_volume,
            "music": self.music_volume,
            "sfx": self.sfx_volume,
        }

    def get_state(self) -> dict:
        return {
            "driver": self.driver,
            "current_music": self.current_music,
            "is_playing_music": self.is_playing_music,
            "volumes": self.get_volumes(),
            "music_files": self.list_music(),
            "sfx_files": self.list_sfx(),
        }
