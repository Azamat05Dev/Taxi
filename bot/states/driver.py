"""
Haydovchilar uchun FSM holatlar
"""
from aiogram.fsm.state import State, StatesGroup


class DriverRegistrationState(StatesGroup):
    """Haydovchi ro'yxatdan o'tish"""
    phone = State()
    first_name = State()
    last_name = State()
    
    # Mashina ma'lumotlari
    car_brand = State()
    car_model = State()
    car_year = State()
    car_color = State()
    car_number = State()
    car_class = State()
    
    # Hujjatlar
    license_photo = State()
    passport_photo = State()
    car_photo = State()
    
    # Tasdiqlash
    confirm = State()


class DriverProfileState(StatesGroup):
    """Haydovchi profil tahrirlash"""
    edit_phone = State()
    edit_car = State()
    upload_document = State()


class DriverOrderState(StatesGroup):
    """Haydovchi buyurtma jarayoni"""
    navigate_to_pickup = State()
    waiting_passenger = State()
    in_progress = State()
    complete = State()


class WithdrawState(StatesGroup):
    """Pul yechish"""
    amount = State()
    card_number = State()
    confirm = State()


class DriverSettingsState(StatesGroup):
    """Haydovchi sozlamalari"""
    max_distance = State()
    car_classes = State()
    language = State()
