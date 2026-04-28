"""Форматирование текста для UI."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import aiosqlite

from models.constants import DONATE_STATUSES, RARITIES


def fmt_pet_short(pet: aiosqlite.Row) -> str:
    rar = RARITIES[pet["rarity"]]
    star = "⭐" * min(pet["level"], 5)
    return f"{rar['icon']} <b>{pet['name']}</b> · ур.{pet['level']} {star} · сила {pet['strength']}"


def fmt_pet_full(pet: aiosqlite.Row) -> str:
    rar = RARITIES[pet["rarity"]]
    return (
        f"{rar['icon']} <b>{pet['name']}</b>\n"
        f"Редкость: <b>{rar['name']}</b>\n"
        f"Уровень: <b>{pet['level']}</b>\n"
        f"⚔ Сила: <b>{pet['strength']}</b>\n"
        f"🎯 Крит: <b>{pet['crit']}%</b>\n"
        f"💨 Уклонение: <b>{pet['evasion']}%</b>\n"
        f"💰 Цена продажи: <b>{pet['sell_price']}</b> Gold"
    )


def fmt_user_profile(user: aiosqlite.Row, pets_count: int, deck_count: int) -> str:
    donate = DONATE_STATUSES.get(user["donate_status"], DONATE_STATUSES["none"])
    name = user["username"] or f"id{user['user_id']}"
    return (
        f"👤 <b>{name}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📈 Уровень: <b>{user['level']}</b>  ·  ✨ Опыт: <b>{user['exp']}</b>\n"
        f"💰 Gold: <b>{user['gold']:,}</b>\n"
        f"🏅 MMR: <b>{user['mmr']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"❤️ HP: <b>{user['hp']}</b>\n"
        f"⚔ Сила: <b>{user['strength']}</b>\n"
        f"🎯 Крит: <b>{user['crit']}%</b>\n"
        f"💨 Уклонение: <b>{user['evasion']}%</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🐾 Питомцев: <b>{pets_count}</b> · в колоде: <b>{deck_count}</b>\n"
        f"⚔ Победы: <b>{user['wins']}</b> · Поражения: <b>{user['losses']}</b>\n"
        f"👹 Боссов убито: <b>{user['boss_kills']}</b>\n"
        f"🔥 Streak дейли: <b>{user['streak_days']}</b> дн.\n"
        f"💎 Донат: <b>{donate['icon']} {donate['name']}</b>"
    )


def fmt_timedelta_short(seconds: int) -> str:
    if seconds <= 0:
        return "готово"
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}ч {m}м"
    if m > 0:
        return f"{m}м {s}с"
    return f"{s}с"


def remaining_seconds(iso_ts: Optional[str]) -> int:
    if not iso_ts:
        return 0
    try:
        target = datetime.fromisoformat(iso_ts)
    except ValueError:
        return 0
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    delta = target - datetime.now(timezone.utc)
    return max(0, int(delta.total_seconds()))


def progress_bar(current: int, total: int, width: int = 10) -> str:
    if total <= 0:
        return "▱" * width
    filled = max(0, min(width, int(width * current / total)))
    return "▰" * filled + "▱" * (width - filled)
