"""PvP-арена."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import (
    add_mmr, ensure_user, find_pvp_opponent, increment_counter, list_deck,
    log_pvp, reset_daily_counters_if_needed,
)
from keyboards.inline import after_fight_kb
from models.constants import (
    COOLDOWNS, MAX_DAILY_PVP, MMR_LOSS, MMR_WIN, PVP_GOLD_BASE,
)
from services.combat import build_player_fighter, simulate_fight
from services.economy import grant_rewards, reward_constant
from utils.cooldowns import check_and_set_cooldown
from utils.formatters import fmt_timedelta_short

router = Router(name="arena")


@router.callback_query(F.data == "arena:fight")
async def fight(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    await reset_daily_counters_if_needed(user["user_id"])
    user = await ensure_user(call.from_user.id, call.from_user.username)

    if user["daily_pvp"] >= MAX_DAILY_PVP:
        await call.answer(f"Лимит {MAX_DAILY_PVP} боёв в сутки исчерпан.", show_alert=True)
        return

    cd = await check_and_set_cooldown(user["user_id"], "pvp", COOLDOWNS["pvp"])
    if cd is not None:
        await call.answer(
            f"Подожди {fmt_timedelta_short(cd)} перед следующим боем.",
            show_alert=True,
        )
        return

    opponent = await find_pvp_opponent(user["user_id"], user["mmr"])
    if not opponent:
        await call.answer("Не нашлось ни одного соперника. Позови друзей в бот!", show_alert=True)
        return

    my_deck = await list_deck(user["user_id"])
    op_deck = await list_deck(opponent["user_id"])

    me = build_player_fighter(user["username"] or f"id{user['user_id']}", user, my_deck)
    op = build_player_fighter(opponent["username"] or f"id{opponent['user_id']}", opponent, op_deck)

    result = simulate_fight(me, op)
    win = result.winner_name == me.name

    # Награды и MMR
    gold_reward = int(PVP_GOLD_BASE * (1 + user["level"] / 10))
    if win:
        await increment_counter(user["user_id"], "wins")
        await add_mmr(user["user_id"], MMR_WIN)
        # Победителю — gold + exp; противнику — небольшое поражение по MMR
        await increment_counter(opponent["user_id"], "losses")
        await add_mmr(opponent["user_id"], -MMR_LOSS)
        gained_g, gained_e, levels = await grant_rewards(
            user["user_id"], gold_reward, reward_constant("pvp_win")
        )
        await log_pvp(user["user_id"], opponent["user_id"], user["user_id"], gained_g, MMR_WIN)
        outcome = (
            f"🏆 <b>Победа!</b>\n"
            f"💰 +{gained_g:,}g · ✨ +{gained_e} опыта · 🏅 +{MMR_WIN} MMR"
        )
        if levels:
            outcome += f"\n📈 Уровень повышен на {levels}!"
    else:
        await increment_counter(user["user_id"], "losses")
        await add_mmr(user["user_id"], -MMR_LOSS)
        await increment_counter(opponent["user_id"], "wins")
        await add_mmr(opponent["user_id"], MMR_WIN)
        gained_g, gained_e, _ = await grant_rewards(
            user["user_id"], 0, reward_constant("pvp_loss")
        )
        await log_pvp(user["user_id"], opponent["user_id"], opponent["user_id"], 0, -MMR_LOSS)
        outcome = (
            f"💀 <b>Поражение!</b>\n"
            f"✨ +{gained_e} опыта · 🏅 −{MMR_LOSS} MMR"
        )

    await increment_counter(user["user_id"], "daily_pvp")

    log_text = "\n".join(result.log)
    text = (
        f"⚔ <b>Бой PvP</b>\n"
        f"Противник: <b>{op.name}</b> (MMR {opponent['mmr']})\n\n"
        f"{log_text}\n\n"
        f"{outcome}"
    )
    await call.message.edit_text(text, reply_markup=after_fight_kb("arena"))
    await call.answer()
