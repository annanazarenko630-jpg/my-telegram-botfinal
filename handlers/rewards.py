"""Ежедневные награды (streak)."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import ensure_user
from keyboards.inline import rewards_kb
from services.rewards import claim_daily

router = Router(name="rewards")


@router.callback_query(F.data == "rewards:daily")
async def daily_claim(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    ok, msg = await claim_daily(user)
    await call.answer(ok and "Награда получена!" or "Уже получена.", show_alert=not ok)

    user = await ensure_user(call.from_user.id, call.from_user.username)
    text = (
        msg + "\n\n"
        f"🔥 Текущий streak: <b>{user['streak_days']}</b> дн."
    )
    await call.message.edit_text(text, reply_markup=rewards_kb(False))
