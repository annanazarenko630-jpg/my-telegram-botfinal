"""Высиживание яиц.

Игрок выбирает яйцо нужной редкости: цена в Gold различается.
До 5-го уровня — мгновенное вылупление, но всё равно платное.
С 5-го уровня — платное и по таймеру (длительность зависит от редкости).
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import (
    add_gold, ensure_user, hatch_finished_pets, increment_counter,
    reset_daily_counters_if_needed,
)
from keyboards.inline import eggs_kb
from models.constants import (
    EGG_HATCH_COST, INSTANT_HATCH_LEVEL, MAX_DAILY_HATCH, RARITIES, RARITY_ORDER,
)
from services.economy import grant_rewards, reward_constant
from services.pet_generator import hatch_egg_for_user
from services.pet_images import get_pet_image
from utils.formatters import fmt_timedelta_short
from utils.messaging import safe_edit

router = Router(name="eggs")


@router.callback_query(F.data.startswith("egg:hatch:"))
async def hatch(call: CallbackQuery) -> None:
    rarity = call.data.split(":")[2]
    if rarity not in RARITY_ORDER:
        await call.answer("Неизвестная редкость яйца.", show_alert=True)
        return

    user = await ensure_user(call.from_user.id, call.from_user.username)
    await reset_daily_counters_if_needed(user["user_id"])
    user = await ensure_user(call.from_user.id, call.from_user.username)

    # 1) Дневной лимит
    if user["daily_hatch"] >= MAX_DAILY_HATCH:
        await call.answer(
            f"Лимит {MAX_DAILY_HATCH} яиц в сутки исчерпан. Возвращайся завтра!",
            show_alert=True,
        )
        return

    # 2) Проверка баланса (баланс не должен уйти в минус)
    cost = EGG_HATCH_COST[rarity]
    if user["gold"] < cost:
        info = RARITIES[rarity]
        await call.answer(
            f"❌ Недостаточно золота!\n"
            f"Нужно: {cost:,}g для {info['name'].lower()} яйца.\n"
            f"У тебя: {user['gold']:,}g",
            show_alert=True,
        )
        return

    # 3) Списание Gold ДО создания питомца
    await add_gold(user["user_id"], -cost)

    # 4) Создание питомца/яйца с гарантированной редкостью
    _pet_id, stats, hatched, secs = await hatch_egg_for_user(
        user_id=user["user_id"],
        player_level=user["level"],
        donate_status=user["donate_status"],
        forced_rarity=rarity,
    )
    await increment_counter(user["user_id"], "daily_hatch")

    info = RARITIES[stats["rarity"]]
    if hatched:
        exp = reward_constant(f"hatch_{stats['rarity']}")
        await grant_rewards(user["user_id"], 0, exp)
        text = (
            f"🥚 <b>Яйцо вылупилось мгновенно!</b>\n\n"
            f"{info['icon']} <b>{stats['name']}</b> ({info['name']})\n"
            f"⚔ {stats['strength']} · 🎯 {stats['crit']}% · 💨 {stats['evasion']}%\n"
            f"💰 Цена продажи: {stats['sell_price']} Gold\n"
            f"✨ Опыт: +{exp}\n"
            f"💸 Списано: {cost:,}g\n\n"
            f"<i>До {INSTANT_HATCH_LEVEL}-го уровня яйца открываются мгновенно (но платно).</i>"
        )
    else:
        text = (
            f"🥚 <b>Яйцо положено в инкубатор!</b>\n\n"
            f"{info['icon']} <b>{stats['name']}</b> ({info['name']})\n"
            f"⏳ Время вылупления: <b>{fmt_timedelta_short(secs)}</b>\n"
            f"💸 Списано: {cost:,}g\n\n"
            f"<i>Возвращайся, когда таймер истечёт — питомец появится в разделе 🐾 Питомцы.</i>"
        )

    from database.queries import list_eggs
    eggs = await list_eggs(user["user_id"])
    kb = eggs_kb(True, len(eggs))

    # Если питомец вылупился — пробуем приложить картинку для его редкости.
    photo = get_pet_image(stats["rarity"]) if hatched else None
    if photo is not None:
        try:
            await call.message.delete()
        except Exception:
            pass
        await call.message.answer_photo(photo=photo, caption=text, reply_markup=kb)
    else:
        await safe_edit(call.message, text, reply_markup=kb)
    await call.answer()


@router.callback_query(F.data == "egg:refresh")
async def refresh(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    hatched_count = await hatch_finished_pets(user["user_id"])
    if hatched_count:
        await call.answer(f"Вылупилось питомцев: {hatched_count}!", show_alert=True)
    from handlers.menu import open_eggs
    await open_eggs(call)
