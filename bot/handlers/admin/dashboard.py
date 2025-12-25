"""
Admin dashboard va asosiy funksiyalar
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from bot.database.models import User, Driver, Order
from bot.database.models.driver import DriverStatus
from bot.database.models.order import OrderStatus
from bot.keyboards.admin import (
    get_admin_main_menu,
    get_driver_approval_keyboard,
    get_settings_keyboard
)
from bot.config import settings
from bot.services.pricing import format_price


router = Router(name="admin_dashboard")


def is_admin(user_id: int) -> bool:
    """Admin ekanligini tekshirish"""
    return user_id in settings.admin_list


@router.message(Command("admin"))
async def admin_panel(message: Message, session: AsyncSession):
    """Admin paneli"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q")
        return
    
    await message.answer(
        "👨‍💼 <b>Admin Panel</b>\n\n"
        "Quyidagi menyudan foydalaning:",
        reply_markup=get_admin_main_menu(),
        parse_mode="HTML"
    )


@router.message(F.text == "📊 Dashboard")
async def show_dashboard(message: Message, session: AsyncSession):
    """Dashboard ko'rsatish"""
    if not is_admin(message.from_user.id):
        return
    
    # Statistika olish
    users_count = await session.execute(select(func.count(User.id)))
    users_total = users_count.scalar() or 0
    
    drivers_count = await session.execute(
        select(func.count(Driver.id)).where(Driver.status == DriverStatus.APPROVED)
    )
    drivers_total = drivers_count.scalar() or 0
    
    online_drivers = await session.execute(
        select(func.count(Driver.id)).where(Driver.is_online == True)
    )
    online_total = online_drivers.scalar() or 0
    
    pending_drivers = await session.execute(
        select(func.count(Driver.id)).where(Driver.status == DriverStatus.PENDING)
    )
    pending_total = pending_drivers.scalar() or 0
    
    # Bugungi buyurtmalar
    today = datetime.utcnow().date()
    today_orders = await session.execute(
        select(func.count(Order.id)).where(
            func.date(Order.created_at) == today
        )
    )
    orders_today = today_orders.scalar() or 0
    
    completed_today = await session.execute(
        select(func.count(Order.id)).where(
            func.date(Order.created_at) == today,
            Order.status == OrderStatus.COMPLETED
        )
    )
    completed = completed_today.scalar() or 0
    
    # Bugungi daromad
    revenue_result = await session.execute(
        select(func.sum(Order.final_price)).where(
            func.date(Order.created_at) == today,
            Order.status == OrderStatus.COMPLETED
        )
    )
    revenue_today = revenue_result.scalar() or 0
    
    await message.answer(
        f"📊 <b>Dashboard</b>\n\n"
        f"👥 <b>Foydalanuvchilar:</b> {users_total}\n"
        f"🚗 <b>Haydovchilar:</b> {drivers_total}\n"
        f"🟢 <b>Onlayn:</b> {online_total}\n"
        f"⏳ <b>Kutilmoqda:</b> {pending_total}\n\n"
        f"📅 <b>Bugun:</b>\n"
        f"📦 Buyurtmalar: {orders_today}\n"
        f"✅ Yakunlangan: {completed}\n"
        f"💰 Daromad: {format_price(revenue_today, 'uz')}",
        parse_mode="HTML"
    )


@router.message(F.text == "🚗 Haydovchilar")
async def show_drivers(message: Message, session: AsyncSession):
    """Haydovchilar ro'yxati"""
    if not is_admin(message.from_user.id):
        return
    
    # Tasdiqlanmagan haydovchilar
    pending = await session.execute(
        select(Driver).where(Driver.status == DriverStatus.PENDING).limit(10)
    )
    pending_drivers = pending.scalars().all()
    
    if pending_drivers:
        text = "⏳ <b>Tasdiqlanmagan haydovchilar:</b>\n\n"
        for driver in pending_drivers:
            text += (
                f"👤 {driver.full_name}\n"
                f"📞 {driver.phone}\n"
                f"🚗 {driver.car_info}\n\n"
            )
            await message.answer(
                text,
                reply_markup=get_driver_approval_keyboard(driver.id),
                parse_mode="HTML"
            )
            text = ""
    else:
        await message.answer("✅ Tasdiqlanmagan haydovchilar yo'q")
    
    # Tasdiqlangan haydovchilar soni
    approved = await session.execute(
        select(func.count(Driver.id)).where(Driver.status == DriverStatus.APPROVED)
    )
    approved_count = approved.scalar() or 0
    
    await message.answer(
        f"🚗 <b>Tasdiqlangan haydovchilar:</b> {approved_count}",
        parse_mode="HTML"
    )


