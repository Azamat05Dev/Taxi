"""
Passenger Handlers Package
"""
from aiogram import Router

from bot.handlers.passenger.start import router as start_router
from bot.handlers.passenger.order import router as order_router
from bot.handlers.passenger.profile import router as profile_router
from bot.handlers.passenger.safety import router as safety_router
from bot.handlers.passenger.rating import router as rating_router


def get_passenger_router() -> Router:
    """Yo'lovchi uchun barcha routerlarni birlashtirish"""
    router = Router(name="passenger")
    
    router.include_router(start_router)
    router.include_router(order_router)
    router.include_router(profile_router)
    router.include_router(safety_router)
    router.include_router(rating_router)
    
    return router
