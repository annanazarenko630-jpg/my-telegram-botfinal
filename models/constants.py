"""Базовые игровые константы: редкости, формулы, имена питомцев."""

from __future__ import annotations

from typing import Dict, List, Tuple, TypedDict


class RarityInfo(TypedDict):
    key: str
    name: str
    weight: int
    hatch_minutes: int
    sell_price: int
    strength: Tuple[int, int]
    crit: Tuple[int, int]
    evasion: Tuple[int, int]
    icon: str
    color: str


# Порядок редкостей от низшей к высшей
RARITY_ORDER: List[str] = ["common", "rare", "epic", "legendary", "mythic"]

RARITIES: Dict[str, RarityInfo] = {
    "common": {
        "key": "common",
        "name": "Обычный",
        "weight": 70,
        "hatch_minutes": 5,
        "sell_price": 50,
        "strength": (5, 10),
        "crit": (1, 5),
        "evasion": (1, 5),
        "icon": "⚪",
        "color": "Common",
    },
    "rare": {
        "key": "rare",
        "name": "Редкий",
        "weight": 18,
        "hatch_minutes": 20,
        "sell_price": 200,
        "strength": (10, 20),
        "crit": (3, 8),
        "evasion": (3, 8),
        "icon": "🔵",
        "color": "Rare",
    },
    "epic": {
        "key": "epic",
        "name": "Эпический",
        "weight": 7,
        "hatch_minutes": 60,
        "sell_price": 700,
        "strength": (20, 40),
        "crit": (5, 12),
        "evasion": (5, 12),
        "icon": "🟣",
        "color": "Epic",
    },
    "legendary": {
        "key": "legendary",
        "name": "Легендарный",
        "weight": 4,
        "hatch_minutes": 240,
        "sell_price": 2500,
        "strength": (40, 70),
        "crit": (8, 18),
        "evasion": (8, 18),
        "icon": "🟡",
        "color": "Legendary",
    },
    "mythic": {
        "key": "mythic",
        "name": "Мифический",
        "weight": 1,
        "hatch_minutes": 720,
        "sell_price": 10000,
        "strength": (70, 120),
        "crit": (12, 25),
        "evasion": (12, 25),
        "icon": "🔴",
        "color": "Mythic",
    },
}


# Имена питомцев по редкости
PET_NAMES: Dict[str, List[str]] = {
    "common": [
        "Слаймик", "Хрумка", "Пушистик", "Шипучка", "Жабчик",
        "Кротик", "Капля", "Мшистик", "Песик", "Жучок",
    ],
    "rare": [
        "Бронетух", "Лисёнок", "Грифончик", "Снежинка", "Искрик",
        "Ручеёк", "Колючка", "Лунатик", "Песчанник", "Грозовик",
    ],
    "epic": [
        "Фениксёнок", "Ледоклык", "Бурелом", "Тенепрыг", "Молниелап",
        "Каменеклык", "Светолап", "Туманник", "Кристалл", "Шторм",
    ],
    "legendary": [
        "Тенедракон", "Огнерог", "Звездоглаз", "Громоклык", "Ледяной Лорд",
        "Лунный Страж", "Алмазный Зверь", "Бездоклык", "Пламерог", "Морозвей",
    ],
    "mythic": [
        "Архидракон", "Праотец Бури", "Сердце Вселенной", "Хаосворот", "Эон",
        "Праведник Звёзд", "Ткач Реальности", "Пожиратель Времени", "Бесконечный", "Вечность",
    ],
}


# Сколько игрового опыта дают за разные действия
EXP_REWARDS = {
    "hatch_common": 5,
    "hatch_rare": 15,
    "hatch_epic": 40,
    "hatch_legendary": 100,
    "hatch_mythic": 300,
    "pvp_win": 25,
    "pvp_loss": 5,
    "boss_win": 80,
    "boss_loss": 10,
    "daily": 10,
}


# Формула опыта: сколько нужно для уровня n+1
def exp_to_next(level: int) -> int:
    return int(50 * (level**1.6) + 50)


# Уровень открывает новых боссов
BOSS_UNLOCK_LEVELS = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50]


