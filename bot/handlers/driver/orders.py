"""
Haydovchi buyurtmalar handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, Location
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime

from bot.database.models import Driver, Order, User
from bot.database.models.driver import DriverStatus
from bot.database.models.order import OrderStatus
from bot.keyboards.driver import (
    get_driver_main_menu, 
    get_order_progress_keyboard,
    get_stats_period_keyboard
)
from bot.services.geo import geo_service
from bot.services.pricing import format_price


router = Router(name="driver_orders")


@router.message(F.text.in_(["🟢 Onlayn", "🟢 Онлайн"]))
async def go_online(message: Message, session: AsyncSession):
    """Onlayn rejimga o'tish"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        await message.answer("❌ Siz haydovchi sifatida ro'yxatdan o'tmagansiz")
        return
    
    if driver.status != DriverStatus.APPROVED:
        await message.answer("⏳ Sizning arizangiz hali tasdiqlanmagan")
        return
    
    driver.is_online = True
    await session.commit()
    
    await message.answer(
        "🟢 <b>Siz onlaynsiz!</b>\n\n"
        "Yangi buyurtmalar kelganda xabar beramiz.",
        reply_markup=get_driver_main_menu(driver.language, True),
        parse_mode="HTML"
    )


@router.message(F.text.in_(["🔴 Oflayn", "🔴 Оффлайн"]))
async def go_offline(message: Message, session: AsyncSession):
    """Oflayn rejimga o'tish"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        return
    
    driver.is_online = False
    await session.commit()
    
    await message.answer(
        "🔴 <b>Siz oflaynsiz</b>\n\n"
        "Buyurtmalar qabul qilinmaydi.",
        reply_markup=get_driver_main_menu(driver.language, False),
        parse_mode="HTML"
    )


@router.message(F.text.in_(["📋 Buyurtmalar", "📋 Заказы", "📋 Buyırtpalar"]))
async def show_orders(message: Message, session: AsyncSession):
    """Mavjud buyurtmalarni ko'rsatish"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        return
    
    # Joriy buyurtma
    current_order = await session.execute(
        select(Order).where(
            and_(
                Order.driver_id == driver.id,
                Order.status.in_([OrderStatus.ACCEPTED, OrderStatus.DRIVER_ARRIVED, OrderStatus.IN_PROGRESS])
            )
        )
    )
    order = current_order.scalar_one_or_none()
    
    if order:
        passenger = await session.execute(select(User).where(User.id == order.passenger_id))
        passenger = passenger.scalar_one_or_none()
        
        status_text = {
            OrderStatus.ACCEPTED: "🚗 Yo'lovchiga borish",
            OrderStatus.DRIVER_ARRIVED: "⏳ Yo'lovchini kutish",
            OrderStatus.IN_PROGRESS: "🛣️ Sayohatda"
        }
        
        await message.answer(
            f"📋 <b>Joriy buyurtma</b>\n\n"
            f"👤 Yo'lovchi: {passenger.full_name if passenger else 'Noma`lum'}\n"
            f"📞 Telefon: {passenger.phone if passenger else '-'}\n\n"
            f"📍 <b>Qayerdan:</b> {order.pickup_address[:50]}\n"
            f"🎯 <b>Qayerga:</b> {order.destination_address[:50]}\n\n"
            f"💰 Narx: {format_price(order.estimated_price, driver.language)}\n"
            f"📊 Holat: {status_text.get(order.status, '...')}",
            reply_markup=get_order_progress_keyboard(order.id, order.status.value, driver.language),
            parse_mode="HTML"
        )
    else:
        # Kutilayotgan buyurtmalar
        pending_orders = await session.execute(
            select(Order).where(Order.status == OrderStatus.SEARCHING).limit(5)
        )
        orders = pending_orders.scalars().all()
        
        if orders:
            text = "📋 <b>Mavjud buyurtmalar:</b>\n\n"
            for o in orders:
                distance = geo_service.calculate_distance_simple(
                    driver.current_lat or 42.46, driver.current_lon or 59.60,
                    o.pickup_lat, o.pickup_lon
                )
                text += (
                    f"📍 {o.pickup_address[:30]}...\n"
                    f"🎯 {o.destination_address[:30]}...\n"
                    f"📏 Sizgacha: {distance:.1f} km | 💰 {format_price(o.estimated_price, 'uz')}\n\n"
                )
            await message.answer(text, parse_mode="HTML")
        else:
            await message.answer("📋 Hozircha buyurtmalar yo'q")


@router.message(F.text.in_(["📊 Statistika", "📊 Статистика"]))
async def show_stats(message: Message, session: AsyncSession):
    """Statistikani ko'rsatish"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        return
    
    # Bugungi buyurtmalar
    today_orders = await session.execute(
        select(Order).where(
            and_(
                Order.driver_id == driver.id,
                Order.status == OrderStatus.COMPLETED
            )
        )
    )
    orders = today_orders.scalars().all()
    
    total_earned = sum(o.final_price or o.estimated_price for o in orders)
    
    await message.answer(
        f"📊 <b>Sizning statistikangiz</b>\n\n"
        f"🚕 Jami sayohatlar: {driver.total_trips}\n"
        f"💰 Jami daromad: {format_price(driver.total_earned, driver.language)}\n"
        f"⭐ Reyting: {driver.rating:.1f}\n\n"
        f"📅 <b>Bugun:</b>\n"
        f"🚕 Sayohatlar: {len(orders)}\n"
        f"💰 Daromad: {format_price(total_earned, driver.language)}",
        reply_markup=get_stats_period_keyboard(driver.language),
        parse_mode="HTML"
    )


@router.message(F.text.in_(["💰 Balans", "💰 Баланс"]))
async def show_balance(message: Message, session: AsyncSession):
    """Balansni ko'rsatish"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if not driver:
        return
    
    await message.answer(
        f"💰 <b>Sizning balansingiz</b>\n\n"
        f"💵 Balans: {format_price(driver.balance, driver.language)}\n"
        f"📊 Komissiya: {driver.commission_rate}%\n\n"
        f"💳 Pul yechish uchun admin bilan bog'laning:\n"
        f"@ManzildenManzilge_Support",
        parse_mode="HTML"
    )


