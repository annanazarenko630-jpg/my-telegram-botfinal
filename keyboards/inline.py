"""Все inline-клавиатуры бота."""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence

import aiosqlite
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from models.bosses import BOSSES, BossInfo
from models.cases import CASE_ORDER, CASES
from models.constants import RARITIES, RARITY_ORDER


# ---------- ГЛАВНОЕ МЕНЮ ----------

def main_menu_kb() -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(text="🥚 Яйца",     callback_data="menu:eggs"),
            InlineKeyboardButton(text="🐾 Питомцы",  callback_data="menu:pets"),
        ],
        [
            InlineKeyboardButton(text="⚔ Арена",    callback_data="menu:arena"),
            InlineKeyboardButton(text="👹 Боссы",    callback_data="menu:bosses"),
        ],
        [
            InlineKeyboardButton(text="🛒 Рынок",    callback_data="menu:market"),
            InlineKeyboardButton(text="🎁 Награды",  callback_data="menu:rewards"),
        ],
        [
            InlineKeyboardButton(text="🎲 Кейсы",    callback_data="menu:cases"),
            InlineKeyboardButton(text="📦 Колода",   callback_data="menu:deck"),
        ],
        [
            InlineKeyboardButton(text="👤 Профиль",  callback_data="menu:profile"),
            InlineKeyboardButton(text="⬆ Прокачка", callback_data="menu:upgrade"),
        ],
        [
            InlineKeyboardButton(text="💎 Донат",    callback_data="menu:donate"),
            InlineKeyboardButton(text="🏆 Рейтинг",  callback_data="menu:rating"),
        ],
        [
            InlineKeyboardButton(text="⚙ Настройки", callback_data="menu:settings"),
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_to_menu_kb(extra: Optional[Sequence[Sequence[InlineKeyboardButton]]] = None) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    if extra:
        rows.extend([list(r) for r in extra])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- ЯЙЦА ----------

def eggs_kb(can_hatch: bool, eggs_count: int) -> InlineKeyboardMarkup:
    """Меню яиц: 5 кнопок-покупок по редкостям + сервисные кнопки."""
    from models.constants import EGG_HATCH_COST  # локальный импорт против цикла
    rows: List[List[InlineKeyboardButton]] = []
    if can_hatch:
        for r in RARITY_ORDER:
            info = RARITIES[r]
            price = EGG_HATCH_COST[r]
            rows.append([InlineKeyboardButton(
                text=f"{info['icon']} {info['name']} — {price:,}g",
                callback_data=f"egg:hatch:{r}",
            )])
    if eggs_count > 0:
        rows.append([InlineKeyboardButton(text="🔄 Обновить таймеры", callback_data="egg:refresh")])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- ПИТОМЦЫ ----------

def pets_list_kb(pets: Sequence[aiosqlite.Row]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for p in pets[:30]:
        info = RARITIES[p["rarity"]]
        text = f"{info['icon']} {p['name']} · ур.{p['level']} · ⚔{p['strength']}"
        rows.append([InlineKeyboardButton(text=text, callback_data=f"pet:view:{p['id']}")])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def pet_view_kb(pet: aiosqlite.Row) -> InlineKeyboardMarkup:
    pid = pet["id"]
    in_deck = bool(pet["in_deck"])
    rows: List[List[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(text=f"⚔ Сила +", callback_data=f"pet:up:strength:{pid}"),
            InlineKeyboardButton(text=f"🎯 Крит +", callback_data=f"pet:up:crit:{pid}"),
            InlineKeyboardButton(text=f"💨 Уклон +", callback_data=f"pet:up:evasion:{pid}"),
        ],
        [
            InlineKeyboardButton(
                text=("➖ Убрать из колоды" if in_deck else "➕ В колоду"),
                callback_data=f"pet:deck:{pid}",
            ),
        ],
        [
            InlineKeyboardButton(text="💰 Продать", callback_data=f"pet:sell:{pid}"),
            InlineKeyboardButton(text="🛒 На рынок", callback_data=f"pet:market:{pid}"),
        ],
        [InlineKeyboardButton(text="« К питомцам", callback_data="menu:pets")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def pet_market_price_kb(pet_id: int) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="500",     callback_data=f"market:list:{pet_id}:500"),
            InlineKeyboardButton(text="1 500",   callback_data=f"market:list:{pet_id}:1500"),
            InlineKeyboardButton(text="5 000",   callback_data=f"market:list:{pet_id}:5000"),
        ],
        [
            InlineKeyboardButton(text="15 000",  callback_data=f"market:list:{pet_id}:15000"),
            InlineKeyboardButton(text="50 000",  callback_data=f"market:list:{pet_id}:50000"),
            InlineKeyboardButton(text="200 000", callback_data=f"market:list:{pet_id}:200000"),
        ],
        [InlineKeyboardButton(text="✏ Своя цена", callback_data=f"market:custom:{pet_id}")],
        [InlineKeyboardButton(text="« Назад", callback_data=f"pet:view:{pet_id}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- РЫНОК ----------

def market_filters_kb(active: Optional[str] = None) -> InlineKeyboardMarkup:
    row1: List[InlineKeyboardButton] = [
        InlineKeyboardButton(
            text=("• Все •" if active is None else "Все"),
            callback_data="market:filter:all",
        ),
    ]
    row2: List[InlineKeyboardButton] = []
    for r in RARITY_ORDER:
        info = RARITIES[r]
        label = f"{info['icon']} {info['name']}"
        if active == r:
            label = f"• {label} •"
        row2.append(InlineKeyboardButton(text=label, callback_data=f"market:filter:{r}"))
    rows: List[List[InlineKeyboardButton]] = [
        row1,
        row2[:3],
        row2[3:],
        [InlineKeyboardButton(text="📋 Мои объявления", callback_data="market:mine")],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def market_listings_kb(rows: Sequence[aiosqlite.Row], active_filter: Optional[str]) -> InlineKeyboardMarkup:
    kb: List[List[InlineKeyboardButton]] = []
    for r in rows[:20]:
        info = RARITIES[r["rarity"]]
        text = f"{info['icon']} {r['name']} ур.{r['level']} ⚔{r['strength']} — {r['price']:,}g"
        kb.append([InlineKeyboardButton(text=text, callback_data=f"market:view:{r['market_id']}")])
    suffix = f":{active_filter}" if active_filter else ""
    kb.append([InlineKeyboardButton(text="🔁 Обновить", callback_data=f"market:filter:{active_filter or 'all'}")])
    kb.append([InlineKeyboardButton(text="« К фильтрам", callback_data="menu:market")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def market_view_kb(market_id: int, is_mine: bool) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    if is_mine:
        rows.append([InlineKeyboardButton(text="❌ Снять с продажи", callback_data=f"market:cancel:{market_id}")])
    else:
        rows.append([InlineKeyboardButton(text="💰 Купить", callback_data=f"market:buy:{market_id}")])
    rows.append([InlineKeyboardButton(text="« К рынку", callback_data="menu:market")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def my_listings_kb(rows: Sequence[aiosqlite.Row]) -> InlineKeyboardMarkup:
    kb: List[List[InlineKeyboardButton]] = []
    for r in rows[:20]:
        info = RARITIES[r["rarity"]]
        kb.append([InlineKeyboardButton(
            text=f"{info['icon']} {r['name']} — {r['price']:,}g (снять)",
            callback_data=f"market:cancel:{r['market_id']}",
        )])
    kb.append([InlineKeyboardButton(text="« К рынку", callback_data="menu:market")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


# ---------- АРЕНА ----------

def arena_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="⚔ Найти бой", callback_data="arena:fight")],
        [InlineKeyboardButton(text="🏆 Топ MMR",   callback_data="rating:mmr")],
        [InlineKeyboardButton(text="« Меню",      callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def after_fight_kb(section: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="🔁 Ещё бой", callback_data=f"{section}:fight")],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- БОССЫ ----------

def bosses_kb(player_level: int) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for b in BOSSES:
        unlocked = player_level >= b["level_required"]
        prefix = "👹" if unlocked else "🔒"
        text = f"{prefix} {b['name']} (лвл {b['level_required']})"
        if unlocked:
            rows.append([InlineKeyboardButton(text=text, callback_data=f"boss:view:{b['id']}")])
        else:
            rows.append([InlineKeyboardButton(text=text, callback_data="boss:locked")])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def boss_view_kb(boss: BossInfo) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"⚔ Атаковать {boss['name']}", callback_data=f"boss:fight:{boss['id']}")],
        [InlineKeyboardButton(text="« К боссам", callback_data="menu:bosses")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- НАГРАДЫ ----------

def rewards_kb(can_claim: bool) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    if can_claim:
        rows.append([InlineKeyboardButton(text="🎁 Забрать награду", callback_data="rewards:daily")])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- КЕЙСЫ ----------

def cases_kb() -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    for k in CASE_ORDER:
        c = CASES[k]
        suffix = " 👑" if c["exclusive"] else ""
        rows.append([InlineKeyboardButton(
            text=f"{c['icon']} {c['name']} — {c['price']:,}g{suffix}",
            callback_data=f"case:view:{k}",
        )])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def case_view_kb(case_key: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="🎲 Открыть", callback_data=f"case:open:{case_key}")],
        [InlineKeyboardButton(text="« К кейсам", callback_data="menu:cases")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- КОЛОДА ----------

def deck_kb(deck: Sequence[aiosqlite.Row], all_pets: Sequence[aiosqlite.Row]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    deck_ids = {p["id"] for p in deck}
    # Сначала те, что в колоде — для удаления
    for p in deck:
        info = RARITIES[p["rarity"]]
        rows.append([InlineKeyboardButton(
            text=f"➖ {info['icon']} {p['name']} ур.{p['level']}",
            callback_data=f"deck:remove:{p['id']}",
        )])
    # Затем доступные для добавления
    for p in all_pets:
        if p["id"] in deck_ids:
            continue
        info = RARITIES[p["rarity"]]
        rows.append([InlineKeyboardButton(
            text=f"➕ {info['icon']} {p['name']} ур.{p['level']} ⚔{p['strength']}",
            callback_data=f"deck:add:{p['id']}",
        )])
    rows.append([InlineKeyboardButton(text="« Меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- ПРОКАЧКА ИГРОКА ----------

def upgrade_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="❤️ +HP",      callback_data="upgrade:hp")],
        [InlineKeyboardButton(text="⚔ +Сила",    callback_data="upgrade:strength")],
        [InlineKeyboardButton(text="🎯 +Крит",    callback_data="upgrade:crit")],
        [InlineKeyboardButton(text="💨 +Уклон",   callback_data="upgrade:evasion")],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- ДОНАТ ----------

def donate_kb() -> InlineKeyboardMarkup:
    """Кнопки покупки донат-статусов через Telegram Stars."""
    from models.constants import STARS_PRICES
    rows = [
        [InlineKeyboardButton(
            text=f"✨ Купить VIP — ⭐ {STARS_PRICES['vip']}",
            callback_data="donate:buy:vip",
        )],
        [InlineKeyboardButton(
            text=f"💎 Купить PREMIUM — ⭐ {STARS_PRICES['premium']}",
            callback_data="donate:buy:premium",
        )],
        [InlineKeyboardButton(
            text=f"👑 Купить MYTHIC — ⭐ {STARS_PRICES['mythic']}",
            callback_data="donate:buy:mythic",
        )],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- РЕЙТИНГ ----------

def rating_kb(active: str = "mmr") -> InlineKeyboardMarkup:
    def lbl(t: str, key: str) -> str:
        return f"• {t} •" if active == key else t
    rows = [
        [
            InlineKeyboardButton(text=lbl("🏅 MMR", "mmr"),       callback_data="rating:mmr"),
            InlineKeyboardButton(text=lbl("📈 Уровень", "level"),  callback_data="rating:level"),
            InlineKeyboardButton(text=lbl("💰 Богатство", "gold"), callback_data="rating:gold"),
        ],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- НАСТРОЙКИ ----------

def settings_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="ℹ О боте", callback_data="settings:about")],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- ПРОФИЛЬ ----------

def profile_kb() -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text="🐾 Питомцы",  callback_data="menu:pets"),
            InlineKeyboardButton(text="📦 Колода",   callback_data="menu:deck"),
        ],
        [InlineKeyboardButton(text="⬆ Прокачка",   callback_data="menu:upgrade")],
        [InlineKeyboardButton(text="« Меню", callback_data="menu:main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)
