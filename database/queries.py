"""CRUD-функции для работы с пользователями, питомцами, рынком и т.д."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

import aiosqlite

from database.db import db
from models.constants import (
    BASE_CRIT, BASE_EVASION, BASE_HP, BASE_STR,
    STARTING_GOLD, STARTING_MMR,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------- USERS ----------

async def ensure_user(user_id: int, username: Optional[str]) -> aiosqlite.Row:
    """Возвращает запись пользователя, создавая её при первом обращении."""
    row = await db.fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if row is None:
        await db.execute(
            """INSERT INTO users
               (user_id, username, strength, hp, crit, evasion, gold, mmr)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, username or "", BASE_STR, BASE_HP, BASE_CRIT, BASE_EVASION,
             STARTING_GOLD, STARTING_MMR),
        )
        row = await db.fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))
        assert row is not None
    elif username and row["username"] != username:
        await db.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
        row = await db.fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))
        assert row is not None
    return row


async def get_user(user_id: int) -> aiosqlite.Row | None:
    return await db.fetchone("SELECT * FROM users WHERE user_id = ?", (user_id,))


async def update_user(user_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [user_id]
    await db.execute(f"UPDATE users SET {cols} WHERE user_id = ?", values)


async def add_gold(user_id: int, amount: int) -> None:
    await db.execute("UPDATE users SET gold = gold + ? WHERE user_id = ?", (amount, user_id))


async def add_exp(user_id: int, amount: int) -> None:
    await db.execute("UPDATE users SET exp = exp + ? WHERE user_id = ?", (amount, user_id))


async def add_mmr(user_id: int, delta: int) -> None:
    await db.execute(
        "UPDATE users SET mmr = MAX(0, mmr + ?) WHERE user_id = ?",
        (delta, user_id),
    )


async def increment_counter(user_id: int, column: str, by: int = 1) -> None:
    # column валидируется белым списком в местах вызова
    await db.execute(f"UPDATE users SET {column} = {column} + ? WHERE user_id = ?", (by, user_id))


# ---------- PETS ----------

async def create_pet(
    owner_id: int,
    name: str,
    rarity: str,
    strength: int,
    crit: int,
    evasion: int,
    sell_price: int,
    hatched: bool,
    hatch_finish_at: Optional[str],
) -> int:
    cur = await db.execute(
        """INSERT INTO pets
           (owner_id, name, rarity, strength, crit, evasion, sell_price, hatched, hatch_finish_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (owner_id, name, rarity, strength, crit, evasion, sell_price,
         1 if hatched else 0, hatch_finish_at),
    )
    return cur.lastrowid or 0


async def get_pet(pet_id: int) -> aiosqlite.Row | None:
    return await db.fetchone("SELECT * FROM pets WHERE id = ?", (pet_id,))


async def list_pets(owner_id: int, only_hatched: bool = False, limit: int = 50) -> list[aiosqlite.Row]:
    sql = "SELECT * FROM pets WHERE owner_id = ?"
    params: list[Any] = [owner_id]
    if only_hatched:
        sql += " AND hatched = 1 AND on_market = 0"
    sql += " ORDER BY rarity DESC, level DESC, id DESC LIMIT ?"
    params.append(limit)
    return await db.fetchall(sql, params)


async def list_eggs(owner_id: int) -> list[aiosqlite.Row]:
    """Невылупившиеся яйца (с таймером)."""
    return await db.fetchall(
        "SELECT * FROM pets WHERE owner_id = ? AND hatched = 0 ORDER BY hatch_finish_at",
        (owner_id,),
    )


async def list_deck(owner_id: int) -> list[aiosqlite.Row]:
    return await db.fetchall(
        "SELECT * FROM pets WHERE owner_id = ? AND in_deck = 1 AND hatched = 1 AND on_market = 0",
        (owner_id,),
    )


async def update_pet(pet_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [pet_id]
    await db.execute(f"UPDATE pets SET {cols} WHERE id = ?", values)


async def delete_pet(pet_id: int) -> None:
    await db.execute("DELETE FROM pets WHERE id = ?", (pet_id,))


async def count_in_deck(owner_id: int) -> int:
    row = await db.fetchone(
        "SELECT COUNT(*) AS c FROM pets WHERE owner_id = ? AND in_deck = 1",
        (owner_id,),
    )
    return int(row["c"]) if row else 0


async def hatch_finished_pets(owner_id: int) -> int:
    """Помечает все яйца, у которых истёк таймер, как вылупившиеся. Возвращает кол-во."""
    now = _now_iso()
    cur = await db.execute(
        """UPDATE pets SET hatched = 1, hatch_finish_at = NULL
           WHERE owner_id = ? AND hatched = 0 AND hatch_finish_at IS NOT NULL
                 AND hatch_finish_at <= ?""",
        (owner_id, now),
    )
    return cur.rowcount or 0


# ---------- MARKET ----------

async def list_market(rarity: Optional[str] = None, limit: int = 30) -> list[aiosqlite.Row]:
    sql = (
        "SELECT m.id AS market_id, m.price, m.seller_id, m.listed_at, "
        "       p.id AS pet_id, p.name, p.rarity, p.level, p.strength, p.crit, p.evasion "
        "FROM market m JOIN pets p ON p.id = m.pet_id "
    )
    params: list[Any] = []
    if rarity:
        sql += "WHERE p.rarity = ? "
        params.append(rarity)
    sql += "ORDER BY p.rarity DESC, m.listed_at DESC LIMIT ?"
    params.append(limit)
    return await db.fetchall(sql, params)


async def list_my_listings(seller_id: int) -> list[aiosqlite.Row]:
    return await db.fetchall(
        """SELECT m.id AS market_id, m.price, p.id AS pet_id, p.name, p.rarity, p.level
           FROM market m JOIN pets p ON p.id = m.pet_id
           WHERE m.seller_id = ? ORDER BY m.listed_at DESC""",
        (seller_id,),
    )


async def add_listing(pet_id: int, seller_id: int, price: int) -> None:
    await db.execute(
        "INSERT INTO market (pet_id, seller_id, price) VALUES (?, ?, ?)",
        (pet_id, seller_id, price),
    )
    await db.execute("UPDATE pets SET on_market = 1, in_deck = 0 WHERE id = ?", (pet_id,))


async def remove_listing(market_id: int) -> None:
    row = await db.fetchone("SELECT pet_id FROM market WHERE id = ?", (market_id,))
    if row:
        await db.execute("UPDATE pets SET on_market = 0 WHERE id = ?", (row["pet_id"],))
    await db.execute("DELETE FROM market WHERE id = ?", (market_id,))


async def get_listing(market_id: int) -> aiosqlite.Row | None:
    return await db.fetchone(
        """SELECT m.*, p.name, p.rarity, p.level, p.owner_id AS current_owner
           FROM market m JOIN pets p ON p.id = m.pet_id WHERE m.id = ?""",
        (market_id,),
    )


# ---------- COOLDOWNS / DAILY LIMITS ----------

async def get_cooldown(user_id: int, action: str) -> Optional[datetime]:
    row = await db.fetchone(
        "SELECT next_at FROM cooldowns WHERE user_id = ? AND action = ?",
        (user_id, action),
    )
    if not row:
        return None
    try:
        return datetime.fromisoformat(row["next_at"])
    except (TypeError, ValueError):
        return None


async def set_cooldown(user_id: int, action: str, next_at: datetime) -> None:
    await db.execute(
        """INSERT INTO cooldowns (user_id, action, next_at) VALUES (?, ?, ?)
           ON CONFLICT(user_id, action) DO UPDATE SET next_at = excluded.next_at""",
        (user_id, action, next_at.isoformat()),
    )


async def reset_daily_counters_if_needed(user_id: int) -> None:
    """Сбрасывает дневные лимиты, если прошёл день с последнего сброса."""
    row = await get_user(user_id)
    if not row:
        return
    last = row["daily_reset_at"]
    today = datetime.now(timezone.utc).date().isoformat()
    if last != today:
        await update_user(
            user_id,
            daily_pvp=0,
            daily_boss=0,
            daily_hatch=0,
            daily_reset_at=today,
        )


# ---------- LOGS ----------

async def log_pvp(attacker: int, defender: int, winner: int, gold: int, mmr_change: int) -> None:
    await db.execute(
        "INSERT INTO pvp_log (attacker_id, defender_id, winner_id, gold, mmr_change) VALUES (?, ?, ?, ?, ?)",
        (attacker, defender, winner, gold, mmr_change),
    )


async def log_boss(user_id: int, boss_id: int, win: bool, gold: int) -> None:
    await db.execute(
        "INSERT INTO boss_log (user_id, boss_id, win, gold) VALUES (?, ?, ?, ?)",
        (user_id, boss_id, 1 if win else 0, gold),
    )


# ---------- LEADERBOARD ----------

async def top_by_mmr(limit: int = 10) -> list[aiosqlite.Row]:
    return await db.fetchall(
        "SELECT user_id, username, level, mmr, wins, losses FROM users ORDER BY mmr DESC LIMIT ?",
        (limit,),
    )


async def top_by_level(limit: int = 10) -> list[aiosqlite.Row]:
    return await db.fetchall(
        "SELECT user_id, username, level, gold FROM users ORDER BY level DESC, exp DESC LIMIT ?",
        (limit,),
    )


async def top_by_gold(limit: int = 10) -> list[aiosqlite.Row]:
    return await db.fetchall(
        "SELECT user_id, username, gold, level FROM users ORDER BY gold DESC LIMIT ?",
        (limit,),
    )


# ---------- DONATE PURCHASES ----------

async def log_donate_purchase(
    user_id: int,
    status: str,
    stars_amount: int,
    telegram_charge_id: Optional[str] = None,
    provider_charge_id: Optional[str] = None,
) -> None:
    """Сохраняет запись об оплате через Telegram Stars."""
    await db.execute(
        """INSERT INTO donate_purchases
           (user_id, status, stars_amount, telegram_charge_id, provider_charge_id)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, status, stars_amount, telegram_charge_id, provider_charge_id),
    )


