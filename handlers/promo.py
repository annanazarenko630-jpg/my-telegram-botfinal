"""Команда /promo <код> — активация промокодов на Gold.

Каждый промокод можно активировать только один раз на игрока.
Коды нечувствительны к регистру (HATCH2026 == hatch2026).
"""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from database.queries import (
    add_gold, ensure_user, has_redeemed_promo, log_promo_redemption,
)
from models.constants import PROMO_CODES

router = Router(name="promo")
logger = logging.getLogger("pet_hatch_arena.promo")


@router.message(Command("promo"))
async def cmd_promo(message: Message) -> None:
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer(
            "🎟 <b>Активация промокода</b>\n\n"
            "Использование: <code>/promo КОД</code>\n"
            "Например: <code>/promo HATCH2026</code>"
        )
        return

    code = parts[1].strip().upper()
    user = await ensure_user(message.from_user.id, message.from_user.username)

    if code not in PROMO_CODES:
        await message.answer("❌ Такого промокода не существует или он уже не действует.")
        return

    if await has_redeemed_promo(user["user_id"], code):
        await message.answer("⚠ Ты уже активировал этот промокод ранее.")
        return

    gold = PROMO_CODES[code]
    await add_gold(user["user_id"], gold)
    await log_promo_redemption(user["user_id"], code, gold)
    logger.info("🎟 Promo redeemed: user=%s code=%s gold=%s", user["user_id"], code, gold)

    await message.answer(
        f"🎉 <b>Промокод активирован!</b>\n\n"
        f"Код: <code>{code}</code>\n"
        f"💰 Начислено: <b>+{gold:,} Gold</b>\n\n"
        f"<i>Один промокод можно активировать только один раз.</i>"
    )
