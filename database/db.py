"""Инициализация SQLite базы данных и общие helper-методы."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable, Optional

import aiosqlite

from config import settings


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY,
    username       TEXT,
    level          INTEGER NOT NULL DEFAULT 1,
    exp            INTEGER NOT NULL DEFAULT 0,
    strength       INTEGER NOT NULL DEFAULT 10,
    hp             INTEGER NOT NULL DEFAULT 100,
    crit           INTEGER NOT NULL DEFAULT 5,
    evasion        INTEGER NOT NULL DEFAULT 5,
    gold           INTEGER NOT NULL DEFAULT 0,
    donate_status  TEXT    NOT NULL DEFAULT 'none',
    mmr            INTEGER NOT NULL DEFAULT 1000,
    wins           INTEGER NOT NULL DEFAULT 0,
    losses         INTEGER NOT NULL DEFAULT 0,
    boss_kills     INTEGER NOT NULL DEFAULT 0,
    streak_days    INTEGER NOT NULL DEFAULT 0,
    last_daily     TEXT,           -- ISO дата последнего дейли
    daily_pvp      INTEGER NOT NULL DEFAULT 0,
    daily_boss     INTEGER NOT NULL DEFAULT 0,
    daily_hatch    INTEGER NOT NULL DEFAULT 0,
    daily_reset_at TEXT,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id        INTEGER NOT NULL,
    name            TEXT NOT NULL,
    rarity          TEXT NOT NULL,
    level           INTEGER NOT NULL DEFAULT 1,
    strength        INTEGER NOT NULL,
    crit            INTEGER NOT NULL,
    evasion         INTEGER NOT NULL,
    sell_price      INTEGER NOT NULL,
    in_deck         INTEGER NOT NULL DEFAULT 0,
    hatched         INTEGER NOT NULL DEFAULT 1,        -- 1 = вылупился
    hatch_finish_at TEXT,                              -- ISO время окончания вылупления
    on_market       INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(user_id)
);
CREATE INDEX IF NOT EXISTS idx_pets_owner   ON pets(owner_id);
CREATE INDEX IF NOT EXISTS idx_pets_market  ON pets(on_market);

CREATE TABLE IF NOT EXISTS market (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id      INTEGER NOT NULL UNIQUE,
    seller_id   INTEGER NOT NULL,
    price       INTEGER NOT NULL,
    listed_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (pet_id)    REFERENCES pets(id)    ON DELETE CASCADE,
    FOREIGN KEY (seller_id) REFERENCES users(user_id)
);
CREATE INDEX IF NOT EXISTS idx_market_seller ON market(seller_id);

CREATE TABLE IF NOT EXISTS pvp_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    attacker_id  INTEGER NOT NULL,
    defender_id  INTEGER NOT NULL,
    winner_id    INTEGER NOT NULL,
    gold         INTEGER NOT NULL,
    mmr_change   INTEGER NOT NULL,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS boss_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    boss_id     INTEGER NOT NULL,
    win         INTEGER NOT NULL,
    gold        INTEGER NOT NULL,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cooldowns (
    user_id   INTEGER NOT NULL,
    action    TEXT    NOT NULL,
    next_at   TEXT    NOT NULL,
    PRIMARY KEY (user_id, action)
);

-- Журнал покупок донат-статусов через Telegram Stars
CREATE TABLE IF NOT EXISTS donate_purchases (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL,
    status              TEXT    NOT NULL,
    stars_amount        INTEGER NOT NULL,
    telegram_charge_id  TEXT,
    provider_charge_id  TEXT,
    created_at          TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_donate_purchases_user ON donate_purchases(user_id);

-- Активации промокодов: каждый игрок может активировать каждый код только 1 раз
CREATE TABLE IF NOT EXISTS promo_redemptions (
    user_id      INTEGER NOT NULL,
    code         TEXT    NOT NULL,
    gold_amount  INTEGER NOT NULL,
    redeemed_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, code)
);
"""


class Database:
    """Простая обёртка над aiosqlite с методами-помощниками."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        Path(os.path.dirname(self.path) or ".").mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA foreign_keys = ON;")
        await self._conn.executescript(SCHEMA)
        await self._migrate()
        await self._conn.commit()

    async def _migrate(self) -> None:
        """Безопасные миграции для старых БД (добавление недостающих колонок)."""
        assert self._conn is not None
        async with self._conn.execute("PRAGMA table_info(users)") as cur:
            cols = {r[1] for r in await cur.fetchall()}
        if "start_promo_claimed" not in cols:
            await self._conn.execute(
                "ALTER TABLE users ADD COLUMN start_promo_claimed INTEGER NOT NULL DEFAULT 0"
            )

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("База данных не подключена. Вызовите db.connect() в startup.")
        return self._conn

    async def execute(self, sql: str, params: Iterable[Any] | None = None) -> aiosqlite.Cursor:
        cur = await self.conn.execute(sql, tuple(params) if params else ())
        await self.conn.commit()
        return cur

    async def executemany(self, sql: str, seq_of_params: Iterable[Iterable[Any]]) -> None:
        await self.conn.executemany(sql, [tuple(p) for p in seq_of_params])
        await self.conn.commit()

    async def fetchone(self, sql: str, params: Iterable[Any] | None = None) -> aiosqlite.Row | None:
        async with self.conn.execute(sql, tuple(params) if params else ()) as cur:
            return await cur.fetchone()

    async def fetchall(self, sql: str, params: Iterable[Any] | None = None) -> list[aiosqlite.Row]:
        async with self.conn.execute(sql, tuple(params) if params else ()) as cur:
            return list(await cur.fetchall())


# Глобальный singleton
db = Database(settings.database_path)


async def init_db() -> None:
    await db.connect()