@router.message(F.location)
async def update_driver_location(message: Message, session: AsyncSession):
    """Haydovchi joylashuvini yangilash"""
    result = await session.execute(
        select(Driver).where(Driver.telegram_id == message.from_user.id)
    )
    driver = result.scalar_one_or_none()
    
    if driver and driver.is_online:
        driver.current_lat = message.location.latitude
        driver.current_lon = message.location.longitude
        driver.last_location_update = datetime.utcnow().isoformat()
        await session.commit()


@router.callback_query(F.data.regexp(r"driver_order:\d+:accept"))
async def accept_order(callback: CallbackQuery, session: AsyncSession):
    """Buyurtmani qabul qilish"""
    await callback.answer("✅ Qabul qilindi!")
    
    order_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Driver).where(Driver.telegram_id == callback.from_user.id))
    driver = result.scalar_one_or_none()
    
    order_result = await session.execute(select(Order).where(Order.id == order_id))
    order = order_result.scalar_one_or_none()
    
    if order and order.status == OrderStatus.SEARCHING and driver:
        order.driver_id = driver.id
        order.status = OrderStatus.ACCEPTED
        order.accepted_at = datetime.utcnow()
        driver.is_busy = True
        await session.commit()
        
        passenger = await session.execute(select(User).where(User.id == order.passenger_id))
        passenger = passenger.scalar_one_or_none()
        
        await callback.message.edit_text(
            f"✅ <b>Buyurtma qabul qilindi!</b>\n\n"
            f"👤 Yo'lovchi: {passenger.full_name if passenger else '-'}\n"
            f"📞 Telefon: {passenger.phone if passenger else '-'}\n\n"
            f"📍 <b>Manzil:</b> {order.pickup_address}",
            reply_markup=get_order_progress_keyboard(order.id, "accepted", driver.language),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text("❌ Buyurtma allaqachon olingan")


@router.callback_query(F.data.regexp(r"driver_order:\d+:arrived"))
async def driver_arrived(callback: CallbackQuery, session: AsyncSession):
    """Haydovchi yetib keldi"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if order:
        order.status = OrderStatus.DRIVER_ARRIVED
        order.driver_arrived_at = datetime.utcnow()
        await session.commit()
        
        driver_result = await session.execute(select(Driver).where(Driver.id == order.driver_id))
        driver = driver_result.scalar_one_or_none()
        
        await callback.message.edit_text(
            f"📍 <b>Siz yetib keldingiz!</b>\n\n"
            f"Yo'lovchini kuting...\n"
            f"📍 Manzil: {order.pickup_address}",
            reply_markup=get_order_progress_keyboard(order.id, "arrived", driver.language if driver else "uz"),
            parse_mode="HTML"
        )


@router.callback_query(F.data.regexp(r"driver_order:\d+:start"))
async def start_trip(callback: CallbackQuery, session: AsyncSession):
    """Sayohatni boshlash"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if order:
        order.status = OrderStatus.IN_PROGRESS
        order.started_at = datetime.utcnow()
        await session.commit()
        
        driver_result = await session.execute(select(Driver).where(Driver.id == order.driver_id))
        driver = driver_result.scalar_one_or_none()
        
        await callback.message.edit_text(
            f"▶️ <b>Sayohat boshlandi!</b>\n\n"
            f"🎯 Manzil: {order.destination_address}\n"
            f"📏 Masofa: {order.distance_km:.1f} km\n"
            f"💰 Narx: {format_price(order.estimated_price, 'uz')}",
            reply_markup=get_order_progress_keyboard(order.id, "in_progress", driver.language if driver else "uz"),
            parse_mode="HTML"
        )


@router.callback_query(F.data.regexp(r"driver_order:\d+:complete"))
async def complete_trip(callback: CallbackQuery, session: AsyncSession):
    """Sayohatni yakunlash"""
    await callback.answer("✅ Sayohat yakunlandi!")
    
    order_id = int(callback.data.split(":")[1])
    
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if order:
        order.status = OrderStatus.COMPLETED
        order.completed_at = datetime.utcnow()
        order.final_price = order.estimated_price
        order.is_paid = True
        
        driver_result = await session.execute(select(Driver).where(Driver.id == order.driver_id))
        driver = driver_result.scalar_one_or_none()
        
        if driver:
            driver.is_busy = False
            driver.total_trips += 1
            earnings = int(order.final_price * (100 - driver.commission_rate) / 100)
            driver.total_earned += earnings
            driver.balance += earnings
        
        await session.commit()
        
        await callback.message.edit_text(
            f"✅ <b>Sayohat yakunlandi!</b>\n\n"
            f"💰 Summa: {format_price(order.final_price, 'uz')}\n"
            f"📊 Sizning ulushingiz: {format_price(earnings, 'uz')}\n\n"
            f"Keyingi buyurtmalarni kutamiz! 🚕",
            parse_mode="HTML"
        )
        
        await callback.message.answer(
            "🚕 Asosiy menyu",
            reply_markup=get_driver_main_menu(driver.language if driver else "uz", driver.is_online if driver else False)
        )
