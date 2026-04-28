"""Экономика: бонусы, прокачка, левелап игрока."""

from __future__ import annotations

from typing import Tuple

import aiosqlite

from database.queries import add_exp, add_gold, get_user, update_user
from models.constants import (
    DONATE_STATUSES, EXP_REWARDS, HP_PER_LEVEL, STR_PER_LEVEL, exp_to_next,
)


def apply_donate_bonus(user: aiosqlite.Row, gold: int) -> int:
    bonus = DONATE_STATUSES.get(user["donate_status"], DONATE_STATUSES["none"])["reward_bonus"]
    return int(gold * (1 + bonus))


async def grant_rewards(
    user_id: int,
    gold: int,
    exp: int,
    *,
    apply_bonus: bool = True,
) -> Tuple[int, int, int]:
    """Начисляет gold + exp с учётом донат-бонуса.

    Возвращает (gold_added, exp_added, levels_gained).
    """
    user = await get_user(user_id)
    if user is None:
        return 0, 0, 0
    if apply_bonus:
        gold = apply_donate_bonus(user, gold)
    if gold:
        await add_gold(user_id, gold)
    if exp:
        await add_exp(user_id, exp)
    levels = await check_level_up(user_id)
    return gold, exp, levels


async def check_level_up(user_id: int) -> int:
    """Проверяет уровень. Может повысить несколько раз. Возвращает кол-во новых уровней."""
    user = await get_user(user_id)
    if user is None:
        return 0
    level = user["level"]
    exp = user["exp"]
    strength = user["strength"]
    hp = user["hp"]
    gained = 0
    while exp >= exp_to_next(level):
        exp -= exp_to_next(level)
        level += 1
        strength += STR_PER_LEVEL
        hp += HP_PER_LEVEL
        gained += 1
    if gained > 0:
        await update_user(user_id, level=level, exp=exp, strength=strength, hp=hp)
    return gained


def reward_constant(key: str) -> int:
    return EXP_REWARDS.get(key, 0)
