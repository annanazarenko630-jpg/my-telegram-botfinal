"""Маршрутизация callback'ов главного меню."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import (
    count_in_deck, ensure_user, hatch_finished_pets, list_pets,
)
from keyboards.inline import (
    bosses_kb, cases_kb, donate_kb, eggs_kb, main_menu_kb,
    market_filters_kb, profile_kb, rating_kb, rewards_kb, settings_kb,
    upgrade_kb, arena_kb, pets_list_kb,
)
from utils.formatters import fmt_user_profile
from utils.messaging import safe_edit, replace_with_main_menu
from datetime import date


router = Router(name="menu")


@router.callback_query(F.data == "menu:main")
async def open_main(call: CallbackQuery) -> None:
    await replace_with_main_menu(
        call.message, "📋 <b>Главное меню</b>", reply_markup=main_menu_kb()
    )
    await call.answer()


@router.callback_query(F.data == "menu:eggs")
async def open_eggs(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    await hatch_finished_pets(user["user_id"])
    from database.queries import list_eggs
    eggs = await list_eggs(user["user_id"])
    from utils.formatters import remaining_seconds, fmt_timedelta_short
    from models.constants import RARITIES, INSTANT_HATCH_LEVEL

    text_lines = [
        "🥚 <b>Инкубатор</b>",
        "",
        f"💰 Твой Gold: <b>{user['gold']:,}</b>",
        f"📈 Уровень: <b>{user['level']}</b>",
    ]
    if user["level"] < INSTANT_HATCH_LEVEL:
        text_lines.append(
            f"⚡ Пока ты ниже {INSTANT_HATCH_LEVEL}-го уровня — яйца вылупляются <b>мгновенно</b> "
            f"(но всё равно платно)."
        )
    else:
        text_lines.append("⏳ С 5-го уровня яйца требуют времени для вылупления.")
    text_lines.append("Выбери яйцо нужной редкости — Gold спишется сразу.")

    text_lines.append("")
    if eggs:
        text_lines.append("⏳ <b>В процессе вылупления:</b>")
        for e in eggs[:10]:
            info = RARITIES[e["rarity"]]
            secs = remaining_seconds(e["hatch_finish_at"])
            text_lines.append(
                f"• {info['icon']} {e['name']} ({info['name']}) — {fmt_timedelta_short(secs)}"
            )
    else:
        text_lines.append("Сейчас в инкубаторе пусто.")

    text_lines.append("")
    text_lines.append("Выбери действие:")

    await safe_edit(call.message, 
        "\n".join(text_lines),
        reply_markup=eggs_kb(can_hatch=True, eggs_count=len(eggs)),
    )
    await call.answer()


@router.callback_query(F.data == "menu:pets")
async def open_pets(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    await hatch_finished_pets(user["user_id"])
    pets = await list_pets(user["user_id"], only_hatched=True)
    if not pets:
        await safe_edit(call.message, 
            "🐾 У тебя ещё нет вылупившихся питомцев.\n"
            "Загляни в раздел 🥚 <b>Яйца</b>, чтобы начать.",
            reply_markup=main_menu_kb(),
        )
    else:
        await safe_edit(call.message, 
            f"🐾 <b>Твои питомцы</b> ({len(pets)})\nВыбери для просмотра и улучшения:",
            reply_markup=pets_list_kb(pets),
        )
    await call.answer()


@router.callback_query(F.data == "menu:arena")
async def open_arena(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    deck = await count_in_deck(user["user_id"])
    text = (
        "⚔ <b>Арена PvP</b>\n\n"
        f"🏅 Твой MMR: <b>{user['mmr']}</b>\n"
        f"📦 Питомцев в колоде: <b>{deck}</b>\n"
        f"⚔ Победы: <b>{user['wins']}</b> · Поражения: <b>{user['losses']}</b>\n\n"
        "Найди соперника по своему рейтингу.\nИтог боя зависит от силы, крита, уклонения и колоды."
    )
    await safe_edit(call.message, text, reply_markup=arena_kb())
    await call.answer()


@router.callback_query(F.data == "menu:bosses")
async def open_bosses(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    text = (
        "👹 <b>Боссы</b>\n\n"
        f"Уровень игрока: <b>{user['level']}</b>\n\n"
        "Выбери цель — каждый босс открывается на определённом уровне."
    )
    await safe_edit(call.message, text, reply_markup=bosses_kb(user["level"]))
    await call.answer()


@router.callback_query(F.data == "menu:market")
async def open_market(call: CallbackQuery) -> None:
    text = (
        "🛒 <b>Рынок питомцев</b>\n\n"
        "Покупай и продавай питомцев. Деньги от продажи поступают на твой баланс.\n\n"
        "Выбери фильтр по редкости:"
    )
    await safe_edit(call.message, text, reply_markup=market_filters_kb())
    await call.answer()


@router.callback_query(F.data == "menu:rewards")
async def open_rewards(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    today = date.today().isoformat()
    can_claim = user["last_daily"] != today

    text = (
        "🎁 <b>Ежедневные награды</b>\n\n"
        f"🔥 Текущий streak: <b>{user['streak_days']}</b> дн.\n"
        f"📅 Последняя награда: <b>{user['last_daily'] or '—'}</b>\n\n"
        "За каждый день подряд награды растут.\n"
        "🎯 Бонусные питомцы: 7-й, 14-й, 21-й и 30-й день."
    )
    await safe_edit(call.message, text, reply_markup=rewards_kb(can_claim))
    await call.answer()


@router.callback_query(F.data == "menu:cases")
async def open_cases(call: CallbackQuery) -> None:
    text = (
        "🎲 <b>Кейсы</b>\n\n"
        "Каждый кейс содержит питомца, золото и шанс бустера.\n"
        "Чем выше редкость кейса — тем лучше шансы.\n\n"
        "Выбери кейс:"
    )
    await safe_edit(call.message, text, reply_markup=cases_kb())
    await call.answer()


@router.callback_query(F.data == "menu:deck")
async def open_deck(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    from database.queries import list_deck
    deck = await list_deck(user["user_id"])
    pets = await list_pets(user["user_id"], only_hatched=True)
    from keyboards.inline import deck_kb
    from models.constants import DECK_SIZE

    text = (
        "📦 <b>Колода</b>\n\n"
        f"Сейчас в колоде: <b>{len(deck)}</b> / {DECK_SIZE}\n\n"
        "Колода участвует в PvP и битвах с боссами.\n"
        "Жми на питомца, чтобы добавить или убрать."
    )
    await safe_edit(call.message, text, reply_markup=deck_kb(deck, pets))
    await call.answer()


@router.callback_query(F.data == "menu:profile")
async def open_profile(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    pets = await list_pets(user["user_id"], only_hatched=True, limit=200)
    deck = await count_in_deck(user["user_id"])
    await safe_edit(call.message, 
        fmt_user_profile(user, len(pets), deck),
        reply_markup=profile_kb(),
    )
    await call.answer()


@router.callback_query(F.data == "menu:upgrade")
async def open_upgrade(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    from models.constants import PLAYER_UPGRADE_COST, PLAYER_UPGRADE_GAIN, PLAYER_UPGRADE_EXP
    text = (
        "⬆ <b>Прокачка персонажа</b>\n\n"
        f"💰 Gold: <b>{user['gold']:,}</b> · ✨ Опыт: <b>{user['exp']}</b>\n\n"
        "Каждое улучшение тратит Gold и опыт:\n"
        f"• ❤️ HP: +{PLAYER_UPGRADE_GAIN['hp']} за <b>{PLAYER_UPGRADE_COST['hp']}</b>g + {PLAYER_UPGRADE_EXP} опыта\n"
        f"• ⚔ Сила: +{PLAYER_UPGRADE_GAIN['strength']} за <b>{PLAYER_UPGRADE_COST['strength']}</b>g + {PLAYER_UPGRADE_EXP} опыта\n"
        f"• 🎯 Крит: +{PLAYER_UPGRADE_GAIN['crit']}% за <b>{PLAYER_UPGRADE_COST['crit']}</b>g + {PLAYER_UPGRADE_EXP} опыта\n"
        f"• 💨 Уклонение: +{PLAYER_UPGRADE_GAIN['evasion']}% за <b>{PLAYER_UPGRADE_COST['evasion']}</b>g + {PLAYER_UPGRADE_EXP} опыта"
    )
    await safe_edit(call.message, text, reply_markup=upgrade_kb())
    await call.answer()


@router.callback_query(F.data == "menu:donate")
async def open_donate(call: CallbackQuery) -> None:
    user = await ensure_user(call.from_user.id, call.from_user.username)
    from models.constants import DONATE_STATUSES, STARS_PRICES
    cur = DONATE_STATUSES.get(user["donate_status"], DONATE_STATUSES["none"])
    text = (
        "💎 <b>Донат-привилегии</b>\n\n"
        f"Текущий статус: <b>{cur['icon']} {cur['name']}</b>\n\n"
        f"<b>✨ VIP</b> — ⭐ {STARS_PRICES['vip']} Stars\n"
        "  • +10% ко всем наградам\n\n"
        f"<b>💎 PREMIUM</b> — ⭐ {STARS_PRICES['premium']} Stars\n"
        "  • +20% к наградам\n"
        "  • Скорость вылупления x2\n\n"
        f"<b>👑 MYTHIC</b> — ⭐ {STARS_PRICES['mythic']} Stars\n"
        "  • +35% к наградам\n"
        "  • Скорость вылупления x2\n"
        "  • Эксклюзивный мифический кейс\n\n"
        "<i>Оплата через Telegram Stars. Статус выдаётся НАВСЕГДА сразу после оплаты.</i>"
    )
    await safe_edit(call.message, text, reply_markup=donate_kb())
    await call.answer()


@router.callback_query(F.data == "menu:rating")
async def open_rating(call: CallbackQuery) -> None:
    from database.queries import top_by_mmr
    rows = await top_by_mmr(10)
    text_lines = ["🏆 <b>Топ-10 по MMR</b>\n"]
    for i, r in enumerate(rows, 1):
        name = r["username"] or f"id{r['user_id']}"
        text_lines.append(f"{i}. {name} — 🏅 <b>{r['mmr']}</b> · ур.{r['level']}")
    if not rows:
        text_lines.append("Пока никого нет — будь первым!")
    await safe_edit(call.message, "\n".join(text_lines), reply_markup=rating_kb("mmr"))
    await call.answer()


@router.callback_query(F.data == "menu:settings")
async def open_settings(call: CallbackQuery) -> None:
    text = (
        "⚙ <b>Настройки</b>\n\n"
        "Управление ботом и информация.\n"
        "Используй /start чтобы открыть главное меню в любой момент."
    )
    await safe_edit(call.message, text, reply_markup=settings_kb())
    await call.answer()


@router.callback_query(F.data == "settings:about")
async def about(call: CallbackQuery) -> None:
    text = (
        "ℹ <b>Pet Hatch Arena</b>\n\n"
        "Экономическая RPG про питомцев.\n"
        "Создано на aiogram 3 + SQLite.\n"
        "Версия: 1.0.0"
    )
    await safe_edit(call.message, text, reply_markup=settings_kb())
    await call.answer()
