"""
Haydovchi profil va sozlamalar handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import Driver, Order, User
from bot.database.models.driver import DriverStatus
from bot.database.models.order import OrderStatus
from bot.keyboards.driver import get_driver_main_menu
from bot.keyboards.passenger import get_main_menu_keyboard, get_language_keyboard
from bot.services.pricing import format_price


router = Router(name="driver_profile")


@router.message(F.text.in_(["👤 Profil", "👤 Профиль"]))
async def show_driver_profile(message: Message, session: AsyncSession):
    """Haydovchi profilini ko'rsatish"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        # Yo'lovchi profili
        user_result = await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        if user:
            language = user.language
            await message.answer(
                f"👤 <b>Sizning profilingiz</b>\n\n"
                f"📝 <b>Ism:</b> {user.full_name}\n"
                f"📱 <b>Telefon:</b> {user.phone or 'Kiritilmagan'}\n"
                f"🌐 <b>Til:</b> {language.upper()}\n\n"
                f"🚕 <b>Sayohatlar:</b> {user.total_trips}\n"
                f"🎁 <b>Bonus:</b> {format_price(user.bonus_balance, language)}\n"
                f"⭐ <b>Reyting:</b> {user.rating:.1f}",
                parse_mode="HTML"
            )
        return
    
    language = driver.language or "uz"
    status_text = {
        DriverStatus.PENDING: "⏳ Kutilmoqda",
        DriverStatus.APPROVED: "✅ Tasdiqlangan",
        DriverStatus.REJECTED: "❌ Rad etilgan",
        DriverStatus.BLOCKED: "🚫 Bloklangan"
    }
    
    await message.answer(
        f"👤 <b>Haydovchi profili</b>\n\n"
        f"📝 <b>Ism:</b> {driver.full_name}\n"
        f"📱 <b>Telefon:</b> {driver.phone}\n"
        f"📊 <b>Holat:</b> {status_text.get(driver.status, driver.status)}\n\n"
        f"🚗 <b>Mashina:</b> {driver.car_info}\n"
        f"🔢 <b>Raqam:</b> {driver.car_number}\n\n"
        f"⭐ <b>Reyting:</b> {driver.rating:.1f}\n"
        f"🚕 <b>Sayohatlar:</b> {driver.total_trips}\n"
        f"💰 <b>Jami daromad:</b> {format_price(driver.total_earned, language)}",
        parse_mode="HTML"
    )


