"""Описание 10 боссов игры."""

from __future__ import annotations

from typing import List, TypedDict


class BossInfo(TypedDict):
    id: int
    name: str
    level_required: int
    hp: int
    strength: int
    crit: int
    evasion: int
    gold: int
    exp: int
    rare_drop_chance: float  # шанс выпадения редкого питомца
    drop_rarity: str  # минимальная редкость дропа


BOSSES: List[BossInfo] = [
    {"id": 1, "name": "Лесной Тролль", "level_required": 5, "hp": 200, "strength": 18,
     "crit": 5, "evasion": 5, "gold": 250, "exp": 50, "rare_drop_chance": 0.10, "drop_rarity": "rare"},
    {"id": 2, "name": "Огненный Голем", "level_required": 10, "hp": 450, "strength": 35,
     "crit": 8, "evasion": 6, "gold": 600, "exp": 90, "rare_drop_chance": 0.12, "drop_rarity": "rare"},
    {"id": 3, "name": "Ледяной Дракон", "level_required": 15, "hp": 800, "strength": 55,
     "crit": 10, "evasion": 8, "gold": 1200, "exp": 150, "rare_drop_chance": 0.15, "drop_rarity": "epic"},
    {"id": 4, "name": "Морской Кракен", "level_required": 20, "hp": 1300, "strength": 80,
     "crit": 12, "evasion": 10, "gold": 2200, "exp": 220, "rare_drop_chance": 0.17, "drop_rarity": "epic"},
    {"id": 5, "name": "Тёмный Маг Аркхейм", "level_required": 25, "hp": 2000, "strength": 110,
     "crit": 15, "evasion": 12, "gold": 3800, "exp": 320, "rare_drop_chance": 0.20, "drop_rarity": "epic"},
    {"id": 6, "name": "Демон Бездны", "level_required": 30, "hp": 3000, "strength": 150,
     "crit": 18, "evasion": 14, "gold": 6000, "exp": 450, "rare_drop_chance": 0.22, "drop_rarity": "legendary"},
    {"id": 7, "name": "Падший Ангел", "level_required": 35, "hp": 4500, "strength": 200,
     "crit": 20, "evasion": 16, "gold": 9000, "exp": 600, "rare_drop_chance": 0.25, "drop_rarity": "legendary"},
    {"id": 8, "name": "Древний Лич", "level_required": 40, "hp": 6500, "strength": 260,
     "crit": 22, "evasion": 18, "gold": 13500, "exp": 800, "rare_drop_chance": 0.28, "drop_rarity": "legendary"},
    {"id": 9, "name": "Хранитель Времени", "level_required": 45, "hp": 9500, "strength": 340,
     "crit": 25, "evasion": 20, "gold": 20000, "exp": 1100, "rare_drop_chance": 0.32, "drop_rarity": "legendary"},
    {"id": 10, "name": "Великий Дракон Архазот", "level_required": 50, "hp": 14000, "strength": 450,
     "crit": 28, "evasion": 22, "gold": 35000, "exp": 1600, "rare_drop_chance": 0.40, "drop_rarity": "mythic"},
]


def boss_by_id(boss_id: int) -> BossInfo | None:
    for b in BOSSES:
        if b["id"] == boss_id:
            return b
    return None


def available_bosses(player_level: int) -> List[BossInfo]:
    return [b for b in BOSSES if b["level_required"] <= player_level]
