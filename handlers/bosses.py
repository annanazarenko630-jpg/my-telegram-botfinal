"""Бои с боссами."""

from __future__ import annotations

import random

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import (
    create_pet, ensure_user, increment_counter, list_deck,
    log_boss, reset_daily_counters_if_needed,
)
from keyboards.inline import after_fight_kb, boss_view_kb, bosses_kb
from models.bosses import boss_by_id
from models.constants import COOLDOWNS, MAX_DAILY_BOSS, RARITIES
from services.combat import build_boss_fighter, build_player_fighter, simulate_fight
from services.economy import grant_rewards, reward_constant
from services.pet_generator import make_pet_stats
from utils.cooldowns import check_and_set_cooldown
from utils.formatters import fmt_timedelta_short

router = Router(name="bosses")


@router.callback_query(F.data == "boss:locked")
async def locked(call: CallbackQuery) -> None:
    await call.answer("Этот босс пока заблокирован — подними уровень.", show_alert=True)


@router.callback_query(F.data.startswith("boss:view:"))
async def boss_view(call: CallbackQuery) -> None:
    boss_id = int(call.data.split(":")[2])
    boss = boss_by_id(boss_id)
    if not boss:
        await call.answer("Босс не найден.", show_alert=True)
        return
    text = (
        f"👹 <b>{boss['name']}</b>\n\n"
        f"Уровень доступа: <b>{boss['level_required']}</b>\n"
        f"❤️ HP: <b>{boss['hp']:,}</b>\n"
        f"⚔ Сила: <b>{boss['strength']}</b>\n"
        f"🎯 Крит: <b>{boss['crit']}%</b>\n"
        f"💨 Уклонение: <b>{boss['evasion']}%</b>\n\n"
        f"💰 Награда: <b>{boss['gold']:,}</b> Gold\n"
        f"✨ Опыт: <b>{boss['exp']}</b>\n"
        f"🎁 Шанс редкого дропа: <b>{int(boss['rare_drop_chance']*100)}%</b>"
    )
    await call.message.edit_text(text, reply_markup=boss_view_kb(boss))
    await call.answer()


@router.callback_query(F.data.startswith("boss:fight:"))
async def boss_fight(call: CallbackQuery) -> None:
    boss_id = int(call.data.split(":")[2])
    boss = boss_by_id(boss_id)
    if not boss:
        await call.answer("Босс не найден.", show_alert=True)
        return

    user = await ensure_user(call.from_user.id, call.from_user.username)
    await reset_daily_counters_if_needed(user["user_id"])
    user = await ensure_user(call.from_user.id, call.from_user.username)

    if user["level"] < boss["level_required"]:
        await call.answer("Босс ещё заблокирован для тебя.", show_alert=True)
        return
    if user["daily_boss"] >= MAX_DAILY_BOSS:
        await call.answer(f"Лимит {MAX_DAILY_BOSS} боёв с боссами в сутки.", show_alert=True)
        return

    cd = await check_and_set_cooldown(user["user_id"], "boss", COOLDOWNS["boss"])
    if cd is not None:
        await call.answer(
            f"Босс восстанавливается. Подожди {fmt_timedelta_short(cd)}.",
            show_alert=True,
        )
        return

    deck = await list_deck(user["user_id"])
    me = build_player_fighter(user["username"] or f"id{user['user_id']}", user, deck)
    bf = build_boss_fighter(boss)

    result = simulate_fight(me, bf, max_rounds=40)
    win = result.winner_name == me.name

    await increment_counter(user["user_id"], "daily_boss")
    drop_text = ""
    if win:
        await increment_counter(user["user_id"], "boss_kills")
        gained_g, gained_e, levels = await grant_rewards(
            user["user_id"], boss["gold"], boss["exp"] + reward_constant("boss_win")
        )
        await log_boss(user["user_id"], boss_id, True, gained_g)
        outcome = (
            f"🏆 <b>{boss['name']} повержен!</b>\n"
            f"💰 +{gained_g:,}g · ✨ +{gained_e} опыта"
        )
        if levels:
            outcome += f"\n📈 Уровень повышен на {levels}!"
        # Шанс редкого дропа
        if random.random() < boss["rare_drop_chance"]:
            stats = make_pet_stats(boss["drop_rarity"])
            await create_pet(
                owner_id=user["user_id"],
                name=stats["name"], rarity=boss["drop_rarity"],
                strength=stats["strength"], crit=stats["crit"], evasion=stats["evasion"],
                sell_price=stats["sell_price"],
                hatched=True, hatch_finish_at=None,
            )
            info = RARITIES[boss["drop_rarity"]]
            drop_text = f"\n🎉 Дроп: {info['icon']} <b>{stats['name']}</b> ({info['name']})!"
    else:
        gained_g, gained_e, _ = await grant_rewards(
            user["user_id"], 0, reward_constant("boss_loss")
        )
        await log_boss(user["user_id"], boss_id, False, 0)
        outcome = (
            f"💀 Босс <b>{boss['name']}</b> оказался сильнее.\n"
            f"✨ +{gained_e} опыта в утешение."
        )

    log_text = "\n".join(result.log)
    text = (
        f"⚔ <b>Бой с боссом</b>: {boss['name']}\n\n"
        f"{log_text}\n\n"
        f"{outcome}{drop_text}"
    )
    user2 = await ensure_user(call.from_user.id, call.from_user.username)
    await call.message.edit_text(text, reply_markup=bosses_kb(user2["level"]))
    await call.answer()
