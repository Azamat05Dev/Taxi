"""
Buyurtma berish handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, Location
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from bot.database.models import User, Order, Driver
from bot.database.models.order import OrderStatus, PaymentMethod
from bot.states.passenger import OrderState
from bot.keyboards.passenger import (
    get_main_menu_keyboard,
    get_location_keyboard,
    get_cancel_keyboard,
    get_car_class_keyboard,
    get_payment_method_keyboard,
    get_confirm_order_keyboard,
    get_order_actions_keyboard
)
from bot.services.geo import geo_service
from bot.services.pricing import PricingService, calculate_price, format_price
from bot.services.matching import MatchingService
from bot.utils.i18n import t
from bot.utils.helpers import truncate_address
from bot.config import CAR_CLASSES


router = Router(name="order")


@router.message(F.text.in_(["🚕 Taxi chaqirish", "🚕 Вызвать такси", "🚕 Taxi shaqırıw"]))
async def start_order(message: Message, state: FSMContext, session: AsyncSession):
    """Buyurtma berish"""
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Iltimos, avval /start buyrug'ini yuboring")
        return
    
    language = user.language
    await state.update_data(user_id=user.id, language=language)
    
    await message.answer(
        t("order.enter_pickup", language),
        reply_markup=get_location_keyboard(language)
    )
    await state.set_state(OrderState.pickup_location)


@router.message(OrderState.pickup_location, F.location)
async def process_pickup_location(message: Message, state: FSMContext, session: AsyncSession):
    """Joylashuvni GPS orqali qabul qilish"""
    data = await state.get_data()
    language = data.get("language", "uz")
    
    lat = message.location.latitude
    lon = message.location.longitude
    
    address_info = await geo_service.reverse_geocode(lat, lon, language)
    address = geo_service.format_address_short(address_info) if address_info else "Joriy joylashuv"
    
    await state.update_data(pickup_lat=lat, pickup_lon=lon, pickup_address=address)
    
    await message.answer(
        f"📍 <b>Qayerdan:</b> {address}\n\n" + t("order.enter_destination", language),
        reply_markup=get_cancel_keyboard(language),
        parse_mode="HTML"
    )
    await state.set_state(OrderState.destination_location)


@router.message(OrderState.pickup_location)
async def process_pickup_text(message: Message, state: FSMContext):
    """Manzilni matn orqali qabul qilish"""
    data = await state.get_data()
    language = data.get("language", "uz")
    
    if message.text in ["⬅️ Orqaga", "⬅️ Назад", "⬅️ Artqa"]:
        await state.clear()
        await message.answer(t("order.order_cancelled", language), reply_markup=get_main_menu_keyboard(language))
        return
    
    point = await geo_service.geocode(message.text + ", Nukus", language)
    lat, lon = (point.lat, point.lon) if point else (42.4619, 59.6166)
    
    await state.update_data(pickup_lat=lat, pickup_lon=lon, pickup_address=message.text)
    
    await message.answer(
        f"📍 <b>Qayerdan:</b> {message.text}\n\n" + t("order.enter_destination", language),
        reply_markup=get_cancel_keyboard(language),
        parse_mode="HTML"
    )
    await state.set_state(OrderState.destination_location)


@router.message(OrderState.destination_location, F.location)
async def process_destination_location(message: Message, state: FSMContext):
    """Manzilni GPS orqali qabul qilish"""
    data = await state.get_data()
    language = data.get("language", "uz")
    
    lat = message.location.latitude
    lon = message.location.longitude
    
    address_info = await geo_service.reverse_geocode(lat, lon, language)
    address = geo_service.format_address_short(address_info) if address_info else "Belgilangan manzil"
    
    distance = geo_service.calculate_distance_simple(
        data.get("pickup_lat"), data.get("pickup_lon"), lat, lon
    )
    
    await state.update_data(destination_lat=lat, destination_lon=lon, destination_address=address, distance_km=max(distance, 1))
    
    await message.answer(
        f"🎯 <b>Qayerga:</b> {address}\n📏 <b>Masofa:</b> {distance:.1f} km\n\n" + t("order.select_car_class", language),
        reply_markup=get_car_class_keyboard(language),
        parse_mode="HTML"
    )
    await state.set_state(OrderState.car_class)


@router.message(OrderState.destination_location)
async def process_destination_text(message: Message, state: FSMContext):
    """Manzilni matn orqali qabul qilish"""
    data = await state.get_data()
    language = data.get("language", "uz")
    
    if message.text in ["❌ Bekor qilish", "❌ Отмена", "❌ Biykar etiw"]:
        await state.clear()
        await message.answer(t("order.order_cancelled", language), reply_markup=get_main_menu_keyboard(language))
        return
    
    point = await geo_service.geocode(message.text + ", Nukus", language)
    lat, lon = (point.lat, point.lon) if point else (42.4650, 59.6050)
    
    distance = max(geo_service.calculate_distance_simple(data.get("pickup_lat"), data.get("pickup_lon"), lat, lon), 1.0)
    
    await state.update_data(destination_lat=lat, destination_lon=lon, destination_address=message.text, distance_km=distance)
    
    await message.answer(
        f"🎯 <b>Qayerga:</b> {message.text}\n📏 <b>Masofa:</b> {distance:.1f} km\n\n" + t("order.select_car_class", language),
        reply_markup=get_car_class_keyboard(language),
        parse_mode="HTML"
    )
    await state.set_state(OrderState.car_class)


@router.callback_query(OrderState.car_class, F.data.startswith("car_class:"))
async def process_car_class(callback: CallbackQuery, state: FSMContext):
    """Mashina sinfini tanlash"""
    await callback.answer()
    
    car_class = callback.data.split(":")[1]
    data = await state.get_data()
    language = data.get("language", "uz")
    distance = data.get("distance_km", 1)
    
    price_breakdown = calculate_price(distance, car_class)
    
    await state.update_data(car_class=car_class, estimated_price=price_breakdown.total)
    
    await callback.message.edit_text(
        f"🚗 <b>{CAR_CLASSES[car_class]['name']}</b>\n\n" +
        PricingService.get_price_message(price_breakdown, distance, language) + "\n\n" +
        t("order.select_payment", language),
        reply_markup=get_payment_method_keyboard(language),
        parse_mode="HTML"
    )
    await state.set_state(OrderState.payment_method)


@router.callback_query(OrderState.payment_method, F.data.startswith("payment:"))
async def process_payment_method(callback: CallbackQuery, state: FSMContext):
    """To'lov usulini tanlash"""
    await callback.answer()
    
    payment = callback.data.split(":")[1]
    data = await state.get_data()
    language = data.get("language", "uz")
    
    await state.update_data(payment_method=payment)
    
    car_class = data.get("car_class", "economy")
    price = data.get("estimated_price", 0)
    payment_names = {"cash": "💵 Naqd", "click": "💳 Click", "payme": "💳 Payme", "bonus": "🎁 Bonus"}
    
    text = t("order.confirm_order", language).format(
        pickup=truncate_address(data.get("pickup_address", ""), 40),
        destination=truncate_address(data.get("destination_address", ""), 40),
        car_class=CAR_CLASSES[car_class]["name"],
        price=format_price(price, language)
    ) + f"\n💳 <b>To'lov:</b> {payment_names.get(payment, payment)}"
    
    await callback.message.edit_text(text, reply_markup=get_confirm_order_keyboard(language), parse_mode="HTML")
    await state.set_state(OrderState.confirm)