# Прирост статов за уровень
HP_PER_LEVEL = 10
STR_PER_LEVEL = 2
BASE_HP = 100
BASE_STR = 10
BASE_CRIT = 5
BASE_EVASION = 5


# Игрок до 5 уровня — мгновенное вылупление
INSTANT_HATCH_LEVEL = 5


# Цены на ручную прокачку питомца
PET_UPGRADE_COST = {
    "strength": 100,
    "crit": 150,
    "evasion": 150,
}
PET_UPGRADE_GAIN = {
    "strength": 2,
    "crit": 1,
    "evasion": 1,
}
PET_LEVEL_UP_FACTOR = 1.25  # цена растёт с уровнем питомца


# Прокачка персонажа
PLAYER_UPGRADE_COST = {
    "strength": 200,
    "hp": 200,
    "crit": 250,
    "evasion": 250,
}
PLAYER_UPGRADE_GAIN = {
    "strength": 3,
    "hp": 15,
    "crit": 1,
    "evasion": 1,
}
PLAYER_UPGRADE_EXP = 20  # опыта тратится за одно улучшение


# Ограничение колоды
DECK_SIZE = 5


# Cooldown'ы (в секундах)
COOLDOWNS = {
    "pvp": 60,
    "boss": 180,
    "daily": 86_400,  # 24 часа
}


# Донат-статусы и бонусы
DONATE_STATUSES = {
    "none": {"name": "Нет", "reward_bonus": 0.0, "hatch_speed": 1.0, "exclusive_cases": False, "icon": "—"},
    "vip": {"name": "VIP", "reward_bonus": 0.10, "hatch_speed": 1.0, "exclusive_cases": False, "icon": "✨"},
    "premium": {"name": "PREMIUM", "reward_bonus": 0.20, "hatch_speed": 0.5, "exclusive_cases": False, "icon": "💎"},
    "mythic": {"name": "MYTHIC", "reward_bonus": 0.35, "hatch_speed": 0.5, "exclusive_cases": True, "icon": "👑"},
}


# Стартовый баланс / первое яйцо для новичка
STARTING_GOLD = 300
STARTING_MMR = 1000


# Лимиты против абуза
MAX_DAILY_PVP = 30  # боёв в сутки
MAX_DAILY_BOSS = 20  # боёв в сутки
MAX_DAILY_HATCH = 50  # вылуплений в сутки


# PvP — изменение MMR
MMR_WIN = 25
MMR_LOSS = 20
PVP_GOLD_BASE = 80  # масштабируется по уровню


# ---------- ПРОМО ДЛЯ НОВИЧКА ----------
# Выдаётся ровно один раз при первом /start. Защита — флаг
# users.start_promo_claimed (см. миграцию в database/db.py).
STARTING_PROMO_GOLD = 500           # +500 к базовым STARTING_GOLD
STARTING_PROMO_RARITY = "rare"      # бесплатный редкий питомец сверх обычного


# ---------- ПРОМОКОДЫ ----------
# Команда /promo <код> в боте. Каждый код можно активировать
# только один раз на одного игрока (проверка в promo_redemptions).
# Коды нечувствительны к регистру.
PROMO_CODES: Dict[str, int] = {
    "HATCH2026":  5500,
    "STITCHGANG": 5500,
}


# ---------- ПЛАТНОЕ ВЫЛУПЛЕНИЕ ЯИЦ ----------
# Цена в Gold за вылупление яйца определённой редкости.
EGG_HATCH_COST: Dict[str, int] = {
    "common":    100,
    "rare":      300,
    "epic":      800,
    "legendary": 2000,
    "mythic":    5000,
}


# ---------- ДОНАТ ЧЕРЕЗ TELEGRAM STARS ----------
# Цены статусов в Telegram Stars (валюта XTR).
# Статус выдаётся НАВСЕГДА и сохраняется в таблице donate_purchases.
STARS_PRICES: Dict[str, int] = {
    "vip":     100,
    "premium": 250,
    "mythic":  500,
}

# Иерархия статусов (для защиты от двойной оплаты / даунгрейда)
DONATE_RANK = {"none": 0, "vip": 1, "premium": 2, "mythic": 3}
