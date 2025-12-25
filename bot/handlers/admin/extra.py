"""
Admin qo'shimcha handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from bot.database.models import User, Driver, Order, SavedLocation, PopularLocation
from bot.database.models.order import OrderStatus
from bot.config import settings
from bot.services.pricing import format_price


router = Router(name="admin_extra")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_list


@router.message(F.text == "💰 Moliya")
async def show_finance(message: Message, session: AsyncSession):
    """Moliya statistikasi"""
    if not is_admin(message.from_user.id):
        return
    
    # Jami daromad
    total_result = await session.execute(
        select(func.sum(Order.final_price)).where(Order.status == OrderStatus.COMPLETED)
    )
    total_revenue = total_result.scalar() or 0
    
    # Komissiya
    commission_rate = settings.driver_commission
    total_commission = int(total_revenue * commission_rate / 100)
    
    # Haydovchilarga to'langan
    drivers_paid = total_revenue - total_commission
    
    # Bugungi
    from datetime import datetime
    today = datetime.utcnow().date()
    today_result = await session.execute(
        select(func.sum(Order.final_price)).where(
            Order.status == OrderStatus.COMPLETED,
            func.date(Order.completed_at) == today
        )
    )
    today_revenue = today_result.scalar() or 0
    
    await message.answer(
        f"💰 <b>Moliya statistikasi</b>\n\n"
        f"📊 <b>Jami:</b>\n"
        f"💵 Umumiy aylanma: {format_price(total_revenue, 'uz')}\n"
        f"📈 Komissiya ({commission_rate}%): {format_price(total_commission, 'uz')}\n"
        f"🚗 Haydovchilarga: {format_price(drivers_paid, 'uz')}\n\n"
        f"📅 <b>Bugun:</b>\n"
        f"💵 Daromad: {format_price(today_revenue, 'uz')}\n"
        f"📈 Komissiya: {format_price(int(today_revenue * commission_rate / 100), 'uz')}",
        parse_mode="HTML"
    )


@router.message(F.text == "📍 Manzillar")
async def show_locations(message: Message, session: AsyncSession):
    """Mashhur manzillar boshqaruvi"""
    if not is_admin(message.from_user.id):
        return
    
    # Mashhur joylar soni
    popular_count = await session.execute(
        select(func.count(PopularLocation.id))
    )
    popular_total = popular_count.scalar() or 0
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Yangi joy qo'shish", callback_data="location:add"))
    builder.row(InlineKeyboardButton(text="📋 Barcha joylar", callback_data="location:list"))
    
    await message.answer(
        f"📍 <b>Mashhur manzillar</b>\n\n"
        f"📊 Jami joylar: {popular_total}\n\n"
        f"Quyidagi amallardan birini tanlang:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "location:list")
async def list_locations(callback: CallbackQuery, session: AsyncSession):
    """Mashhur joylar ro'yxati"""
    if not is_admin(callback.from_user.id):
        return
    
    await callback.answer()
    
    result = await session.execute(
        select(PopularLocation).order_by(PopularLocation.usage_count.desc()).limit(20)
    )
    locations = result.scalars().all()
    
    if not locations:
        await callback.message.edit_text("📍 Mashhur joylar yo'q")
        return
    
    text = "📍 <b>Mashhur joylar:</b>\n\n"
    for loc in locations:
        text += f"• {loc.name_uz} ({loc.category or 'Boshqa'})\n"
    
    await callback.message.edit_text(text, parse_mode="HTML")


@router.callback_query(F.data.startswith("settings:"))
async def handle_settings(callback: CallbackQuery, session: AsyncSession):
    """Sozlamalar handleri"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    
    setting = callback.data.split(":")[1]
    
    if setting == "pricing":
        await callback.answer()
        await callback.message.edit_text(
            f"💰 <b>Joriy narxlar:</b>\n\n"
            f"📍 Boshlang'ich: {format_price(settings.base_fare, 'uz')}\n"
            f"📏 Har km: {format_price(settings.price_per_km, 'uz')}\n"
            f"🔻 Minimal: {format_price(settings.min_fare, 'uz')}\n\n"
            f"⚠️ Narxlarni o'zgartirish uchun .env faylini tahrirlang",
            parse_mode="HTML"
        )
    
    elif setting == "commission":
        await callback.answer()
        await callback.message.edit_text(
            f"📊 <b>Komissiya:</b>\n\n"
            f"Joriy komissiya: {settings.driver_commission}%\n\n"
            f"⚠️ O'zgartirish uchun .env faylini tahrirlang",
            parse_mode="HTML"
        )
    
    elif setting == "zones":
        await callback.answer()
        await callback.message.edit_text(
            "🗺️ <b>Zonalar:</b>\n\n"
            "Hozircha faqat Nukus shahri\n\n"
            "⚠️ Qo'shimcha zonalar keyingi versiyada",
            parse_mode="HTML"
        )
    
    elif setting == "hours":
        await callback.answer()
        await callback.message.edit_text(
            "⏰ <b>Ish vaqti:</b>\n\n"
            "Bot 24/7 ishlaydi\n\n"
            "Tungi tarif: 22:00 - 06:00 (x1.2)",
            parse_mode="HTML"
        )
    
    elif setting == "admins":
        await callback.answer()
        admin_list = ", ".join(str(a) for a in settings.admin_list)
        await callback.message.edit_text(
            f"👨‍💼 <b>Adminlar:</b>\n\n"
            f"ID lar: {admin_list}\n\n"
            f"⚠️ O'zgartirish uchun .env faylini tahrirlang",
            parse_mode="HTML"
        )
    
    else:
        await callback.answer("⚠️ Bu funksiya hali tayyor emas")
