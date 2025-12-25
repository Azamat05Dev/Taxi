"""
Profil handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import User, Order
from bot.keyboards.passenger import get_main_menu_keyboard, get_language_keyboard
from bot.utils.i18n import t
from bot.utils.helpers import format_phone
from bot.services.pricing import format_price


router = Router(name="profile")


@router.message(F.text.in_(["👤 Profil", "👤 Профиль"]))
async def show_profile(message: Message, session: AsyncSession):
    """Profilni ko'rsatish"""
    # Haydovchi ekanligini tekshirish (haydovchi uchun boshqa handler ishlaydi)
    from bot.database.models import Driver
    driver_result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = driver_result.scalar_one_or_none()
    if driver:
        return  # Driver profile handler buni oladi
    
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Profil topilmadi. /start buyrug'ini yuboring")
        return
    
    language = user.language
    
    text = (
        f"👤 <b>{t('profile.title', language)}</b>\n\n"
        f"📝 <b>{t('profile.name', language)}:</b> {user.full_name}\n"
        f"📱 <b>{t('profile.phone', language)}:</b> {user.phone or 'Kiritilmagan'}\n"
        f"🌐 <b>{t('profile.language', language)}:</b> {language.upper()}\n\n"
        f"🚕 <b>{t('profile.trips', language)}:</b> {user.total_trips}\n"
        f"🎁 <b>{t('profile.bonus', language)}:</b> {format_price(user.bonus_balance, language)}\n"
        f"⭐ <b>{t('profile.rating', language)}:</b> {user.rating:.1f}"
    )
    
    await message.answer(text, parse_mode="HTML")


@router.callback_query(F.data == "passenger_settings:language")
async def passenger_change_language(callback: CallbackQuery):
    """Yo'lovchi tilini o'zgartirish"""
    await callback.answer()
    await callback.message.edit_text(
        "🌐 Tilni tanlang:",
        reply_markup=get_language_keyboard()
    )


@router.message(F.text.in_(["📜 Sayohatlarim", "📜 Мои поездки", "📜 Saparlarm"]))
async def show_history(message: Message, session: AsyncSession):
    """Sayohatlar tarixini ko'rsatish"""
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ /start buyrug'ini yuboring")
        return
    
    language = user.language
    
    orders_result = await session.execute(
        select(Order).where(Order.passenger_id == user.id).order_by(Order.created_at.desc()).limit(10)
    )
    orders = orders_result.scalars().all()
    
    if not orders:
        await message.answer(t("history.empty", language))
        return
    
    text = f"📜 <b>{t('history.title', language)}</b>\n\n"
    
    status_icons = {
        "completed": "✅", "cancelled": "❌", "in_progress": "🚗",
        "pending": "⏳", "searching": "🔍", "accepted": "👤", "arrived": "📍"
    }
    
    for order in orders:
        icon = status_icons.get(order.status.value if hasattr(order.status, 'value') else order.status, "📋")
        date = order.created_at.strftime("%d.%m.%Y %H:%M")
        price = format_price(order.final_price or order.estimated_price, language)
        
        text += (
            f"{icon} <b>{date}</b>\n"
            f"   📍 {order.pickup_address[:30]}...\n"
            f"   🎯 {order.destination_address[:30]}...\n"
            f"   💰 {price}\n\n"
        )
    
    await message.answer(text, parse_mode="HTML")


@router.message(F.text.in_(["💬 Yordam", "💬 Поддержка", "💬 Járdem"]))
async def show_support(message: Message, session: AsyncSession):
    """Yordam"""
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    language = user.language if user else "uz"
    
    text = (
        f"💬 <b>{t('support.title', language)}</b>\n\n"
        f"📞 Telefon: +998 XX XXX XX XX\n"
        f"📧 Email: support@manzildenmanzilge.uz\n"
        f"💬 Telegram: @ManzildenManzilge_Support\n\n"
        f"⏰ Ish vaqti: 24/7"
    )
    
    await message.answer(text, parse_mode="HTML")


@router.message(F.text.in_(["🚗 Haydovchi bo'lish", "🚗 Стать водителем", "🚗 Haydawshı bolıw"]))
async def become_driver(message: Message, state: FSMContext, session: AsyncSession):
    """Haydovchi bo'lish - ro'yxatdan o'tishni boshlash"""
    from bot.database.models import Driver
    from bot.database.models.driver import DriverStatus
    from bot.states.driver import DriverRegistrationState
    from bot.keyboards.passenger import get_phone_keyboard
    from bot.keyboards.driver import get_driver_main_menu
    
    # Foydalanuvchi tilini olish
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    language = user.language if user else "uz"
    
    # Haydovchi allaqachon ro'yxatdan o'tganmi?
    driver_result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    existing_driver = driver_result.scalar_one_or_none()
    
    if existing_driver:
        if existing_driver.status == DriverStatus.APPROVED:
            await message.answer(
                "✅ Siz allaqachon haydovchi sifatida ro'yxatdan o'tgansiz!",
                reply_markup=get_driver_main_menu(language, existing_driver.is_online)
            )
        elif existing_driver.status == DriverStatus.PENDING:
            await message.answer(
                "⏳ Sizning arizangiz ko'rib chiqilmoqda...\n"
                "Admin tez orada tasdiqlaydi."
            )
        else:
            await message.answer(
                "❌ Sizning arizangiz rad etilgan.\n"
                "Yordam uchun: @ManzildenManzilge_Support"
            )
        return
    
    # Yangi ro'yxatdan o'tish
    texts = {
        "uz": (
            "🚗 <b>Haydovchi ro'yxatdan o'tish</b>\n\n"
            "Manzilden Manzilge jamoasiga xush kelibsiz!\n\n"
            "📱 Iltimos, telefon raqamingizni yuboring:"
        ),
        "ru": (
            "🚗 <b>Регистрация водителя</b>\n\n"
            "Добро пожаловать в команду Manzildan Manzilga!\n\n"
            "📱 Пожалуйста, отправьте ваш номер телефона:"
        ),
        "kaa": (
            "🚗 <b>Haydawshı dizimnen ótiw</b>\n\n"
            "Manzilden Manzilge toparna xosh keldińiz!\n\n"
            "📱 Iltimas, telefon nomerińizdi jiberiń:"
        )
    }
    
    await state.update_data(language=language)
    
    await message.answer(
        texts.get(language, texts["uz"]),
        reply_markup=get_phone_keyboard(language),
        parse_mode="HTML"
    )
    
    await state.set_state(DriverRegistrationState.phone)

