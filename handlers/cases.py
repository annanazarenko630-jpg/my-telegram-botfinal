"""Открытие кейсов."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import ensure_user
from keyboards.inline import case_view_kb, cases_kb
from models.cases import CASES
from models.constants import RARITIES
from services.rewards import buy_and_open_case

router = Router(name="cases")


@router.callback_query(F.data.startswith("case:view:"))
async def case_view(call: CallbackQuery) -> None:
    key = call.data.split(":")[2]
    case = CASES.get(key)
    if not case:
        await call.answer("Кейс не найден.", show_alert=True)
        return
    drops_text = "\n".join(
        f"  • {RARITIES[d['rarity']]['icon']} {RARITIES[d['rarity']]['name']} — {d['weight']}%"
        for d in case["drops"]
    )
    excl = " 👑 (только для MYTHIC)" if case["exclusive"] else ""
    text = (
        f"{case['icon']} <b>{case['name']}</b>{excl}\n\n"
        f"💰 Цена: <b>{case['price']:,}</b> Gold\n"
        f"💵 Gold внутри: <b>{case['gold_range'][0]:,} – {case['gold_range'][1]:,}</b>\n"
        f"⚡ Шанс бустера: <b>{int(case['booster_chance']*100)}%</b>\n\n"
        f"<b>Содержимое (вероятности):</b>\n{drops_text}"
    )
    await call.message.edit_text(text, reply_markup=case_view_kb(key))
    await call.answer()


@router.callback_query(F.data.startswith("case:open:"))
async def case_open(call: CallbackQuery) -> None:
    key = call.data.split(":")[2]
    if key not in CASES:
        await call.answer("Кейс не найден.", show_alert=True)
        return
    user = await ensure_user(call.from_user.id, call.from_user.username)
    ok, text = await buy_and_open_case(user, key)
    if not ok:
        await call.answer(text, show_alert=True)
        return
    await call.message.edit_text(text, reply_markup=cases_kb())
    await call.answer()
