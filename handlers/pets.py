"""Просмотр и улучшение питомцев."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from database.queries import (
    add_gold, count_in_deck, delete_pet, ensure_user, get_pet,
    list_pets, update_pet, add_listing,
)
from keyboards.inline import (
    main_menu_kb, pet_market_price_kb, pet_view_kb, pets_list_kb,
)
from models.constants import (
    DECK_SIZE, PET_LEVEL_UP_FACTOR, PET_UPGRADE_COST, PET_UPGRADE_GAIN,
)
from utils.formatters import fmt_pet_full

router = Router(name="pets")


class MarketSell(StatesGroup):
    waiting_price = State()


def _upgrade_cost(stat: str, pet_level: int) -> int:
    base = PET_UPGRADE_COST[stat]
    return int(base * (PET_LEVEL_UP_FACTOR ** (pet_level - 1)))


@router.callback_query(F.data.startswith("pet:view:"))
async def pet_view(call: CallbackQuery) -> None:
    pet_id = int(call.data.split(":")[2])
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return
    if pet["on_market"]:
        await call.answer("Этот питомец сейчас на рынке.", show_alert=True)
        return

    user = await ensure_user(call.from_user.id, call.from_user.username)
    cost_str = _upgrade_cost("strength", pet["level"])
    cost_crit = _upgrade_cost("crit", pet["level"])
    cost_eva = _upgrade_cost("evasion", pet["level"])

    text = (
        fmt_pet_full(pet) +
        f"\n\n💰 Твой Gold: <b>{user['gold']:,}</b>\n"
        f"Стоимость прокачки:\n"
        f"⚔ +{PET_UPGRADE_GAIN['strength']} силы — <b>{cost_str:,}</b>g\n"
        f"🎯 +{PET_UPGRADE_GAIN['crit']}% крита — <b>{cost_crit:,}</b>g\n"
        f"💨 +{PET_UPGRADE_GAIN['evasion']}% уклонения — <b>{cost_eva:,}</b>g"
    )
    await call.message.edit_text(text, reply_markup=pet_view_kb(pet))
    await call.answer()


@router.callback_query(F.data.startswith("pet:up:"))
async def pet_upgrade(call: CallbackQuery) -> None:
    _, _, stat, pid = call.data.split(":")
    pet_id = int(pid)
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return

    user = await ensure_user(call.from_user.id, call.from_user.username)
    cost = _upgrade_cost(stat, pet["level"])
    if user["gold"] < cost:
        await call.answer(f"Не хватает Gold: нужно {cost:,}", show_alert=True)
        return

    gain = PET_UPGRADE_GAIN[stat]
    new_value = pet[stat] + gain
    new_level = pet["level"] + 1
    await add_gold(user["user_id"], -cost)
    await update_pet(pet_id, **{stat: new_value, "level": new_level})

    await call.answer(f"+{gain} к {stat}! −{cost:,}g", show_alert=False)

    pet = await get_pet(pet_id)
    user = await ensure_user(call.from_user.id, call.from_user.username)
    cost_str = _upgrade_cost("strength", pet["level"])
    cost_crit = _upgrade_cost("crit", pet["level"])
    cost_eva = _upgrade_cost("evasion", pet["level"])
    text = (
        fmt_pet_full(pet) +
        f"\n\n💰 Твой Gold: <b>{user['gold']:,}</b>\n"
        f"Стоимость прокачки:\n"
        f"⚔ +{PET_UPGRADE_GAIN['strength']} силы — <b>{cost_str:,}</b>g\n"
        f"🎯 +{PET_UPGRADE_GAIN['crit']}% крита — <b>{cost_crit:,}</b>g\n"
        f"💨 +{PET_UPGRADE_GAIN['evasion']}% уклонения — <b>{cost_eva:,}</b>g"
    )
    await call.message.edit_text(text, reply_markup=pet_view_kb(pet))


@router.callback_query(F.data.startswith("pet:deck:"))
async def pet_deck_toggle(call: CallbackQuery) -> None:
    pet_id = int(call.data.split(":")[2])
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return

    if pet["in_deck"]:
        await update_pet(pet_id, in_deck=0)
        await call.answer("Убрал из колоды.")
    else:
        in_deck = await count_in_deck(call.from_user.id)
        if in_deck >= DECK_SIZE:
            await call.answer(f"Колода уже полная ({DECK_SIZE}/{DECK_SIZE}).", show_alert=True)
            return
        await update_pet(pet_id, in_deck=1)
        await call.answer("Добавил в колоду!")

    pet = await get_pet(pet_id)
    user = await ensure_user(call.from_user.id, call.from_user.username)
    cost_str = _upgrade_cost("strength", pet["level"])
    cost_crit = _upgrade_cost("crit", pet["level"])
    cost_eva = _upgrade_cost("evasion", pet["level"])
    text = (
        fmt_pet_full(pet) +
        f"\n\n💰 Твой Gold: <b>{user['gold']:,}</b>\n"
        f"Стоимость прокачки:\n"
        f"⚔ +{PET_UPGRADE_GAIN['strength']} силы — <b>{cost_str:,}</b>g\n"
        f"🎯 +{PET_UPGRADE_GAIN['crit']}% крита — <b>{cost_crit:,}</b>g\n"
        f"💨 +{PET_UPGRADE_GAIN['evasion']}% уклонения — <b>{cost_eva:,}</b>g"
    )
    await call.message.edit_text(text, reply_markup=pet_view_kb(pet))


@router.callback_query(F.data.startswith("pet:sell:"))
async def pet_sell(call: CallbackQuery) -> None:
    pet_id = int(call.data.split(":")[2])
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return
    price = pet["sell_price"]
    name = pet["name"]
    await add_gold(call.from_user.id, price)
    await delete_pet(pet_id)
    await call.answer(f"Продано! +{price:,}g", show_alert=True)

    pets = await list_pets(call.from_user.id, only_hatched=True)
    if pets:
        await call.message.edit_text(
            f"💰 Питомец <b>{name}</b> продан за <b>{price:,}</b> Gold.\n\n"
            f"🐾 <b>Твои питомцы</b> ({len(pets)}):",
            reply_markup=pets_list_kb(pets),
        )
    else:
        await call.message.edit_text(
            f"💰 Питомец <b>{name}</b> продан за <b>{price:,}</b> Gold.\n\n"
            "У тебя больше нет вылупившихся питомцев.",
            reply_markup=main_menu_kb(),
        )


@router.callback_query(F.data.startswith("pet:market:"))
async def pet_to_market(call: CallbackQuery) -> None:
    pet_id = int(call.data.split(":")[2])
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return

    text = (
        fmt_pet_full(pet) +
        "\n\n🛒 Выбери цену для рынка или укажи свою:"
    )
    await call.message.edit_text(text, reply_markup=pet_market_price_kb(pet_id))
    await call.answer()


@router.callback_query(F.data.startswith("market:list:"))
async def market_list_quick(call: CallbackQuery) -> None:
    _, _, pid, price_str = call.data.split(":")
    pet_id = int(pid)
    price = int(price_str)
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != call.from_user.id:
        await call.answer("Питомец не найден.", show_alert=True)
        return
    if pet["on_market"]:
        await call.answer("Уже на рынке.", show_alert=True)
        return

    await add_listing(pet_id, call.from_user.id, price)
    await call.answer(f"Выставлен за {price:,}g!", show_alert=True)

    pets = await list_pets(call.from_user.id, only_hatched=True)
    if pets:
        await call.message.edit_text(
            f"🛒 <b>{pet['name']}</b> выставлен за <b>{price:,}</b> Gold.\n\n"
            f"🐾 <b>Твои питомцы</b> ({len(pets)}):",
            reply_markup=pets_list_kb(pets),
        )
    else:
        await call.message.edit_text(
            f"🛒 <b>{pet['name']}</b> выставлен за <b>{price:,}</b> Gold.",
            reply_markup=main_menu_kb(),
        )


@router.callback_query(F.data.startswith("market:custom:"))
async def market_custom_price(call: CallbackQuery, state: FSMContext) -> None:
    pet_id = int(call.data.split(":")[2])
    await state.update_data(pet_id=pet_id)
    await state.set_state(MarketSell.waiting_price)
    await call.message.answer(
        "✏ Отправь свою цену в Gold (от 10 до 10 000 000):"
    )
    await call.answer()


@router.message(MarketSell.waiting_price)
async def market_custom_price_input(message: Message, state: FSMContext) -> None:
    txt = (message.text or "").strip().replace(" ", "").replace(",", "")
    if not txt.isdigit():
        await message.answer("Цена должна быть числом. Попробуй ещё раз.")
        return
    price = int(txt)
    if price < 10 or price > 10_000_000:
        await message.answer("Цена должна быть от 10 до 10 000 000.")
        return
    data = await state.get_data()
    pet_id = int(data.get("pet_id", 0))
    pet = await get_pet(pet_id)
    if not pet or pet["owner_id"] != message.from_user.id or pet["on_market"]:
        await state.clear()
        await message.answer("Питомец недоступен.", reply_markup=main_menu_kb())
        return
    await add_listing(pet_id, message.from_user.id, price)
    await state.clear()
    await message.answer(
        f"🛒 <b>{pet['name']}</b> выставлен на рынок за <b>{price:,}</b> Gold.",
        reply_markup=main_menu_kb(),
    )
