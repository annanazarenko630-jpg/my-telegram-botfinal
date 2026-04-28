"""Ежедневные награды и кейсы."""

from __future__ import annotations

import random
from datetime import date
from typing import Optional, Tuple

import aiosqlite

from database.queries import (
    add_gold, create_pet, get_user, update_user,
)
from models.cases import CASES, CaseInfo
from models.constants import DONATE_STATUSES, RARITIES
from services.economy import apply_donate_bonus, grant_rewards
from services.pet_generator import make_pet_stats


def daily_reward(streak_day: int) -> Tuple[int, Optional[str]]:
    """Возвращает (gold, форсированная редкость питомца или None) для дня streak."""
    base = 100 + streak_day * 30
    forced: Optional[str] = None
    if streak_day == 7:
        forced = "rare"
    elif streak_day == 14:
        forced = "epic"
    elif streak_day == 21:
        forced = "epic"
    elif streak_day == 30:
        forced = "legendary"
    return base, forced


async def claim_daily(user: aiosqlite.Row) -> Tuple[bool, str]:
    """Начисляет дейли. Возвращает (успех, сообщение)."""
    today = date.today().isoformat()
    if user["last_daily"] == today:
        return False, "Награда за сегодня уже получена. Возвращайся завтра!"

    # Расчёт streak
    streak = user["streak_days"]
    if user["last_daily"]:
        try:
            last = date.fromisoformat(user["last_daily"])
            delta = (date.today() - last).days
            if delta == 1:
                streak = min(30, streak + 1)
            else:
                streak = 1
        except ValueError:
            streak = 1
    else:
        streak = 1

    gold, forced = daily_reward(streak)
    gold = apply_donate_bonus(user, gold)
    await add_gold(user["user_id"], gold)
    await update_user(user["user_id"], last_daily=today, streak_days=streak)

    pet_msg = ""
    if forced:
        stats = make_pet_stats(forced)
        await create_pet(
            owner_id=user["user_id"],
            name=stats["name"], rarity=forced,
            strength=stats["strength"], crit=stats["crit"], evasion=stats["evasion"],
            sell_price=stats["sell_price"],
            hatched=True, hatch_finish_at=None,
        )
        info = RARITIES[forced]
        pet_msg = f"\n🎉 Бонус за streak: <b>{info['icon']} {info['name']}</b> питомец <b>{stats['name']}</b>!"

    await grant_rewards(user["user_id"], 0, 10)

    return True, (
        f"🎁 Ежедневная награда получена!\n"
        f"🔥 Streak: <b>{streak}</b> дн.\n"
        f"💰 +{gold:,} Gold{pet_msg}"
    )


def open_case(case_key: str) -> Tuple[str, dict, int, bool]:
    """Открыть кейс: возвращает (rarity, stats, gold, booster_dropped)."""
    case: CaseInfo = CASES[case_key]
    weights = [d["weight"] for d in case["drops"]]
    rarities = [d["rarity"] for d in case["drops"]]
    rarity = random.choices(rarities, weights=weights, k=1)[0]
    stats = make_pet_stats(rarity)
    gold = random.randint(*case["gold_range"])
    booster = random.random() < case["booster_chance"]
    return rarity, stats, gold, booster


async def buy_and_open_case(user: aiosqlite.Row, case_key: str) -> Tuple[bool, str]:
    case: CaseInfo = CASES[case_key]

    # Проверка эксклюзивности
    if case["exclusive"] and user["donate_status"] != "mythic":
        return False, "Этот кейс доступен только для статуса MYTHIC 👑"

    if user["gold"] < case["price"]:
        return False, f"Недостаточно Gold. Нужно: {case['price']:,}, у тебя: {user['gold']:,}"

    # Списание стоимости
    await add_gold(user["user_id"], -case["price"])

    rarity, stats, gold, booster = open_case(case_key)
    gold = apply_donate_bonus(user, gold)
    await add_gold(user["user_id"], gold)

    pet_id = await create_pet(
        owner_id=user["user_id"],
        name=stats["name"], rarity=rarity,
        strength=stats["strength"], crit=stats["crit"], evasion=stats["evasion"],
        sell_price=stats["sell_price"],
        hatched=True, hatch_finish_at=None,
    )

    info = RARITIES[rarity]
    booster_msg = ""
    if booster:
        # Бустер = моментальный +50% к gold-награде
        bonus = int(gold * 0.5)
        await add_gold(user["user_id"], bonus)
        booster_msg = f"\n⚡ <b>Бустер!</b> +{bonus:,} Gold бонусом"

    text = (
        f"{case['icon']} <b>{case['name']}</b> открыт!\n\n"
        f"🐾 Питомец: {info['icon']} <b>{stats['name']}</b> ({info['name']})\n"
        f"   ⚔ Сила {stats['strength']} · 🎯 Крит {stats['crit']}% · 💨 Уклонение {stats['evasion']}%\n"
        f"💰 Gold: +{gold:,}{booster_msg}\n\n"
        f"#id питомца: <code>{pet_id}</code>"
    )
    return True, text
