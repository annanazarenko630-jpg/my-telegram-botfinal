"""Боевая система: PvP и боссы."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Sequence

import aiosqlite


@dataclass
class Fighter:
    name: str
    hp: int
    max_hp: int
    strength: int
    crit: int       # %
    evasion: int    # %


@dataclass
class FightResult:
    winner_name: str
    rounds: int
    log: List[str]
    attacker_hp_left: int
    defender_hp_left: int


def build_player_fighter(name: str, user: aiosqlite.Row, deck: Sequence[aiosqlite.Row]) -> Fighter:
    bonus_hp = sum(p["strength"] * 4 for p in deck)
    bonus_str = sum(p["strength"] for p in deck)
    bonus_crit = sum(p["crit"] for p in deck) // max(1, len(deck) or 1)
    bonus_eva = sum(p["evasion"] for p in deck) // max(1, len(deck) or 1)

    hp = user["hp"] + bonus_hp
    return Fighter(
        name=name,
        hp=hp,
        max_hp=hp,
        strength=user["strength"] + bonus_str,
        crit=min(80, user["crit"] + bonus_crit),
        evasion=min(60, user["evasion"] + bonus_eva),
    )


def build_boss_fighter(boss: dict) -> Fighter:
    return Fighter(
        name=boss["name"],
        hp=boss["hp"],
        max_hp=boss["hp"],
        strength=boss["strength"],
        crit=boss["crit"],
        evasion=boss["evasion"],
    )


def _roll_damage(attacker: Fighter, defender: Fighter, log: List[str]) -> int:
    # Уклонение
    if random.randint(1, 100) <= defender.evasion:
        log.append(f"💨 <b>{defender.name}</b> уклонился от удара!")
        return 0
    # Базовый разброс ±15%
    base = attacker.strength * random.uniform(0.85, 1.15)
    is_crit = random.randint(1, 100) <= attacker.crit
    if is_crit:
        damage = int(base * 2)
        log.append(f"💥 <b>{attacker.name}</b> наносит критический удар! −{damage} HP")
    else:
        damage = int(base)
        log.append(f"⚔ <b>{attacker.name}</b> атакует. −{damage} HP")
    return damage


def simulate_fight(a: Fighter, b: Fighter, max_rounds: int = 30) -> FightResult:
    log: List[str] = [f"⚡ <b>{a.name}</b> ({a.hp} HP) vs <b>{b.name}</b> ({b.hp} HP)"]
    rounds = 0
    while a.hp > 0 and b.hp > 0 and rounds < max_rounds:
        rounds += 1
        # Кто бьёт первым в раунде — случайно по сумме статов
        first, second = (a, b) if random.random() < 0.5 else (b, a)
        b_dmg = _roll_damage(first, second, log)
        second.hp -= b_dmg
        if second.hp <= 0:
            break
        a_dmg = _roll_damage(second, first, log)
        first.hp -= a_dmg
    if a.hp <= 0 and b.hp <= 0:
        winner = a.name if a.max_hp >= b.max_hp else b.name
    elif a.hp <= 0:
        winner = b.name
    elif b.hp <= 0:
        winner = a.name
    else:
        winner = a.name if a.hp >= b.hp else b.name
    log.append(f"🏆 Победитель: <b>{winner}</b>")
    # Сжимаем лог если он длинный
    if len(log) > 14:
        log = log[:6] + ["…"] + log[-6:]
    return FightResult(
        winner_name=winner,
        rounds=rounds,
        log=log,
        attacker_hp_left=max(0, a.hp),
        defender_hp_left=max(0, b.hp),
    )
