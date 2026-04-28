"""Подбор картинок к питомцам по редкости.

Файлы лежат в `assets/pets/<rarity>/*.jpg|*.png`.
Если для редкости картинок нет — функция вернёт None,
и хендлер просто отправит обычное текстовое сообщение.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Optional

from aiogram.types import FSInputFile

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "pets"
SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def get_pet_image(rarity: str) -> Optional[FSInputFile]:
    """Возвращает случайную картинку для питомца указанной редкости.

    None — если для этой редкости картинок ещё нет.
    """
    folder = ASSETS_DIR / rarity
    if not folder.is_dir():
        return None

    files = [
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXT
    ]
    if not files:
        return None

    chosen = random.choice(files)
    return FSInputFile(str(chosen))
