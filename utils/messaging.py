"""Безопасное обновление сообщений для callback-кнопок.

Когда мы ранее отправили сообщение с фото (например, после вылупления),
у него нет редактируемого текста — только caption. `edit_text` упадёт.
Хелпер `safe_edit` универсально решает это:
- если у сообщения есть медиа — удаляем его и шлём новое текстовое;
- иначе — пробуем `edit_text`, и если Telegram всё равно отказал
  (например, контент не изменился) — fallback на delete + answer.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from aiogram.types import FSInputFile, Message

# Фоновое изображение для главного меню. Один и тот же файл,
# Telegram сам кеширует его как file_id после первой отправки.
MAIN_MENU_PHOTO_PATH = Path("assets/menu/main.jpg")
TELEGRAM_CAPTION_LIMIT = 1024


def _has_media(message: Message) -> bool:
    return bool(
        message.photo or message.video or message.animation
        or message.document or message.sticker
    )


async def safe_edit(
    message: Message,
    text: str,
    reply_markup: Optional[Any] = None,
    **kwargs: Any,
) -> Message:
    """Меняет содержимое сообщения корректно при любом типе исходного."""
    if _has_media(message):
        try:
            await message.delete()
        except Exception:
            pass
        return await message.answer(text, reply_markup=reply_markup, **kwargs)

    try:
        return await message.edit_text(text, reply_markup=reply_markup, **kwargs)
    except Exception:
        try:
            await message.delete()
        except Exception:
            pass
        return await message.answer(text, reply_markup=reply_markup, **kwargs)


async def send_main_menu(
    message: Message,
    text: str,
    reply_markup: Optional[Any] = None,
) -> Message:
    """Отправляет главное меню новым сообщением с фоновым фото.

    Если caption не помещается в лимит Telegram — фото уходит без
    подписи, а текст идёт следующим сообщением (с клавиатурой).
    Если файла нет на диске — fallback на обычный текст.
    """
    if not MAIN_MENU_PHOTO_PATH.exists():
        return await message.answer(text, reply_markup=reply_markup)

    photo = FSInputFile(str(MAIN_MENU_PHOTO_PATH))
    if len(text) <= TELEGRAM_CAPTION_LIMIT:
        return await message.answer_photo(photo, caption=text, reply_markup=reply_markup)

    await message.answer_photo(photo)
    return await message.answer(text, reply_markup=reply_markup)


async def replace_with_main_menu(
    message: Message,
    text: str,
    reply_markup: Optional[Any] = None,
) -> Message:
    """Удаляет старое сообщение и отправляет главное меню с фото.

    Используется в callback-обработчике «« Меню», чтобы вернуть игрока
    в красивое главное меню вне зависимости от того, что было раньше.
    """
    try:
        await message.delete()
    except Exception:
        pass
    return await send_main_menu(message, text, reply_markup=reply_markup)
