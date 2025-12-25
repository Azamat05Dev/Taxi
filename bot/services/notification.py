"""
Bildirishnomalar xizmati
"""
from typing import Optional, List
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
from loguru import logger

from bot.database.models import User, Driver, Order
from bot.keyboards.passenger import get_order_actions_keyboard
from bot.keyboards.driver import get_order_accept_keyboard, get_order_progress_keyboard
from bot.services.pricing import format_price


class NotificationService:
    """Bildirishnomalar xizmati"""
    
    def __init__(self, bot: Bot):
        self.bot = bot
    
    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: Optional[InlineKeyboardMarkup] = None,
        parse_mode: str = "HTML"
    ) -> bool:
        """
        Xabar yuborish
        
        Returns:
            True agar muvaffaqiyatli bo'lsa
        """
        try:
            await self.bot.send_message(
                chat_id=chat_id,
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
            return True
        except TelegramForbiddenError:
            logger.warning(f"User {chat_id} blocked the bot")
            return False
        except TelegramBadRequest as e:
            logger.error(f"Bad request: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return False
    
    async def send_location(
        self,
        chat_id: int,
        latitude: float,
        longitude: float
    ) -> bool:
        """Joylashuvni yuborish"""
        try:
            await self.bot.send_location(
                chat_id=chat_id,
                latitude=latitude,
                longitude=longitude
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send location: {e}")
            return False
    
    # ==================== YO'LOVCHI BILDIRISHNOMALAR ====================
    
    async def notify_passenger_driver_found(
        self,
        passenger: User,
        driver: Driver,
        order: Order,
        eta_minutes: int
    ) -> bool:
        """Yo'lovchiga haydovchi topilganligi haqida xabar"""
        texts = {
            "uz": (
                "✅ <b>Haydovchi topildi!</b>\n\n"
                "👤 {driver_name}\n"
                "🚗 {car_info}\n"
                "⭐ Reyting: {rating}\n"
                "⏱️ Taxminiy yetib kelish: {eta} daqiqa\n\n"
                "📞 Haydovchi bilan bog'lanishingiz mumkin"
            ),
            "ru": (
                "✅ <b>Водитель найден!</b>\n\n"
                "👤 {driver_name}\n"
                "🚗 {car_info}\n"
                "⭐ Рейтинг: {rating}\n"
                "⏱️ Примерное время прибытия: {eta} мин\n\n"
                "📞 Вы можете связаться с водителем"
            ),
            "kaa": (
                "✅ <b>Haydawshı tabıldı!</b>\n\n"
                "👤 {driver_name}\n"
                "🚗 {car_info}\n"
                "⭐ Reyting: {rating}\n"
                "⏱️ Táxminiy jetip keliw: {eta} minut\n\n"
                "📞 Haydawshı menen baylanısıwıńız múmkin"
            )
        }
        
        lang = passenger.language
        text = texts.get(lang, texts["uz"]).format(
            driver_name=driver.full_name,
            car_info=driver.car_info,
            rating=f"{driver.rating:.1f}",
            eta=eta_minutes
        )
        
        keyboard = get_order_actions_keyboard(order.id, lang)
        
        return await self.send_message(
            chat_id=passenger.telegram_id,
            text=text,
            reply_markup=keyboard
        )
    
    async def notify_passenger_driver_arrived(
        self,
        passenger: User,
        driver: Driver,
        order: Order
    ) -> bool:
        """Yo'lovchiga haydovchi yetib kelganligi haqida xabar"""
        texts = {
            "uz": (
                "📍 <b>Haydovchi yetib keldi!</b>\n\n"
                "🚗 {car_info}\n"
                "📍 Haydovchi sizni kutmoqda"
            ),
            "ru": (
                "📍 <b>Водитель прибыл!</b>\n\n"
                "🚗 {car_info}\n"
                "📍 Водитель ожидает вас"
            ),
            "kaa": (
                "📍 <b>Haydawshı jetip keldi!</b>\n\n"
                "🚗 {car_info}\n"
                "📍 Haydawshı sizdi kútpekte"
            )
        }
        
        lang = passenger.language
        text = texts.get(lang, texts["uz"]).format(car_info=driver.car_info)
        
        keyboard = get_order_actions_keyboard(order.id, lang)
        
        return await self.send_message(
            chat_id=passenger.telegram_id,
            text=text,
            reply_markup=keyboard
        )
    
    async def notify_passenger_trip_started(
        self,
        passenger: User,
        order: Order
    ) -> bool:
        """Sayohat boshlandi"""
        texts = {
            "uz": "▶️ <b>Sayohat boshlandi!</b>\n\nYaxshi yo'l! 🚕",
            "ru": "▶️ <b>Поездка началась!</b>\n\nСчастливого пути! 🚕",
            "kaa": "▶️ <b>Sapar baslandı!</b>\n\nJaqsı jol! 🚕"
        }
        
        return await self.send_message(
            chat_id=passenger.telegram_id,
            text=texts.get(passenger.language, texts["uz"])
        )
    
    async def notify_passenger_trip_completed(
        self,
        passenger: User,
        order: Order
    ) -> bool:
        """Sayohat tugadi"""
        texts = {
            "uz": (
                "✅ <b>Sayohat tugadi!</b>\n\n"
                "📏 Masofa: {distance:.1f} km\n"
                "💰 Narx: {price}\n\n"
                "Rahmat! Haydovchiga baho bering ⭐"
            ),
            "ru": (
                "✅ <b>Поездка завершена!</b>\n\n"
                "📏 Расстояние: {distance:.1f} км\n"
                "💰 Стоимость: {price}\n\n"
                "Спасибо! Оцените водителя ⭐"
            ),
            "kaa": (
                "✅ <b>Sapar tamamlandı!</b>\n\n"
                "📏 Uzaqlıq: {distance:.1f} km\n"
                "💰 Bahası: {price}\n\n"
                "Raxmet! Haydawshıǵa baha beriń ⭐"
            )
        }
        
        lang = passenger.language
        text = texts.get(lang, texts["uz"]).format(
            distance=order.distance_km,
            price=format_price(order.final_price or order.estimated_price, lang)
        )
        
        from bot.keyboards.passenger import get_rating_keyboard
        
        return await self.send_message(
            chat_id=passenger.telegram_id,
            text=text,
            reply_markup=get_rating_keyboard()
        )
    
    # ==================== HAYDOVCHI BILDIRISHNOMALAR ====================
    
    async def notify_driver_new_order(
        self,
        driver: Driver,
        order: Order,
        passenger: User,
        distance_to_pickup: float
    ) -> bool:
        """Haydovchiga yangi buyurtma haqida xabar"""
        texts = {
            "uz": (
                "🆕 <b>Yangi buyurtma!</b>\n\n"
                "👤 Yo'lovchi: {passenger_name}\n"
                "⭐ Reyting: {rating}\n\n"
                "📍 <b>Qayerdan:</b> {pickup}\n"
                "🎯 <b>Qayerga:</b> {destination}\n\n"
                "📏 Sizgacha: {distance:.1f} km\n"
                "💰 Narx: {price}"
            ),
            "ru": (
                "🆕 <b>Новый заказ!</b>\n\n"
                "👤 Пассажир: {passenger_name}\n"
                "⭐ Рейтинг: {rating}\n\n"
                "📍 <b>Откуда:</b> {pickup}\n"
                "🎯 <b>Куда:</b> {destination}\n\n"
                "📏 До вас: {distance:.1f} км\n"
                "💰 Стоимость: {price}"
            ),
            "kaa": (
                "🆕 <b>Jańa buyırtpa!</b>\n\n"
                "👤 Jolawshı: {passenger_name}\n"
                "⭐ Reyting: {rating}\n\n"
                "📍 <b>Qaydan:</b> {pickup}\n"
                "🎯 <b>Qayerge:</b> {destination}\n\n"
                "📏 Sizge shekem: {distance:.1f} km\n"
                "💰 Bahası: {price}"
            )
        }
        
        lang = driver.language
        text = texts.get(lang, texts["uz"]).format(
            passenger_name=passenger.full_name,
            rating=f"{passenger.rating:.1f}",
            pickup=order.pickup_address[:50],
            destination=order.destination_address[:50],
            distance=distance_to_pickup,
            price=format_price(order.estimated_price, lang)
        )
        
        keyboard = get_order_accept_keyboard(order.id, lang)
        
        success = await self.send_message(
            chat_id=driver.telegram_id,
            text=text,
            reply_markup=keyboard
        )
        
        # Joylashuvni ham yuborish
        if success:
            await self.send_location(
                chat_id=driver.telegram_id,
                latitude=order.pickup_lat,
                longitude=order.pickup_lon
            )
        
        return success
    
    async def notify_driver_order_cancelled(
        self,
        driver: Driver,
        order: Order,
        reason: Optional[str] = None
    ) -> bool:
        """Haydovchiga buyurtma bekor qilinganligi haqida xabar"""
        texts = {
            "uz": "❌ <b>Buyurtma bekor qilindi</b>\n\n{reason}",
            "ru": "❌ <b>Заказ отменён</b>\n\n{reason}",
            "kaa": "❌ <b>Buyırtpa biykar etildi</b>\n\n{reason}"
        }
        
        reason_text = reason or ""
        text = texts.get(driver.language, texts["uz"]).format(reason=reason_text)
        
        return await self.send_message(
            chat_id=driver.telegram_id,
            text=text
        )
    
    # ==================== ADMIN BILDIRISHNOMALAR ====================
    
    async def notify_admins_new_driver(
        self,
        admin_ids: List[int],
        driver: Driver
    ) -> None:
        """Adminlarga yangi haydovchi haqida xabar"""
        text = (
            "🆕 <b>Yangi haydovchi ro'yxatdan o'tdi!</b>\n\n"
            f"👤 Ism: {driver.full_name}\n"
            f"📞 Telefon: {driver.phone}\n"
            f"🚗 Mashina: {driver.car_info}\n\n"
            "Hujjatlarni tekshiring va tasdiqlang."
        )
        
        from bot.keyboards.admin import get_driver_approval_keyboard
        keyboard = get_driver_approval_keyboard(driver.id)
        
        for admin_id in admin_ids:
            await self.send_message(
                chat_id=admin_id,
                text=text,
                reply_markup=keyboard
            )
    
    async def broadcast(
        self,
        user_ids: List[int],
        text: str,
        reply_markup: Optional[InlineKeyboardMarkup] = None
    ) -> dict:
        """
        Ko'plab foydalanuvchilarga xabar yuborish
        
        Returns:
            {"success": int, "failed": int}
        """
        success = 0
        failed = 0
        
        for user_id in user_ids:
            result = await self.send_message(
                chat_id=user_id,
                text=text,
                reply_markup=reply_markup
            )
            if result:
                success += 1
            else:
                failed += 1
        
        return {"success": success, "failed": failed}
