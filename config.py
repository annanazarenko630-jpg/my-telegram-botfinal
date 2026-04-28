"""Загрузка конфигурации из переменных окружения."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str
    database_path: str
    admin_id: int


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Переменная окружения {name} не задана. "
            "Скопируйте .env.example в .env и заполните значения."
        )
    return value


settings = Settings(
    bot_token=_require("BOT_TOKEN"),
    database_path=os.getenv("DATABASE_PATH", "data/bot.db"),
    admin_id=int(os.getenv("ADMIN_ID", "0") or 0),
)