@router.callback_query(OrderState.confirm, F.data == "order:confirm")
async def confirm_order(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Buyurtmani tasdiqlash"""
    print("🚀 DEBUG: confirm_order BOSHLANDI!")
    
    await callback.answer("✅ Buyurtma qabul qilindi!")
    
    data = await state.get_data()
    language = data.get("language", "uz")
    
    print(f"📋 DEBUG: state data = {data}")
    
    result = await session.execute(select(User).where(User.id == data.get("user_id")))
    user = result.scalar_one_or_none()
    
    if not user:
        print("❌ DEBUG: User topilmadi!")
        await callback.message.edit_text("❌ Xatolik yuz berdi")
        return
    
    print(f"✅ DEBUG: User topildi: {user.full_name}")
    
    order = Order(
        passenger_id=user.id,
        pickup_address=data.get("pickup_address", ""),
        pickup_lat=data.get("pickup_lat", 0),
        pickup_lon=data.get("pickup_lon", 0),
        destination_address=data.get("destination_address", ""),
        destination_lat=data.get("destination_lat", 0),
        destination_lon=data.get("destination_lon", 0),
        distance_km=data.get("distance_km", 0),
        estimated_price=data.get("estimated_price", 0),
        car_class=data.get("car_class", "economy"),
        payment_method=data.get("payment_method", "cash"),
        status=OrderStatus.SEARCHING
    )
    
    session.add(order)
    await session.commit()
    await session.refresh(order)
    
    print(f"📦 DEBUG: Order yaratildi #{order.id}")
    
    await callback.message.edit_text(t("order.searching_driver", language), parse_mode="HTML")
    
    # Yaqin haydovchilarni topish
    print("🔍 DEBUG: MatchingService.find_nearby_drivers chaqirilmoqda...")
    nearby_drivers = await MatchingService.find_nearby_drivers(
        session=session, pickup_lat=order.pickup_lat, pickup_lon=order.pickup_lon, car_class=order.car_class
    )
    
    if nearby_drivers:
        # HAYDOVCHILARGA XABAR YUBORISH (avtomatik tayinlamasdan)
        from bot.keyboards.driver import get_order_accept_keyboard
        
        notified_count = 0
        for driver_match in nearby_drivers[:5]:  # Eng yaqin 5 ta haydovchiga
            driver = driver_match.driver
            try:
                order_text = (
                    f"🆕 <b>Yangi buyurtma!</b>\n\n"
                    f"📍 <b>Qayerdan:</b> {order.pickup_address}\n"
                    f"🎯 <b>Qayerga:</b> {order.destination_address}\n\n"
                    f"📏 Masofa: {order.distance_km:.1f} km\n"
                    f"💰 Narx: {format_price(order.estimated_price, driver.language)}\n"
                    f"🚗 Sinf: {order.car_class}\n\n"
                    f"📍 Sizgacha: {driver_match.distance_km:.1f} km\n"
                    f"⏱️ Yetib borish: ~{driver_match.estimated_arrival_min} daqiqa"
                )
                
                await callback.bot.send_message(
                    driver.telegram_id,
                    order_text,
                    reply_markup=get_order_accept_keyboard(order.id, driver.language),
                    parse_mode="HTML"
                )
                notified_count += 1
            except Exception as e:
                print(f"Driver notification error: {e}")
                continue
        
        if notified_count > 0:
            # Yo'lovchiga kutish xabari
            await callback.message.edit_text(
                f"🔍 <b>Haydovchi qidirilmoqda...</b>\n\n"
                f"📋 Buyurtma #{order.id}\n"
                f"👥 {notified_count} ta haydovchiga xabar yuborildi\n\n"
                f"⏳ Iltimos, kuting...",
                reply_markup=get_order_actions_keyboard(order.id, language),
                parse_mode="HTML"
            )
        else:
            order.status = OrderStatus.PENDING
            await session.commit()
            await callback.message.edit_text(
                t("order.driver_not_found", language), 
                reply_markup=get_main_menu_keyboard(language), 
                parse_mode="HTML"
            )
    else:
        order.status = OrderStatus.PENDING
        await session.commit()
        await callback.message.edit_text(
            t("order.driver_not_found", language), 
            reply_markup=get_main_menu_keyboard(language), 
            parse_mode="HTML"
        )
    
    await state.clear()


@router.callback_query(OrderState.confirm, F.data == "order:cancel")
async def cancel_order_confirm(callback: CallbackQuery, state: FSMContext):
    """Buyurtmani bekor qilish"""
    await callback.answer()
    data = await state.get_data()
    language = data.get("language", "uz")
    await state.clear()
    
    await callback.message.edit_text(t("order.order_cancelled", language), parse_mode="HTML")
    await callback.message.answer("🚕 Asosiy menyu", reply_markup=get_main_menu_keyboard(language))
