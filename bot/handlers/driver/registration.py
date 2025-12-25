"""
Haydovchi ro'yxatdan o'tish handlerlari
"""
import re
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import Driver, User
from bot.database.models.driver import DriverStatus, CarClass
from bot.states.driver import DriverRegistrationState
from bot.keyboards.driver import get_driver_main_menu, get_driver_registration_keyboard
from bot.keyboards.passenger import get_phone_keyboard, get_main_menu_keyboard
from bot.utils.helpers import validate_phone, format_phone, validate_car_number, format_car_number


router = Router(name="driver_registration")


@router.message(F.text == "🚗 Ro'yxatdan o'tish")
async def start_driver_registration(message: Message, state: FSMContext, session: AsyncSession):
    """Haydovchi ro'yxatdan o'tishni boshlash"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    existing_driver = result.scalar_one_or_none()
    
    if existing_driver:
        if existing_driver.status == DriverStatus.APPROVED:
            await message.answer(
                "✅ Siz allaqachon haydovchi sifatida ro'yxatdan o'tgansiz!",
                reply_markup=get_driver_main_menu("uz", existing_driver.is_online)
            )
        elif existing_driver.status == DriverStatus.PENDING:
            await message.answer("⏳ Sizning arizangiz ko'rib chiqilmoqda...")
        else:
            await message.answer("❌ Sizning arizangiz rad etilgan. Yordam uchun murojaat qiling.")
        return
    
    await message.answer(
        "🚗 <b>Haydovchi ro'yxatdan o'tish</b>\n\n"
        "Iltimos, telefon raqamingizni yuboring:",
        reply_markup=get_phone_keyboard("uz"),
        parse_mode="HTML"
    )
    await state.set_state(DriverRegistrationState.phone)


@router.message(DriverRegistrationState.phone, F.contact)
async def process_driver_phone_contact(message: Message, state: FSMContext):
    """Telefon raqamini kontakt orqali olish"""
    phone = message.contact.phone_number
    await state.update_data(phone=format_phone(phone))
    
    await message.answer("👤 Ismingizni kiriting:", reply_markup=None)
    await state.set_state(DriverRegistrationState.first_name)


@router.message(DriverRegistrationState.phone)
async def process_driver_phone_text(message: Message, state: FSMContext):
    """Telefon matn orqali"""
    if not validate_phone(message.text):
        await message.answer("❌ Telefon raqami noto'g'ri. Qaytadan kiriting:")
        return
    
    await state.update_data(phone=format_phone(message.text))
    await message.answer("👤 Ismingizni kiriting:")
    await state.set_state(DriverRegistrationState.first_name)


@router.message(DriverRegistrationState.first_name)
async def process_driver_first_name(message: Message, state: FSMContext):
    """Ismni qabul qilish"""
    from bot.utils.helpers import validate_name
    
    is_valid, error_msg = validate_name(message.text)
    if not is_valid:
        await message.answer(f"❌ {error_msg}\n\n👤 Ismingizni qaytadan kiriting:")
        return
    
    await state.update_data(first_name=message.text.strip())
    await message.answer("👤 Familiyangizni kiriting:")
    await state.set_state(DriverRegistrationState.last_name)


@router.message(DriverRegistrationState.last_name)
async def process_driver_last_name(message: Message, state: FSMContext):
    """Familiyani qabul qilish"""
    from bot.utils.helpers import validate_name
    
    is_valid, error_msg = validate_name(message.text)
    if not is_valid:
        await message.answer(f"❌ {error_msg}\n\n👤 Familiyangizni qaytadan kiriting:")
        return
    
    await state.update_data(last_name=message.text.strip())
    await message.answer("🚗 Mashina rusumini kiriting (masalan: Chevrolet, Daewoo):")
    await state.set_state(DriverRegistrationState.car_brand)


@router.message(DriverRegistrationState.car_brand)
async def process_car_brand(message: Message, state: FSMContext):
    """Mashina rusumi"""
    from bot.utils.helpers import validate_car_brand
    
    is_valid, error_msg = validate_car_brand(message.text)
    if not is_valid:
        await message.answer(f"❌ {error_msg}\n\n🚗 Mashina rusumini qaytadan kiriting:")
        return
    
    await state.update_data(car_brand=message.text.strip())
    await message.answer("🚗 Mashina modeli (masalan: Nexia, Gentra, Cobalt):")
    await state.set_state(DriverRegistrationState.car_model)


@router.message(DriverRegistrationState.car_model)
async def process_car_model(message: Message, state: FSMContext):
    """Mashina modeli"""
    text = message.text.strip()
    if len(text) < 2:
        await message.answer("❌ Model kamida 2 ta belgi bo'lishi kerak\n\n🚗 Modelni qaytadan kiriting:")
        return
    
    await state.update_data(car_model=text)
    await message.answer("📅 Mashina yili (masalan: 2020):")
    await state.set_state(DriverRegistrationState.car_year)


@router.message(DriverRegistrationState.car_year)
async def process_car_year(message: Message, state: FSMContext):
    """Mashina yili"""
    from bot.utils.helpers import validate_car_year
    
    is_valid, error_msg, year = validate_car_year(message.text)
    if not is_valid:
        await message.answer(f"❌ {error_msg}\n\n📅 Mashina yilini qaytadan kiriting:")
        return
    
    await state.update_data(car_year=year)
    await message.answer("🎨 Mashina rangi (masalan: Oq, Qora, Kumush):")
    await state.set_state(DriverRegistrationState.car_color)


@router.message(DriverRegistrationState.car_color)
async def process_car_color(message: Message, state: FSMContext):
    """Mashina rangi"""
    text = message.text.strip()
    if len(text) < 2:
        await message.answer("❌ Rang kamida 2 ta belgi bo'lishi kerak\n\n🎨 Rangni qaytadan kiriting:")
        return
    
    if re.search(r'\d', text):
        await message.answer("❌ Rangda raqamlar bo'lmasligi kerak\n\n🎨 Rangni qaytadan kiriting:")
        return
    
    await state.update_data(car_color=text)
    await message.answer("🔢 Mashina davlat raqami (masalan: 01A123BC):")
    await state.set_state(DriverRegistrationState.car_number)


@router.message(DriverRegistrationState.car_number)
async def process_car_number(message: Message, state: FSMContext, session: AsyncSession):
    """Mashina raqami va ro'yxatdan o'tishni yakunlash"""
    try:
        car_number = message.text.upper().replace(" ", "")
        formatted_number = car_number  # Keep simple, don't format
        
        await state.update_data(car_number=formatted_number)
        
        data = await state.get_data()
        
        # Yangi haydovchi yaratish
        driver = Driver(
            telegram_id=message.from_user.id,
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            phone=data.get("phone", ""),
            car_brand=data.get("car_brand", ""),
            car_model=data.get("car_model", ""),
            car_year=data.get("car_year"),
            car_color=data.get("car_color", ""),
            car_number=formatted_number,
            car_class=CarClass.ECONOMY,
            status=DriverStatus.PENDING,
            language=data.get("language", "uz")
        )
        
        session.add(driver)
        await session.commit()
        
        await state.clear()
        
        language = data.get("language", "uz")
        
        await message.answer(
            "✅ <b>Ro'yxatdan o'tish muvaffaqiyatli!</b>\n\n"
            f"👤 Ism: {driver.first_name} {driver.last_name}\n"
            f"📞 Telefon: {driver.phone}\n"
            f"🚗 Mashina: {driver.car_brand} {driver.car_model}\n"
            f"🔢 Raqam: {driver.car_number}\n\n"
            "⏳ Sizning arizangiz ko'rib chiqilmoqda.\n"
            "Tasdiqlangach, sizga xabar beramiz.",
            reply_markup=get_main_menu_keyboard(language),
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Driver registration error: {e}")
        await message.answer(
            "❌ Xatolik yuz berdi. Qaytadan urinib ko'ring.\n"
            "/start buyrug'ini yuboring."
        )
        await state.clear()