@router.message(F.text.in_(["⚙️ Sozlamalar", "⚙️ Настройки", "⚙️ Sazlawlar"]))
async def show_driver_settings(message: Message, session: AsyncSession):
    """Haydovchi sozlamalari"""
    # Admin emasligini tekshirish (admin uchun boshqa handler ishlaydi)
    from bot.config import settings as app_settings
    if message.from_user.id in app_settings.admin_list:
        return  # Admin handler buni oladi
    
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        # Yo'lovchi sozlamalari
        from bot.database.models import User
        user_result = await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )
        user = user_result.scalar_one_or_none()
        if user:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            from aiogram.types import InlineKeyboardButton
            
            builder = InlineKeyboardBuilder()
            builder.row(InlineKeyboardButton(text="🌐 Tilni o'zgartirish", callback_data="passenger_settings:language"))
            
            await message.answer(
                "⚙️ <b>Sozlamalar</b>\n\n"
                "Kerakli sozlamani tanlang:",
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
        return
    
    language = driver.language or "uz"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🌐 Tilni o'zgartirish", callback_data="driver_settings:language"))
    builder.row(InlineKeyboardButton(text="📱 Telefonni o'zgartirish", callback_data="driver_settings:phone"))
    builder.row(InlineKeyboardButton(text="🚗 Mashina ma'lumotlari", callback_data="driver_settings:car"))
    builder.row(InlineKeyboardButton(text="🔔 Bildirishnomalar", callback_data="driver_settings:notifications"))
    
    await message.answer(
        "⚙️ <b>Sozlamalar</b>\n\n"
        "Kerakli sozlamani tanlang:",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "driver_settings:language")
async def driver_change_language(callback: CallbackQuery):
    """Tilni o'zgartirish"""
    await callback.answer()
    await callback.message.edit_text(
        "🌐 Tilni tanlang:",
        reply_markup=get_language_keyboard()
    )


@router.callback_query(F.data.startswith("lang:"))
async def driver_set_language(callback: CallbackQuery, session: AsyncSession):
    """Haydovchi tilini saqlash"""
    await callback.answer()
    
    language = callback.data.split(":")[1]
    
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == callback.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if driver:
        driver.language = language
        await session.commit()
        
        await callback.message.edit_text(
            f"✅ Til o'zgartirildi: {language.upper()}"
        )
        
        await callback.message.answer(
            "🚕 Asosiy menyu",
            reply_markup=get_driver_main_menu(language, driver.is_online)
        )


# ==================== CALLBACK HANDLERS ====================

@router.callback_query(F.data.regexp(r"driver_order:\d+:navigate"))
async def driver_navigate(callback: CallbackQuery, session: AsyncSession):
    """Navigatsiya"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if order:
        # Manzilga qarab navigate
        if order.status in [OrderStatus.ACCEPTED]:
            lat, lon = order.pickup_lat, order.pickup_lon
            address = order.pickup_address
        else:
            lat, lon = order.destination_lat, order.destination_lon
            address = order.destination_address
        
        # Google Maps yoki Yandex Maps link
        google_link = f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"
        yandex_link = f"https://yandex.com/maps/?rtext=~{lat},{lon}&rtt=auto"
        
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🗺️ Google Maps", url=google_link))
        builder.row(InlineKeyboardButton(text="🗺️ Yandex Maps", url=yandex_link))
        builder.row(InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"driver_order:{order_id}:back"))
        
        await callback.message.answer(
            f"🗺️ <b>Navigatsiya</b>\n\n"
            f"📍 Manzil: {address}\n\n"
            f"Quyidagi xaritadan birini tanlang:",
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )


@router.callback_query(F.data.regexp(r"driver_order:\d+:call"))
async def driver_call_passenger(callback: CallbackQuery, session: AsyncSession):
    """Yo'lovchiga qo'ng'iroq"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if order:
        passenger_result = await session.execute(
            select(User).where(User.id == order.passenger_id)
        )
        passenger = passenger_result.scalar_one_or_none()
        
        if passenger and passenger.phone:
            # Telefon raqam bilan ko'rsatish
            await callback.message.answer(
                f"📞 <b>Yo'lovchi bilan bog'lanish</b>\n\n"
                f"👤 Ism: {passenger.full_name}\n"
                f"📱 Telefon: {passenger.phone}\n\n"
                f"Qo'ng'iroq qilish uchun bosing: {passenger.phone}",
                parse_mode="HTML"
            )
        else:
            await callback.message.answer("❌ Telefon raqam topilmadi")


@router.callback_query(F.data.regexp(r"driver_order:\d+:back"))
async def driver_order_back(callback: CallbackQuery, session: AsyncSession):
    """Orqaga qaytish"""
    await callback.answer()
    await callback.message.delete()


# ==================== DRIVER SETTINGS CALLBACKS ====================

@router.callback_query(F.data == "driver_settings:phone")
async def driver_settings_phone(callback: CallbackQuery):
    """Telefon o'zgartirish"""
    await callback.answer()
    await callback.message.edit_text(
        "📱 <b>Telefon raqamni o'zgartirish</b>\n\n"
        "⚠️ Telefon raqamni o'zgartirish uchun admin bilan bog'laning:\n"
        "@ManzildenManzilge_Support",
        parse_mode="HTML"
    )


@router.callback_query(F.data == "driver_settings:car")
async def driver_settings_car(callback: CallbackQuery, session: AsyncSession):
    """Mashina ma'lumotlarini ko'rish"""
    await callback.answer()
    
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == callback.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if driver:
        await callback.message.edit_text(
            f"🚗 <b>Mashina ma'lumotlari</b>\n\n"
            f"📌 Rusumi: {driver.car_brand}\n"
            f"📌 Modeli: {driver.car_model}\n"
            f"📅 Yili: {driver.car_year}\n"
            f"🎨 Rangi: {driver.car_color}\n"
            f"🔢 Raqami: {driver.car_number}\n\n"
            "⚠️ O'zgartirish uchun admin bilan bog'laning:\n"
            "@ManzildenManzilge_Support",
            parse_mode="HTML"
        )


@router.callback_query(F.data == "driver_settings:notifications")
async def driver_settings_notifications(callback: CallbackQuery):
    """Bildirishnomalar sozlamalari"""
    await callback.answer()
    await callback.message.edit_text(
        "🔔 <b>Bildirishnomalar</b>\n\n"
        "✅ Yangi buyurtmalar - Yoqilgan\n"
        "✅ Yo'lovchi xabarlari - Yoqilgan\n"
        "✅ Tizim yangilanishlari - Yoqilgan\n\n"
        "⚠️ Bu sozlamalar avtomatik yoqilgan",
        parse_mode="HTML"
    )


# ==================== STATS CALLBACKS ====================

@router.callback_query(F.data.startswith("stats:"))
async def handle_stats_period(callback: CallbackQuery, session: AsyncSession):
    """Statistika davri bo'yicha"""
    await callback.answer()
    
    period = callback.data.split(":")[1]
    
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == callback.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        return
    
    from datetime import datetime, timedelta
    from sqlalchemy import and_, func
    
    now = datetime.utcnow()
    
    if period == "today":
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        period_name = "Bugun"
    elif period == "week":
        start_date = now - timedelta(days=7)
        period_name = "Oxirgi 7 kun"
    elif period == "month":
        start_date = now - timedelta(days=30)
        period_name = "Oxirgi 30 kun"
    else:
        start_date = None
        period_name = "Barcha vaqt"
    
    # Buyurtmalarni olish
    if start_date:
        orders_query = select(Order).where(
            and_(
                Order.driver_id == driver.id,
                Order.status == OrderStatus.COMPLETED,
                Order.completed_at >= start_date
            )
        )
    else:
        orders_query = select(Order).where(
            and_(
                Order.driver_id == driver.id,
                Order.status == OrderStatus.COMPLETED
            )
        )
    
    orders_result = await session.execute(orders_query)
    orders = orders_result.scalars().all()
    
    total_earned = sum(o.final_price or o.estimated_price for o in orders)
    total_distance = sum(o.distance_km for o in orders)
    
    await callback.message.edit_text(
        f"📊 <b>Statistika: {period_name}</b>\n\n"
        f"🚕 Sayohatlar: {len(orders)}\n"
        f"📏 Bosib o'tilgan: {total_distance:.1f} km\n"
        f"💰 Daromad: {format_price(total_earned, driver.language)}\n\n"
        f"⭐ Reyting: {driver.rating:.1f}",
        parse_mode="HTML"
    )

