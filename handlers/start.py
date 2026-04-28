"""Команда /start, приветствие новичка и одноразовое стартовое промо."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from database.queries import add_gold, ensure_user, list_pets, update_user
from keyboards.inline import main_menu_kb
from models.constants import (
    RARITIES, STARTING_GOLD, STARTING_PROMO_GOLD, STARTING_PROMO_RARITY,
)
from services.pet_generator import hatch_egg_for_user
from utils.messaging import send_main_menu

router = Router(name="start")


WELCOME = (
    "🥚 <b>Pet Hatch Arena</b>\n\n"
    "Добро пожаловать в мир, где питомцы вылупляются из яиц редкости, "
    "сражаются на арене и одолевают могучих боссов.\n\n"
    "🎮 <b>Что можно делать:</b>\n"
    "• 🥚 Высиживать яйца 5 редкостей\n"
    "• ⬆ Прокачивать персонажа и питомцев\n"
    "• ⚔ Сражаться на арене (PvP)\n"
    "• 👹 Идти на 10 могучих боссов\n"
    "• 🛒 Торговать на рынке\n"
    "• 🎁 Получать ежедневные награды (streak до 30 дней)\n"
    "• 🎲 Открывать кейсы\n\n"
    "Выбирай раздел в меню ниже ⬇"
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = await ensure_user(message.from_user.id, message.from_user.username)

    pets = await list_pets(user["user_id"], only_hatched=False, limit=1)
    welcome_extra_lines: list[str] = []

    # 1) Стартовый питомец для нового игрока (без списания gold).
    if not pets:
        _, stats, _, _ = await hatch_egg_for_user(
            user_id=user["user_id"],
            player_level=user["level"],
            donate_status=user["donate_status"],
            forced_rarity="common",
        )
        welcome_extra_lines.append(
            f"🐾 Стартовый питомец: <b>{stats['name']}</b> "
            f"(сила {stats['strength']}) уже у тебя!"
        )

    # 2) Одноразовое стартовое промо (среднее по щедрости):
    #    +STARTING_PROMO_GOLD к базе и один бесплатный редкий питомец.
    promo_claimed = "start_promo_claimed" in user.keys() and user["start_promo_claimed"]
    if not promo_claimed:
        await add_gold(user["user_id"], STARTING_PROMO_GOLD)
        _, promo_stats, _, _ = await hatch_egg_for_user(
            user_id=user["user_id"],
            player_level=user["level"],
            donate_status=user["donate_status"],
            forced_rarity=STARTING_PROMO_RARITY,
        )
        await update_user(user["user_id"], start_promo_claimed=1)

        info = RARITIES[STARTING_PROMO_RARITY]
        total_gold = STARTING_GOLD + STARTING_PROMO_GOLD
        welcome_extra_lines.append("")
        welcome_extra_lines.append("🎁 <b>Стартовый бонус для новичка:</b>")
        welcome_extra_lines.append(f"• 💰 +{STARTING_PROMO_GOLD} Gold (всего {total_gold} на старте)")
        welcome_extra_lines.append(
            f"• {info['icon']} Бесплатный {info['name'].lower()} питомец — "
            f"<b>{promo_stats['name']}</b> (сила {promo_stats['strength']})"
        )
        welcome_extra_lines.append(
            "<i>Этого хватит, чтобы сразу попробовать арену и боссов.</i>"
        )

    welcome_extra = ("\n\n" + "\n".join(welcome_extra_lines)) if welcome_extra_lines else ""
    await send_main_menu(message, WELCOME + welcome_extra, reply_markup=main_menu_kb())


@router.message(F.text.in_({"/menu", "/help"}))
async def cmd_menu(message: Message) -> None:
    await ensure_user(message.from_user.id, message.from_user.username)
    await send_main_menu(message, "📋 <b>Главное меню</b>", reply_markup=main_menu_kb())
