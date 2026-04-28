"""Рынок питомцев."""

from __future__ import annotations

from typing import Optional

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import (
    add_gold, ensure_user, get_listing, list_market, list_my_listings,
    remove_listing, update_pet,
)
from keyboards.inline import (
    market_filters_kb, market_listings_kb, market_view_kb, my_listings_kb,
)
from models.constants import RARITIES, RARITY_ORDER

router = Router(name="market")


def _parse_filter(token: str) -> Optional[str]:
    if token == "all":
        return None
    if token in RARITY_ORDER:
        return token
    return None


@router.callback_query(F.data.startswith("market:filter:"))
async def market_filter(call: CallbackQuery) -> None:
    token = call.data.split(":")[2]
    rarity = _parse_filter(token)
    rows = await list_market(rarity=rarity, limit=20)
    if not rows:
        text = "🛒 <b>Рынок</b>\n\nСейчас нет ни одного выставленного питомца."
        await call.message.edit_text(text, reply_markup=market_filters_kb(rarity))
    else:
        title = "Все" if rarity is None else RARITIES[rarity]["name"]
        text = f"🛒 <b>Рынок · {title}</b>\nВыбери питомца:"
        await call.message.edit_text(text, reply_markup=market_listings_kb(rows, rarity))
    await call.answer()


@router.callback_query(F.data == "market:mine")
async def market_mine(call: CallbackQuery) -> None:
    rows = await list_my_listings(call.from_user.id)
    if not rows:
        text = "📋 У тебя пока нет активных объявлений на рынке."
        await call.message.edit_text(text, reply_markup=market_filters_kb())
    else:
        await call.message.edit_text(
            f"📋 <b>Мои объявления</b> ({len(rows)})",
            reply_markup=my_listings_kb(rows),
        )
    await call.answer()


@router.callback_query(F.data.startswith("market:view:"))
async def market_view(call: CallbackQuery) -> None:
    market_id = int(call.data.split(":")[2])
    row = await get_listing(market_id)
    if not row:
        await call.answer("Объявление уже снято.", show_alert=True)
        await call.message.edit_text("🛒 <b>Рынок</b>\nВыбери фильтр:", reply_markup=market_filters_kb())
        return
    info = RARITIES[row["rarity"]]
    is_mine = row["seller_id"] == call.from_user.id
    pet = await _pet_full(row)
    text = (
        f"{info['icon']} <b>{row['name']}</b> ({info['name']})\n"
        f"Уровень: <b>{row['level']}</b>\n"
        f"⚔ {pet['strength']} · 🎯 {pet['crit']}% · 💨 {pet['evasion']}%\n\n"
        f"💰 Цена: <b>{row['price']:,}</b> Gold\n"
        f"Продавец: <code>{row['seller_id']}</code>"
    )
    await call.message.edit_text(text, reply_markup=market_view_kb(market_id, is_mine))
    await call.answer()


async def _pet_full(market_row) -> dict:
    from database.queries import get_pet
    p = await get_pet(market_row["pet_id"])
    if not p:
        return {"strength": 0, "crit": 0, "evasion": 0}
    return {"strength": p["strength"], "crit": p["crit"], "evasion": p["evasion"]}


@router.callback_query(F.data.startswith("market:cancel:"))
async def market_cancel(call: CallbackQuery) -> None:
    market_id = int(call.data.split(":")[2])
    row = await get_listing(market_id)
    if not row:
        await call.answer("Объявление уже снято.", show_alert=True)
        return
    if row["seller_id"] != call.from_user.id:
        await call.answer("Это не твоё объявление.", show_alert=True)
        return
    await remove_listing(market_id)
    await call.answer(f"Снято с продажи: {row['name']}", show_alert=True)
    rows = await list_my_listings(call.from_user.id)
    if rows:
        await call.message.edit_text(
            f"📋 <b>Мои объявления</b> ({len(rows)})",
            reply_markup=my_listings_kb(rows),
        )
    else:
        await call.message.edit_text(
            "🛒 <b>Рынок</b>\nВыбери фильтр:",
            reply_markup=market_filters_kb(),
        )


@router.callback_query(F.data.startswith("market:buy:"))
async def market_buy(call: CallbackQuery) -> None:
    market_id = int(call.data.split(":")[2])
    row = await get_listing(market_id)
    if not row:
        await call.answer("Объявление уже снято.", show_alert=True)
        return
    if row["seller_id"] == call.from_user.id:
        await call.answer("Нельзя купить своё объявление.", show_alert=True)
        return

    user = await ensure_user(call.from_user.id, call.from_user.username)
    if user["gold"] < row["price"]:
        await call.answer(
            f"Недостаточно Gold. Нужно {row['price']:,}, у тебя {user['gold']:,}.",
            show_alert=True,
        )
        return

    # Транзакция: списываем у покупателя, начисляем продавцу, передаём питомца
    await add_gold(call.from_user.id, -row["price"])
    await add_gold(row["seller_id"], row["price"])
    await update_pet(row["pet_id"], owner_id=call.from_user.id, on_market=0, in_deck=0)
    await remove_listing(market_id)

    await call.answer(f"Куплено: {row['name']} за {row['price']:,}g!", show_alert=True)
    rows = await list_market(limit=20)
    if rows:
        await call.message.edit_text(
            f"🛒 Покупка совершена! <b>{row['name']}</b> теперь твой.\n\nДругие предложения:",
            reply_markup=market_listings_kb(rows, None),
        )
    else:
        await call.message.edit_text(
            f"🛒 Покупка совершена! <b>{row['name']}</b> теперь твой.",
            reply_markup=market_filters_kb(),
        )
