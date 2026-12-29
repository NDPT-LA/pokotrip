"""Base agent abstraction with structured event emission for live SSE & replay."""

from __future__ import annotations

from typing import Awaitable, Callable

from pokotrip.models import AgentEvent

EventCallback = Callable[[AgentEvent], Awaitable[None]]


class BaseCrewAgent:
    name: str = "Agent"
    role: str = "Crew"
    emoji: str = "🐾"

    def __init__(self, emit: EventCallback) -> None:
        self._emit = emit

    async def say(self, phase: str, message: str, detail: dict[str, object] | None = None) -> None:
        await self._emit(
            AgentEvent(
                agent=self.name,
                role=self.role,
                emoji=self.emoji,
                phase=phase,
                message=message,
                detail=detail or {},
            )
        )
