"""Описание кейсов: цены, награды, шансы."""

from __future__ import annotations

from typing import Dict, List, TypedDict


class CaseDrop(TypedDict):
    rarity: str
    weight: int


class CaseInfo(TypedDict):
    key: str
    name: str
    price: int
    icon: str
    gold_range: tuple
    drops: List[CaseDrop]
    booster_chance: float  # шанс выпадения бустера золота
    exclusive: bool        # доступен ли только для MYTHIC статуса


CASES: Dict[str, CaseInfo] = {
    "common": {
        "key": "common",
        "name": "Обычный кейс",
        "price": 250,
        "icon": "📦",
        "gold_range": (50, 200),
        "drops": [
            {"rarity": "common", "weight": 90},
            {"rarity": "rare", "weight": 10},
        ],
        "booster_chance": 0.05,
        "exclusive": False,
    },
    "rare": {
        "key": "rare",
        "name": "Редкий кейс",
        "price": 1000,
        "icon": "🎁",
        "gold_range": (200, 800),
        "drops": [
            {"rarity": "common", "weight": 50},
            {"rarity": "rare", "weight": 40},
            {"rarity": "epic", "weight": 10},
        ],
        "booster_chance": 0.10,
        "exclusive": False,
    },
    "epic": {
        "key": "epic",
        "name": "Эпический кейс",
        "price": 4000,
        "icon": "🎀",
        "gold_range": (1000, 3000),
        "drops": [
            {"rarity": "rare", "weight": 50},
            {"rarity": "epic", "weight": 35},
            {"rarity": "legendary", "weight": 15},
        ],
        "booster_chance": 0.15,
        "exclusive": False,
    },
    "legendary": {
        "key": "legendary",
        "name": "Легендарный кейс",
        "price": 15000,
        "icon": "💼",
        "gold_range": (4000, 12000),
        "drops": [
            {"rarity": "epic", "weight": 50},
            {"rarity": "legendary", "weight": 40},
            {"rarity": "mythic", "weight": 10},
        ],
        "booster_chance": 0.25,
        "exclusive": False,
    },
    "mythic": {
        "key": "mythic",
        "name": "Мифический кейс",
        "price": 60000,
        "icon": "👑",
        "gold_range": (15000, 45000),
        "drops": [
            {"rarity": "legendary", "weight": 60},
            {"rarity": "mythic", "weight": 40},
        ],
        "booster_chance": 0.50,
        "exclusive": True,  # только для MYTHIC донат-статуса
    },
}

CASE_ORDER: List[str] = ["common", "rare", "epic", "legendary", "mythic"]
