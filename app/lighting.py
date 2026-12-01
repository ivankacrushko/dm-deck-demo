"""IoT Lighting abstraction with MOCK simulation mode for local demo."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Awaitable, Callable, Literal

from pydantic import BaseModel, Field

LightEffect = Literal["solid", "pulse", "flicker", "flash"]


class LightingState(BaseModel):
    color: str = Field(default="#ff7b24", pattern=r"^#[0-9a-fA-F]{6}$")
    brightness: int = Field(default=70, ge=0, le=100)
    effect: LightEffect = "flicker"
    mode: Literal["MOCK", "GPIO"] = "MOCK"
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class LightingController(ABC):
    """Abstract base class for DM Deck lighting hardware or mock simulators."""

    mode: Literal["MOCK", "GPIO"] = "MOCK"

    @abstractmethod
    async def set_state(
        self, color: str, brightness: int, effect: LightEffect
    ) -> LightingState:
        """Apply a persistent lighting state."""

    @abstractmethod
    async def trigger_flash(
        self, flash_color: str = "#f8fafc", duration_ms: int = 450
    ) -> None:
        """Trigger a transient flash effect and revert to the base state."""

    @abstractmethod
    def get_state(self) -> LightingState:
        """Return the current lighting state."""


class MockLightingController(LightingController):
    """Simulates GPIO LED strip behavior by emitting WebSocket state updates."""

    def __init__(
        self,
        on_state_change: Callable[[LightingState], Awaitable[None]] | None = None,
    ) -> None:
        self.mode: Literal["MOCK", "GPIO"] = "MOCK"
        self._base_state = LightingState(
            color="#ff7b24",
            brightness=65,
            effect="flicker",
            mode=self.mode,
        )
        self._display_state = self._base_state.model_copy()
        self._on_state_change = on_state_change
        self._flash_task: asyncio.Task | None = None

    def set_listener(
        self, callback: Callable[[LightingState], Awaitable[None]]
    ) -> None:
        self._on_state_change = callback

    async def _emit(self) -> None:
        if self._on_state_change:
            await self._on_state_change(self._display_state)

    async def set_state(
        self, color: str, brightness: int, effect: LightEffect
    ) -> LightingState:
        if self._flash_task and not self._flash_task.done():
            self._flash_task.cancel()

        self._base_state = LightingState(
            color=color,
            brightness=max(0, min(100, int(brightness))),
            effect=effect,
            mode=self.mode,
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        self._display_state = self._base_state.model_copy()
        await self._emit()
        return self._display_state

    async def trigger_flash(
        self, flash_color: str = "#f8fafc", duration_ms: int = 450
    ) -> None:
        if self._flash_task and not self._flash_task.done():
            self._flash_task.cancel()

        saved_base = self._base_state.model_copy()
        self._display_state = LightingState(
            color=flash_color,
            brightness=100,
            effect="flash",
            mode=self.mode,
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        await self._emit()

        async def _restore() -> None:
            await asyncio.sleep(duration_ms / 1000.0)
            self._display_state = self._base_state.model_copy(
                update={"updated_at": datetime.now(timezone.utc).isoformat()}
            )
            if self._base_state == saved_base:
                await self._emit()

        self._flash_task = asyncio.create_task(_restore())

    def get_state(self) -> LightingState:
        return self._display_state
