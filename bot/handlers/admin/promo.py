"""
Promo kod boshqaruvi (Admin)
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import random
import string

from bot.database.models import PromoCode
from bot.database.models.promo import DiscountType
from bot.states.admin import PromoCodeState
from bot.keyboards.admin import get_promo_create_keyboard
from bot.config import settings
from bot.services.pricing import format_price


router = Router(name="admin_promo")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_list


def generate_promo_code(length: int = 8) -> str:
    """Tasodifiy promo kod yaratish"""
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


@router.message(F.text == "🎁 Promo kodlar")
async def show_promo_menu(message: Message, session: AsyncSession):
    """Promo kodlar menyusi"""
    if not is_admin(message.from_user.id):
        return
    
    # Faol promo kodlar soni
    active_count = await session.execute(
        select(PromoCode).where(
            PromoCode.is_active == True,
            PromoCode.valid_until >= datetime.utcnow()
        )
    )
    active_promos = len(active_count.scalars().all())
    
    await message.answer(
        f"🎁 <b>Promo kodlar</b>\n\n"
        f"✅ Faol promo kodlar: {active_promos}\n\n"
        f"Quyidagi tugmalardan birini tanlang:",
        reply_markup=get_promo_create_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "promo:create")
async def start_promo_creation(callback: CallbackQuery, state: FSMContext):
    """Yangi promo kod yaratish"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    
    await callback.answer()
    
    # Avtomatik kod generatsiya qilish
    code = generate_promo_code()
    
    await callback.message.edit_text(
        f"🎁 <b>Yangi promo kod yaratish</b>\n\n"
        f"Tavsiya etilgan kod: <code>{code}</code>\n\n"
        f"O'zingiz kod kiriting yoki tavsiya etilganini qabul qilish uchun 'OK' yozing:",
        parse_mode="HTML"
    )
    
    await state.update_data(suggested_code=code)
    await state.set_state(PromoCodeState.code)


@router.message(PromoCodeState.code)
async def process_promo_code(message: Message, state: FSMContext):
    """Promo kod"""
    data = await state.get_data()
    
    if message.text.upper() == "OK":
        code = data.get("suggested_code")
    else:
        code = message.text.upper().replace(" ", "")
    
    await state.update_data(code=code)
    
    await message.answer(
        f"✅ Kod: <code>{code}</code>\n\n"
        f"Chegirma turini tanlang:\n"
        f"1️⃣ Foiz (masalan: 10%)\n"
        f"2️⃣ Belgilangan summa (masalan: 5000 so'm)\n\n"
        f"1 yoki 2 ni kiriting:",
        parse_mode="HTML"
    )
    
    await state.set_state(PromoCodeState.discount_type)


@router.message(PromoCodeState.discount_type)
async def process_discount_type(message: Message, state: FSMContext):
    """Chegirma turi"""
    if message.text == "1":
        discount_type = DiscountType.PERCENT
        await state.update_data(discount_type=discount_type)
        await message.answer("📊 Chegirma foizini kiriting (masalan: 10):")
    elif message.text == "2":
        discount_type = DiscountType.FIXED
        await state.update_data(discount_type=discount_type)
        await message.answer("💰 Chegirma summasini kiriting (so'mda, masalan: 5000):")
    else:
        await message.answer("❌ 1 yoki 2 ni kiriting!")
        return
    
    await state.set_state(PromoCodeState.discount_value)


@router.message(PromoCodeState.discount_value)
async def process_discount_value(message: Message, state: FSMContext, session: AsyncSession):
    """Chegirma qiymati va yakunlash"""
    try:
        value = int(message.text)
    except ValueError:
        await message.answer("❌ Faqat raqam kiriting!")
        return
    
    data = await state.get_data()
    
    # Promo kod yaratish
    promo = PromoCode(
        code=data.get("code"),
        discount_type=data.get("discount_type"),
        discount_value=value,
        max_uses_total=100,
        max_uses_per_user=1,
        valid_from=datetime.utcnow(),
        valid_until=datetime.utcnow() + timedelta(days=30),
        is_active=True,
        created_by=message.from_user.id
    )
    
    session.add(promo)
    await session.commit()
    
    await state.clear()
    
    discount_text = f"{value}%" if data.get("discount_type") == DiscountType.PERCENT else format_price(value, "uz")
    
    await message.answer(
        f"✅ <b>Promo kod yaratildi!</b>\n\n"
        f"🎁 Kod: <code>{promo.code}</code>\n"
        f"💰 Chegirma: {discount_text}\n"
        f"📅 Amal qiladi: 30 kun\n"
        f"🔢 Max ishlatish: 100 marta",
        parse_mode="HTML"
    )


@router.callback_query(F.data == "promo:list")
async def list_promos(callback: CallbackQuery, session: AsyncSession):
    """Promo kodlar ro'yxati"""
    if not is_admin(callback.from_user.id):
        return
    
    await callback.answer()
    
    result = await session.execute(
        select(PromoCode).where(PromoCode.is_active == True).order_by(PromoCode.created_at.desc()).limit(10)
    )
    promos = result.scalars().all()
    
    if not promos:
        await callback.message.edit_text("📋 Faol promo kodlar yo'q")
        return
    
    text = "📋 <b>Faol promo kodlar:</b>\n\n"
    
    for promo in promos:
        discount = f"{promo.discount_value}%" if promo.discount_type == DiscountType.PERCENT else format_price(promo.discount_value, "uz")
        text += (
            f"🎁 <code>{promo.code}</code>\n"
            f"   💰 {discount} | 📊 {promo.current_uses}/{promo.max_uses_total or '∞'}\n\n"
        )
    
    await callback.message.edit_text(text, parse_mode="HTML")
