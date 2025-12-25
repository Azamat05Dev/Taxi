"""
/start va ro'yxatdan o'tish handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import User
from bot.states.passenger import RegistrationState
from bot.keyboards.passenger import (
    get_language_keyboard, 
    get_phone_keyboard,
    get_main_menu_keyboard
)
from bot.config import settings, LANGUAGES
from bot.utils.i18n import t
from bot.utils.helpers import format_phone, validate_phone, get_greeting


router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, session: AsyncSession):
    """
    /start buyrug'i - botni boshlash
    """
    await state.clear()
    
    telegram_id = message.from_user.id
    
    # Foydalanuvchini bazadan qidirish
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()
    
    if user:
        # Mavjud foydalanuvchi
        greeting = get_greeting(user.language)
        
        await message.answer(
            f"{greeting}, <b>{user.first_name}</b>! 👋\n\n"
            f"🚕 <b>Manzilden Manzilge</b> ga xush kelibsiz!\n\n"
            f"Taxi chaqirish uchun quyidagi menyudan foydalaning:",
            reply_markup=get_main_menu_keyboard(user.language),
            parse_mode="HTML"
        )
    else:
        # Yangi foydalanuvchi - tilni tanlash
        await message.answer(
            "👋 <b>Salom! Xush kelibsiz!</b>\n\n"
            "🚕 <b>Manzilden Manzilge</b> - Qoraqalpog'istondagi eng qulay taxi xizmati!\n\n"
            "🌐 Iltimos, tilni tanlang / Выберите язык / Tildi tańlań:",
            reply_markup=get_language_keyboard(),
            parse_mode="HTML"
        )
        await state.set_state(RegistrationState.language)


@router.callback_query(RegistrationState.language, F.data.startswith("lang:"))
async def process_language_selection(
    callback: CallbackQuery, 
    state: FSMContext, 
    session: AsyncSession
):
    """Til tanlash"""
    await callback.answer()
    
    language = callback.data.split(":")[1]
    await state.update_data(language=language)
    
    await callback.message.edit_text(
        t("welcome.phone_request", language),
        reply_markup=None
    )
    
    await callback.message.answer(
        t("welcome.phone_request", language),
        reply_markup=get_phone_keyboard(language)
    )
    
    await state.set_state(RegistrationState.phone)


@router.message(RegistrationState.phone, F.contact)
async def process_phone_contact(
    message: Message, 
    state: FSMContext, 
    session: AsyncSession
):
    """Telefon raqamini kontakt orqali olish"""
    phone = message.contact.phone_number
    data = await state.get_data()
    language = data.get("language", "uz")
    
    # Yangi foydalanuvchi yaratish
    user = User(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        phone=format_phone(phone),
        language=language
    )
    
    session.add(user)
    await session.commit()
    
    await state.clear()
    
    await message.answer(
        t("welcome.registration_complete", language) + "\n\n" +
        t("welcome.intro", language, name=user.first_name),
        reply_markup=get_main_menu_keyboard(language),
        parse_mode="HTML"
    )


@router.message(RegistrationState.phone)
async def process_phone_text(
    message: Message, 
    state: FSMContext, 
    session: AsyncSession
):
    """Telefon raqamini matn orqali olish"""
    phone = message.text
    data = await state.get_data()
    language = data.get("language", "uz")
    
    if not validate_phone(phone):
        await message.answer(
            t("errors.invalid_phone", language),
            reply_markup=get_phone_keyboard(language)
        )
        return
    
    # Yangi foydalanuvchi yaratish
    user = User(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        phone=format_phone(phone),
        language=language
    )
    
    session.add(user)
    await session.commit()
    
    await state.clear()
    
    await message.answer(
        t("welcome.registration_complete", language) + "\n\n" +
        t("welcome.intro", language, name=user.first_name),
        reply_markup=get_main_menu_keyboard(language),
        parse_mode="HTML"
    )


@router.message(Command("help"))
async def cmd_help(message: Message, session: AsyncSession):
    """Yordam"""
    # Foydalanuvchi tilini olish
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    language = user.language if user else "uz"
    
    help_text = {
        "uz": (
            "📖 <b>Yordam</b>\n\n"
            "🚕 <b>Taxi chaqirish:</b>\n"
            "1. '🚕 Taxi chaqirish' tugmasini bosing\n"
            "2. Joylashuvingizni yuboring\n"
            "3. Manzilni kiriting\n"
            "4. Buyurtmani tasdiqlang\n\n"
            "📞 <b>Yordam:</b> @ManzildenManzilge_Support"
        ),
        "ru": (
            "📖 <b>Помощь</b>\n\n"
            "🚕 <b>Вызов такси:</b>\n"
            "1. Нажмите '🚕 Заказать такси'\n"
            "2. Отправьте местоположение\n"
            "3. Введите адрес назначения\n"
            "4. Подтвердите заказ\n\n"
            "📞 <b>Поддержка:</b> @ManzildenManzilge_Support"
        ),
        "kaa": (
            "📖 <b>Járdem</b>\n\n"
            "🚕 <b>Taxi shaqırıw:</b>\n"
            "1. '🚕 Taxi shaqırıw' túymesin basıń\n"
            "2. Ornıńızdı jiberiń\n"
            "3. Manzildi kiritiń\n"
            "4. Buyırtpanı tastıyıqlań\n\n"
            "📞 <b>Járdem:</b> @ManzildenManzilge_Support"
        )
    }
    
    await message.answer(
        help_text.get(language, help_text["uz"]),
        parse_mode="HTML"
    )


@router.message(Command("language"))
async def cmd_language(message: Message, state: FSMContext):
    """Til o'zgartirish"""
    await message.answer(
        "🌐 Tilni tanlang / Выберите язык / Tildi tańlań:",
        reply_markup=get_language_keyboard()
    )


@router.callback_query(F.data.startswith("lang:"))
async def change_language(
    callback: CallbackQuery, 
    session: AsyncSession
):
    """Mavjud foydalanuvchi uchun til o'zgartirish"""
    await callback.answer()
    
    language = callback.data.split(":")[1]
    
    result = await session.execute(
        select(User).where(User.telegram_id == callback.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if user:
        user.language = language
        await session.commit()
        
        lang_name = LANGUAGES.get(language, language)
        
        await callback.message.edit_text(
            f"✅ {t('common.success', language)}\n\n"
            f"🌐 {lang_name}",
            reply_markup=None
        )
        
        await callback.message.answer(
            t("welcome.intro", language, name=user.first_name),
            reply_markup=get_main_menu_keyboard(language),
            parse_mode="HTML"
        )
