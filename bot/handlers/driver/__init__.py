"""
Driver Handlers Package
"""
from aiogram import Router

from bot.handlers.driver.registration import router as registration_router
from bot.handlers.driver.orders import router as orders_router
from bot.handlers.driver.profile import router as profile_router


def get_driver_router() -> Router:
    """Haydovchi uchun barcha routerlarni birlashtirish"""
    router = Router(name="driver")
    
    router.include_router(registration_router)
    router.include_router(orders_router)
    router.include_router(profile_router)
    
    return router
