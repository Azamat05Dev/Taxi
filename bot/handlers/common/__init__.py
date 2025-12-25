"""
Common Handlers Package
"""
from aiogram import Router

from bot.handlers.common.cancel import router as cancel_router


def get_common_router() -> Router:
    """Umumiy routerlarni birlashtirish"""
    router = Router(name="common")
    router.include_router(cancel_router)
    return router
