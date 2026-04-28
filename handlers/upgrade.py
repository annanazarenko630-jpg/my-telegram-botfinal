"""Прокачка персонажа."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import add_gold, ensure_user, update_user
from keyboards.inline import upgrade_kb
from models.constants import (
    PLAYER_UPGRADE_COST, PLAYER_UPGRADE_EXP, PLAYER_UPGRADE_GAIN,
)

router = Router(name="upgrade")

STAT_MAP = {
    "hp": ("hp", "❤️ HP"),
    "strength": ("strength", "⚔ Сила"),
    "crit": ("crit", "🎯 Крит"),
    "evasion": ("evasion", "💨 Уклонение"),
}


@router.callback_query(F.data.startswith("upgrade:"))
async def upgrade_handler(call: CallbackQuery) -> None:
    stat = call.data.split(":")[1]
    if stat not in STAT_MAP:
        await call.answer("Неизвестная характеристика.", show_alert=True)
        return

    column, label = STAT_MAP[stat]
    cost = PLAYER_UPGRADE_COST[stat]
    gain = PLAYER_UPGRADE_GAIN[stat]
    exp_cost = PLAYER_UPGRADE_EXP

    user = await ensure_user(call.from_user.id, call.from_user.username)
    if user["gold"] < cost:
        await call.answer(f"Не хватает Gold (нужно {cost:,}).", show_alert=True)
        return
    if user["exp"] < exp_cost:
        await call.answer(f"Не хватает опыта (нужно {exp_cost}).", show_alert=True)
        return

    await add_gold(call.from_user.id, -cost)
    await update_user(
        call.from_user.id,
        exp=user["exp"] - exp_cost,
        **{column: user[column] + gain},
    )
    await call.answer(f"+{gain} к {label.split(' ', 1)[1]} · −{cost:,}g · −{exp_cost} опыта")

    user = await ensure_user(call.from_user.id, call.from_user.username)
    text = (
        "⬆ <b>Прокачка персонажа</b>\n\n"
        f"❤️ HP: <b>{user['hp']}</b>  ·  ⚔ Сила: <b>{user['strength']}</b>\n"
        f"🎯 Крит: <b>{user['crit']}%</b>  ·  💨 Уклонение: <b>{user['evasion']}%</b>\n\n"
        f"💰 Gold: <b>{user['gold']:,}</b> · ✨ Опыт: <b>{user['exp']}</b>\n\n"
        "Каждое улучшение тратит Gold и опыт:\n"
        f"• ❤️ +{PLAYER_UPGRADE_GAIN['hp']} HP — <b>{PLAYER_UPGRADE_COST['hp']}</b>g + {exp_cost} опыта\n"
        f"• ⚔ +{PLAYER_UPGRADE_GAIN['strength']} силы — <b>{PLAYER_UPGRADE_COST['strength']}</b>g + {exp_cost} опыта\n"
        f"• 🎯 +{PLAYER_UPGRADE_GAIN['crit']}% крита — <b>{PLAYER_UPGRADE_COST['crit']}</b>g + {exp_cost} опыта\n"
        f"• 💨 +{PLAYER_UPGRADE_GAIN['evasion']}% уклонения — <b>{PLAYER_UPGRADE_COST['evasion']}</b>g + {exp_cost} опыта"
    )
    await call.message.edit_text(text, reply_markup=upgrade_kb())