@router.callback_query(F.data.regexp(r"admin_driver:\d+:approve"))
async def approve_driver(callback: CallbackQuery, session: AsyncSession):
    """Haydovchini tasdiqlash"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    
    driver_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()
    
    if driver:
        driver.status = DriverStatus.APPROVED
        await session.commit()
        
        await callback.answer("✅ Tasdiqlandi!")
        await callback.message.edit_text(
            f"✅ <b>Haydovchi tasdiqlandi!</b>\n\n"
            f"👤 {driver.full_name}\n"
            f"🚗 {driver.car_info}",
            parse_mode="HTML"
        )
        
        # Haydovchiga xabar yuborish
        try:
            await callback.bot.send_message(
                driver.telegram_id,
                "🎉 <b>Tabriklaymiz!</b>\n\n"
                "Sizning arizangiz tasdiqlandi!\n"
                "Endi buyurtmalar qabul qilishingiz mumkin.\n\n"
                "🟢 Onlayn rejimni yoqing va buyurtmalar kutib turing!",
                parse_mode="HTML"
            )
        except Exception:
            pass


@router.callback_query(F.data.regexp(r"admin_driver:\d+:reject"))
async def reject_driver(callback: CallbackQuery, session: AsyncSession):
    """Haydovchini rad etish"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    
    driver_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()
    
    if driver:
        driver.status = DriverStatus.REJECTED
        await session.commit()
        
        await callback.answer("❌ Rad etildi")
        await callback.message.edit_text(
            f"❌ <b>Haydovchi rad etildi</b>\n\n"
            f"👤 {driver.full_name}",
            parse_mode="HTML"
        )


@router.message(F.text == "👥 Foydalanuvchilar")
async def show_users(message: Message, session: AsyncSession):
    """Foydalanuvchilar statistikasi"""
    if not is_admin(message.from_user.id):
        return
    
    total = await session.execute(select(func.count(User.id)))
    total_users = total.scalar() or 0
    
    active = await session.execute(
        select(func.count(User.id)).where(User.is_active == True)
    )
    active_users = active.scalar() or 0
    
    vip = await session.execute(
        select(func.count(User.id)).where(User.is_vip == True)
    )
    vip_users = vip.scalar() or 0
    
    await message.answer(
        f"👥 <b>Foydalanuvchilar</b>\n\n"
        f"📊 Jami: {total_users}\n"
        f"✅ Faol: {active_users}\n"
        f"👑 VIP: {vip_users}",
        parse_mode="HTML"
    )


@router.message(F.text == "📋 Buyurtmalar")
async def show_orders(message: Message, session: AsyncSession):
    """Buyurtmalar statistikasi"""
    if not is_admin(message.from_user.id):
        return
    
    total = await session.execute(select(func.count(Order.id)))
    total_orders = total.scalar() or 0
    
    completed = await session.execute(
        select(func.count(Order.id)).where(Order.status == OrderStatus.COMPLETED)
    )
    completed_orders = completed.scalar() or 0
    
    cancelled = await session.execute(
        select(func.count(Order.id)).where(Order.status == OrderStatus.CANCELLED)
    )
    cancelled_orders = cancelled.scalar() or 0
    
    active = await session.execute(
        select(func.count(Order.id)).where(
            Order.status.in_([OrderStatus.SEARCHING, OrderStatus.ACCEPTED, OrderStatus.IN_PROGRESS])
        )
    )
    active_orders = active.scalar() or 0
    
    await message.answer(
        f"📋 <b>Buyurtmalar</b>\n\n"
        f"📊 Jami: {total_orders}\n"
        f"✅ Yakunlangan: {completed_orders}\n"
        f"❌ Bekor qilingan: {cancelled_orders}\n"
        f"🔄 Faol: {active_orders}",
        parse_mode="HTML"
    )


@router.message(F.text == "⚙️ Sozlamalar")
async def show_settings(message: Message):
    """Sozlamalar"""
    if not is_admin(message.from_user.id):
        return
    
    await message.answer(
        f"⚙️ <b>Sozlamalar</b>\n\n"
        f"💰 Boshlang'ich narx: {format_price(settings.base_fare, 'uz')}\n"
        f"📏 Km uchun: {format_price(settings.price_per_km, 'uz')}\n"
        f"🔻 Minimal: {format_price(settings.min_fare, 'uz')}\n"
        f"📊 Komissiya: {settings.driver_commission}%",
        reply_markup=get_settings_keyboard(),
        parse_mode="HTML"
    )
