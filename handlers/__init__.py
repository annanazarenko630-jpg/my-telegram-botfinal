"""Регистрация всех роутеров обработчиков."""

from aiogram import Router

from handlers import (
    arena, bosses, cases, deck, donate, eggs, market, menu, pets,
    profile, promo, rating, rewards, settings, start, upgrade,
)


def setup_routers() -> Router:
    """Объединяет все роутеры в один корневой."""
    root = Router(name="root")
    root.include_router(start.router)
    root.include_router(menu.router)
    root.include_router(eggs.router)
    root.include_router(pets.router)
    root.include_router(arena.router)
    root.include_router(bosses.router)
    root.include_router(market.router)
    root.include_router(rewards.router)
    root.include_router(cases.router)
    root.include_router(deck.router)
    root.include_router(profile.router)
    root.include_router(upgrade.router)
    root.include_router(donate.router)
    root.include_router(promo.router)
    root.include_router(rating.router)
    root.include_router(settings.router)
    return root
