"""Утилиты cooldown'ов и анти-абуза."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from database.queries import get_cooldown, set_cooldown


async def check_and_set_cooldown(user_id: int, action: str, seconds: int) -> Optional[int]:
    """Если cooldown ещё активен — возвращает оставшиеся секунды.
    Иначе устанавливает новый cooldown и возвращает None."""
    next_at = await get_cooldown(user_id, action)
    now = datetime.now(timezone.utc)
    if next_at and next_at > now:
        return int((next_at - now).total_seconds())
    await set_cooldown(user_id, action, now + timedelta(seconds=seconds))
    return None


async def remaining_cooldown(user_id: int, action: str) -> int:
    next_at = await get_cooldown(user_id, action)
    if not next_at:
        return 0
    now = datetime.now(timezone.utc)
    if next_at <= now:
        return 0
    return int((next_at - now).total_seconds())
