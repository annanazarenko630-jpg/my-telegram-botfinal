"""Управление колодой."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import (
    count_in_deck, get_pet, list_deck, list_pets, update_pet,
)
from keyboards.inline import deck_kb, main_menu_kb
from models.constants import DECK_SIZE

router = Router(name="deck")


async def _refresh_deck_view(call: CallbackQuery) -> None:
    deck = await list_deck(call.from_user.id)
    pets = await list_pets(call.from_user.id, only_hatched=True)
    text = (
        "📦 <b>Колода</b>\n\n"
        f"В колоде: <b>{len(deck)}</b> / {DECK_SIZE}\n\n"
        "Жми на питомца, чтобы добавить или убрать."
    )
    await call.message.edit_text(text, reply_markup=deck_kb(deck, pets))


@router.callback_query(F.data.startswith("deck:add:"))
async def deck_add(call: CallbackQuery) -> None:
    pet_id = int(call.data.split(":")[2])
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return
    if pet["on_market"] or not pet["hatched"]:
        await call.answer("Этого питомца сейчас нельзя добавить.", show_alert=True)
        return
    if await count_in_deck(call.from_user.id) >= DECK_SIZE:
        await call.answer(f"Колода полная ({DECK_SIZE}).", show_alert=True)
        return
    await update_pet(pet_id, in_deck=1)
    await call.answer("Добавлен в колоду.")
    await _refresh_deck_view(call)


@router.callback_query(F.data.startswith("deck:remove:"))
async def deck_remove(call: CallbackQuery) -> None:
    pet_id = int(call.data.split(":")[2])
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return
    await update_pet(pet_id, in_deck=0)
    await call.answer("Убран из колоды.")
    await _refresh_deck_view(call)
