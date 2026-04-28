"""Генерация питомцев и яиц."""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from database.queries import create_pet
from models.constants import (
    DONATE_STATUSES, INSTANT_HATCH_LEVEL, PET_NAMES, RARITIES, RARITY_ORDER,
)


def roll_rarity(min_rarity: Optional[str] = None) -> str:
    """Случайный выбор редкости с весами. min_rarity ограничивает снизу."""
    pool = RARITY_ORDER
    if min_rarity and min_rarity in RARITY_ORDER:
        idx = RARITY_ORDER.index(min_rarity)
        pool = RARITY_ORDER[idx:]
    weights = [RARITIES[r]["weight"] for r in pool]
    return random.choices(pool, weights=weights, k=1)[0]


def make_pet_stats(rarity: str) -> dict:
    info = RARITIES[rarity]
    return {
        "name": random.choice(PET_NAMES[rarity]),
        "rarity": rarity,
        "strength": random.randint(*info["strength"]),
        "crit": random.randint(*info["crit"]),
        "evasion": random.randint(*info["evasion"]),
        "sell_price": info["sell_price"],
    }


def hatch_time_seconds(rarity: str, donate_status: str) -> int:
    minutes = RARITIES[rarity]["hatch_minutes"]
    factor = DONATE_STATUSES.get(donate_status, DONATE_STATUSES["none"])["hatch_speed"]
    return int(minutes * 60 * factor)


async def hatch_egg_for_user(
    user_id: int,
    player_level: int,
    donate_status: str,
    forced_rarity: Optional[str] = None,
) -> tuple[int, dict, bool, int]:
    """Создаёт питомца/яйцо для игрока.

    Возвращает (pet_id, stats, hatched, seconds_left).
    """
    rarity = forced_rarity or roll_rarity()
    stats = make_pet_stats(rarity)

    if player_level < INSTANT_HATCH_LEVEL:
        # До 5 уровня — мгновенно
        pet_id = await create_pet(
            owner_id=user_id,
            name=stats["name"], rarity=rarity,
            strength=stats["strength"], crit=stats["crit"], evasion=stats["evasion"],
            sell_price=stats["sell_price"],
            hatched=True, hatch_finish_at=None,
        )
        return pet_id, stats, True, 0

    seconds = hatch_time_seconds(rarity, donate_status)
    finish_at = (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()
    pet_id = await create_pet(
        owner_id=user_id,
        name=stats["name"], rarity=rarity,
        strength=stats["strength"], crit=stats["crit"], evasion=stats["evasion"],
        sell_price=stats["sell_price"],
        hatched=False, hatch_finish_at=finish_at,
    )
    return pet_id, stats, False, seconds
