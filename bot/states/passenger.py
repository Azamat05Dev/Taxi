"""
Yo'lovchilar uchun FSM holatlar
"""
from aiogram.fsm.state import State, StatesGroup


class RegistrationState(StatesGroup):
    """Ro'yxatdan o'tish holatlari"""
    language = State()          # Til tanlash
    phone = State()             # Telefon raqami


class OrderState(StatesGroup):
    """Buyurtma berish holatlari"""
    pickup_location = State()      # Qayerdan (lokatsiya)
    pickup_address = State()       # Qayerdan (manzil matni)
    destination_location = State() # Qayerga (lokatsiya)
    destination_address = State()  # Qayerga (manzil matni)
    stops = State()                # Oraliq to'xtashlar
    car_class = State()            # Mashina sinfi
    payment_method = State()       # To'lov usuli
    promo_code = State()           # Promo kod kiritish
    comment = State()              # Izoh
    confirm = State()              # Tasdiqlash


class ProfileState(StatesGroup):
    """Profil tahrirlash"""
    edit_name = State()
    edit_phone = State()
    change_language = State()
    add_home = State()
    add_work = State()


class SaveLocationState(StatesGroup):
    """Manzilni saqlash"""
    name = State()
    location = State()


class SupportState(StatesGroup):
    """Yordam so'rash"""
    message = State()


class ReviewState(StatesGroup):
    """Sharh yozish"""
    rating = State()
    comment = State()
