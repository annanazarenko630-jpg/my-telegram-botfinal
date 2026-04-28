"""Донат-статусы через Telegram Stars (валюта XTR).

Реализация:
- Кнопки в `donate_kb` отправляют инвойс на нужное количество Stars.
- Pre-checkout: подтверждаем платёж только если статус ещё не куплен
  и не уступает текущему (защита от двойной оплаты и даунгрейда).
- Successful-payment: выдаём статус НАВСЕГДА и логируем покупку.

Старые админ-команды `/grant` и `/grant_gold` сохранены — их используют
владелец бота для ручной выдачи (не ломаем существующий функционал).
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery, LabeledPrice, Message, PreCheckoutQuery,
)

from config import settings
from database.queries import (
    add_gold, ensure_user, get_user, has_donate_purchase,
    log_donate_purchase, update_user,
)
from keyboards.inline import donate_kb
from models.constants import DONATE_RANK, DONATE_STATUSES, STARS_PRICES

router = Router(name="donate")
logger = logging.getLogger("pet_hatch_arena.donate")


# ---------- ОПИСАНИЕ ЛОТОВ ----------

DONATE_PRODUCTS = {
    "vip": {
        "title": "✨ Статус VIP",
        "description": (
            "Постоянный статус VIP в Pet Hatch Arena.\n"
            "+10% ко всем наградам Gold и опыта."
        ),
    },
    "premium": {
        "title": "💎 Статус PREMIUM",
        "description": (
            "Постоянный статус PREMIUM в Pet Hatch Arena.\n"
            "+20% к наградам, скорость вылупления яиц x2."
        ),
    },
    "mythic": {
        "title": "👑 Статус MYTHIC",
        "description": (
            "Постоянный статус MYTHIC в Pet Hatch Arena.\n"
            "+35% к наградам, x2 скорость вылупления "
            "и доступ к эксклюзивному мифическому кейсу."
        ),
    },
}


# ---------- КАРТОЧКА ДОНАТА ----------

@router.callback_query(F.data.startswith("donate:buy:"))
async def donate_buy(call: CallbackQuery) -> None:
    status = call.data.split(":")[2]
    if status not in STARS_PRICES:
        await call.answer("Неизвестный статус.", show_alert=True)
        return

    user = await ensure_user(call.from_user.id, call.from_user.username)
    cur_status = user["donate_status"] or "none"

    # Защита: уже есть такой же или выше
    if DONATE_RANK.get(cur_status, 0) >= DONATE_RANK[status]:
        await call.answer(
            f"У тебя уже статус {DONATE_STATUSES[cur_status]['name']} — "
            f"покупать {DONATE_STATUSES[status]['name']} нет смысла.",
            show_alert=True,
        )
        return
    if await has_donate_purchase(user["user_id"], status):
        await call.answer("Ты уже оплачивал этот статус ранее.", show_alert=True)
        return

    product = DONATE_PRODUCTS[status]
    price = STARS_PRICES[status]

    # Сначала закроем callback — Telegram не любит, когда мы тянем
    await call.answer()

    try:
        await call.message.answer_invoice(
            title=product["title"],
            description=product["description"],
            payload=f"donate:{status}",
            currency="XTR",                      # Telegram Stars
            prices=[LabeledPrice(label=product["title"], amount=price)],
            provider_token="",                    # для Stars — пустая строка
            start_parameter=f"donate-{status}",
        )
    except Exception:
        logger.exception("Не удалось отправить invoice для статуса %s", status)
        await call.message.answer(
            "❌ Не удалось создать счёт. Попробуй ещё раз позже."
        )


# ---------- PRE-CHECKOUT ----------

@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    """Финальная проверка перед списанием Stars.

    Если что-то не так — отвечаем ok=False с понятной ошибкой,
    Telegram сам откатит платёж и покажет пользователю сообщение.
    """
    payload = query.invoice_payload or ""
    if not payload.startswith("donate:"):
        await query.answer(ok=False, error_message="Некорректный платёж.")
        return

    status = payload.split(":", 1)[1]
    if status not in STARS_PRICES:
        await query.answer(ok=False, error_message="Неизвестный статус.")
        return

    expected = STARS_PRICES[status]
    if query.total_amount != expected:
        await query.answer(
            ok=False,
            error_message=f"Сумма не совпадает (ожидалось {expected} ⭐).",
        )
        return

    user = await get_user(query.from_user.id)
    if not user:
        # Создадим, если игрок впервые жмёт оплату
        user = await ensure_user(query.from_user.id, query.from_user.username)

    cur_status = user["donate_status"] or "none"
    if DONATE_RANK.get(cur_status, 0) >= DONATE_RANK[status]:
        await query.answer(
            ok=False,
            error_message="У тебя уже есть равный или более высокий статус.",
        )
        return
    if await has_donate_purchase(query.from_user.id, status):
        await query.answer(
            ok=False,
            error_message="Этот статус уже был оплачен ранее.",
        )
        return

    await query.answer(ok=True)


# ---------- УСПЕШНАЯ ОПЛАТА ----------

@router.message(F.successful_payment)
async def on_successful_payment(message: Message) -> None:
    payment = message.successful_payment
    payload = (payment.invoice_payload or "")
    if not payload.startswith("donate:"):
        return

    status = payload.split(":", 1)[1]
    if status not in STARS_PRICES:
        return

    user_id = message.from_user.id
    user = await ensure_user(user_id, message.from_user.username)

    # Идемпотентность: если этот же платёж уже логировался — выходим.
    if await has_donate_purchase(user_id, status):
        # Возможно повторная доставка апдейта Telegram — статус уже выдан.
        await message.answer(
            f"✅ Оплата подтверждена. Статус {DONATE_STATUSES[status]['icon']} "
            f"<b>{DONATE_STATUSES[status]['name']}</b> уже активен."
        )
        return

    # Сохраняем покупку и выдаём статус навсегда
    await log_donate_purchase(
        user_id=user_id,
        status=status,
        stars_amount=payment.total_amount,
        telegram_charge_id=payment.telegram_payment_charge_id,
        provider_charge_id=payment.provider_payment_charge_id,
    )
    await update_user(user_id, donate_status=status)

    info = DONATE_STATUSES[status]
    logger.info(
        "💎 Donate purchase: user=%s status=%s stars=%s tg_charge=%s",
        user_id, status, payment.total_amount, payment.telegram_payment_charge_id,
    )

    await message.answer(
        f"🎉 <b>Спасибо за поддержку!</b>\n\n"
        f"Статус {info['icon']} <b>{info['name']}</b> выдан НАВСЕГДА.\n"
        f"⭐ Списано: {payment.total_amount} Stars\n\n"
        f"<i>Бонусы уже работают — открывай меню и пользуйся.</i>",
        reply_markup=donate_kb(),
    )


# ---------- АДМИН-КОМАНДЫ (без изменений) ----------

@router.message(Command("grant"))
async def grant_status(message: Message) -> None:
    """Админ-команда: /grant <user_id> <vip|premium|mythic|none>"""
    if settings.admin_id == 0 or message.from_user.id != settings.admin_id:
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("Использование: /grant &lt;user_id&gt; &lt;vip|premium|mythic|none&gt;")
        return
    try:
        target = int(parts[1])
    except ValueError:
        await message.answer("user_id должен быть числом.")
        return
    status = parts[2].lower()
    if status not in DONATE_STATUSES:
        await message.answer("Неизвестный статус.")
        return
    target_user = await get_user(target)
    if not target_user:
        await message.answer("Пользователь не найден (он должен сначала запустить /start).")
        return
    await update_user(target, donate_status=status)
    await message.answer(
        f"✅ Пользователю <code>{target}</code> выдан статус <b>{DONATE_STATUSES[status]['name']}</b>.",
    )


@router.message(Command("grant_gold"))
async def grant_gold(message: Message) -> None:
    """Админ-команда: /grant_gold <user_id> <amount>"""
    if settings.admin_id == 0 or message.from_user.id != settings.admin_id:
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("Использование: /grant_gold &lt;user_id&gt; &lt;amount&gt;")
        return
    try:
        target = int(parts[1])
        amount = int(parts[2])
    except ValueError:
        await message.answer("user_id и amount должны быть числами.")
        return
    if not await get_user(target):
        await message.answer("Пользователь не найден.")
        return
    await add_gold(target, amount)
    await message.answer(f"✅ Начислено {amount:,}g пользователю <code>{target}</code>.")
