"""Рейтинги: топы по MMR, уровню, Gold."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from database.queries import top_by_gold, top_by_level, top_by_mmr
from keyboards.inline import rating_kb

router = Router(name="rating")


@router.callback_query(F.data == "rating:mmr")
async def rating_mmr(call: CallbackQuery) -> None:
    rows = await top_by_mmr(10)
    lines = ["🏆 <b>Топ-10 по MMR</b>\n"]
    for i, r in enumerate(rows, 1):
        name = r["username"] or f"id{r['user_id']}"
        lines.append(f"{i}. {name} — 🏅 <b>{r['mmr']}</b> · ур.{r['level']}")
    if not rows:
        lines.append("Пока никого нет.")
    await call.message.edit_text("\n".join(lines), reply_markup=rating_kb("mmr"))
    await call.answer()


@router.callback_query(F.data == "rating:level")
async def rating_level(call: CallbackQuery) -> None:
    rows = await top_by_level(10)
    lines = ["📈 <b>Топ-10 по уровню</b>\n"]
    for i, r in enumerate(rows, 1):
        name = r["username"] or f"id{r['user_id']}"
        lines.append(f"{i}. {name} — ур.<b>{r['level']}</b> · 💰 {r['gold']:,}g")
    if not rows:
        lines.append("Пока никого нет.")
    await call.message.edit_text("\n".join(lines), reply_markup=rating_kb("level"))
    await call.answer()


@router.callback_query(F.data == "rating:gold")
async def rating_gold(call: CallbackQuery) -> None:
    rows = await top_by_gold(10)
    lines = ["💰 <b>Топ-10 по богатству</b>\n"]
    for i, r in enumerate(rows, 1):
        name = r["username"] or f"id{r['user_id']}"
        lines.append(f"{i}. {name} — 💰 <b>{r['gold']:,}g</b> · ур.{r['level']}")
    if not rows:
        lines.append("Пока никого нет.")
    await call.message.edit_text("\n".join(lines), reply_markup=rating_kb("gold"))
    await call.answer()
