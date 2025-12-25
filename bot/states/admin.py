"""
Admin FSM holatlar
"""
from aiogram.fsm.state import State, StatesGroup


class PromoCodeState(StatesGroup):
    """Promo kod yaratish"""
    code = State()
    discount_type = State()
    discount_value = State()
    max_discount = State()
    min_order = State()
    max_uses = State()
    valid_days = State()
    confirm = State()


class BroadcastState(StatesGroup):
    """Xabar yuborish"""
    select_audience = State()
    message = State()
    media = State()
    confirm = State()


class PricingState(StatesGroup):
    """Narxlarni o'zgartirish"""
    base_fare = State()
    price_per_km = State()
    min_fare = State()
    confirm = State()


class LocationState(StatesGroup):
    """Mashhur manzil qo'shish"""
    name = State()
    name_uz = State()
    name_ru = State()
    name_kaa = State()
    category = State()
    location = State()
    confirm = State()


class RejectDriverState(StatesGroup):
    """Haydovchini rad etish"""
    reason = State()


class BonusState(StatesGroup):
    """Bonus berish"""
    amount = State()
    reason = State()


class MessageUserState(StatesGroup):
    """Foydalanuvchiga xabar"""
    message = State()
