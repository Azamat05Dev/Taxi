"""
Admin Handlers Package
"""
from aiogram import Router

from bot.handlers.admin.dashboard import router as dashboard_router
from bot.handlers.admin.promo import router as promo_router
from bot.handlers.admin.broadcast import router as broadcast_router
from bot.handlers.admin.extra import router as extra_router


def get_admin_router() -> Router:
    """Admin uchun barcha routerlarni birlashtirish"""
    router = Router(name="admin")
    router.include_router(dashboard_router)
    router.include_router(promo_router)
    router.include_router(broadcast_router)
    router.include_router(extra_router)
    return router