async def has_donate_purchase(user_id: int, status: str) -> bool:
    """Проверяет, покупал ли пользователь уже этот статус."""
    row = await db.fetchone(
        "SELECT 1 FROM donate_purchases WHERE user_id = ? AND status = ? LIMIT 1",
        (user_id, status),
    )
    return row is not None


# ---------- PROMO CODES ----------

async def has_redeemed_promo(user_id: int, code: str) -> bool:
    """Активировал ли пользователь этот промокод ранее."""
    row = await db.fetchone(
        "SELECT 1 FROM promo_redemptions WHERE user_id = ? AND code = ? LIMIT 1",
        (user_id, code),
    )
    return row is not None


async def log_promo_redemption(user_id: int, code: str, gold_amount: int) -> None:
    """Сохраняет активацию промокода."""
    await db.execute(
        """INSERT INTO promo_redemptions (user_id, code, gold_amount)
           VALUES (?, ?, ?)""",
        (user_id, code, gold_amount),
    )


# ---------- PVP MATCHMAKING ----------

async def find_pvp_opponent(user_id: int, mmr: int) -> aiosqlite.Row | None:
    """Ищет противника с MMR близким к игроку. Может вернуть None если никого нет."""
    return await db.fetchone(
        """SELECT * FROM users
           WHERE user_id != ?
           ORDER BY ABS(mmr - ?) ASC, RANDOM()
           LIMIT 1""",
        (user_id, mmr),
    )
