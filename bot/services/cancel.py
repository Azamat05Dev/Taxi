"""
Bekor qilish xizmati - Barcha bekor qilish logikasi
"""
from dataclasses import dataclass
from typing import Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import User, Driver, Order
from bot.database.models.order import OrderStatus
from bot.config import settings


class CancelFeeType(Enum):
    """Bekor qilish to'lov turlari"""
    FREE = "free"                    # Bepul
    PARTIAL = "partial"              # Qisman to'lov (haydovchi uchun kompensatsiya)
    FULL = "full"                    # To'liq to'lov


@dataclass
class CancelResult:
    """Bekor qilish natijasi"""
    allowed: bool                    # Bekor qilish mumkinmi?
    fee_type: CancelFeeType          # To'lov turi
    fee_amount: int                  # To'lov miqdori (so'm)
    refund_amount: int               # Qaytariladigan summa
    driver_compensation: int         # Haydovchiga kompensatsiya
    message: str                     # Foydalanuvchiga xabar
    warning: Optional[str] = None    # Ogohlantirish


class CancelService:
    """Bekor qilish xizmati"""
    
    # Bekor qilish qoidalari (daqiqada)
    FREE_CANCEL_WINDOW = 2           # 2 daqiqa ichida bepul bekor qilish
    PARTIAL_FEE_PERCENT = 30         # Qisman to'lov (narxning 30%)
    MIN_CANCEL_FEE = 3000            # Minimal bekor qilish to'lovi
    
    @classmethod
    def can_passenger_cancel(
        cls, 
        order: Order,
        current_time: datetime = None
    ) -> CancelResult:
        """
        Yo'lovchi buyurtmani bekor qila oladimi?
        
        Qoidalar:
        1. PENDING/SEARCHING - bepul bekor qilish
        2. ACCEPTED - 2 daqiqa ichida bepul, keyin to'lov
        3. DRIVER_ARRIVED - to'lov bilan (haydovchi keldi)
        4. IN_PROGRESS - to'lov bilan + joriy masofa uchun
        5. COMPLETED/CANCELLED - bekor qilib bo'lmaydi
        """
        if current_time is None:
            current_time = datetime.utcnow()
        
        status = order.status
        
        # Yakunlangan yoki bekor qilingan
        if status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
            return CancelResult(
                allowed=False,
                fee_type=CancelFeeType.FREE,
                fee_amount=0,
                refund_amount=0,
                driver_compensation=0,
                message="❌ Bu buyurtmani bekor qilib bo'lmaydi"
            )
        
        # Haydovchi qidirilmoqda
        if status in [OrderStatus.PENDING, OrderStatus.SEARCHING]:
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.FREE,
                fee_amount=0,
                refund_amount=order.estimated_price if order.is_paid else 0,
                driver_compensation=0,
                message="✅ Buyurtma bepul bekor qilindi"
            )
        
        # Haydovchi qabul qildi
        if status == OrderStatus.ACCEPTED:
            if order.accepted_at:
                time_since_accept = (current_time - order.accepted_at).total_seconds() / 60
                
                if time_since_accept <= cls.FREE_CANCEL_WINDOW:
                    return CancelResult(
                        allowed=True,
                        fee_type=CancelFeeType.FREE,
                        fee_amount=0,
                        refund_amount=order.estimated_price if order.is_paid else 0,
                        driver_compensation=0,
                        message="✅ Buyurtma bepul bekor qilindi"
                    )
            
            # 2 daqiqadan keyin - qisman to'lov
            fee = max(int(order.estimated_price * 0.3), cls.MIN_CANCEL_FEE)
            refund = max(0, (order.estimated_price if order.is_paid else 0) - fee)
            
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.PARTIAL,
                fee_amount=fee,
                refund_amount=refund,
                driver_compensation=fee,
                message=f"⚠️ Bekor qilish uchun {fee:,} so'm to'lov olinadi",
                warning="Haydovchi allaqachon yo'lda. Bekor qilasizmi?"
            )
        
        # Haydovchi yetib keldi
        if status == OrderStatus.DRIVER_ARRIVED:
            fee = max(int(order.estimated_price * 0.5), cls.MIN_CANCEL_FEE * 2)
            refund = max(0, (order.estimated_price if order.is_paid else 0) - fee)
            
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.PARTIAL,
                fee_amount=fee,
                refund_amount=refund,
                driver_compensation=fee,
                message=f"⚠️ Haydovchi yetib keldi! Bekor qilish: {fee:,} so'm",
                warning="Haydovchi sizni kutmoqda. Bekor qilasizmi?"
            )
        
        # Sayohat boshlangan
        if status == OrderStatus.IN_PROGRESS:
            # Bosib o'tilgan masofa uchun to'lov
            fee = order.estimated_price  # To'liq to'lov
            
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.FULL,
                fee_amount=fee,
                refund_amount=0,
                driver_compensation=fee,
                message=f"⚠️ Sayohat boshlangan! To'liq to'lov: {fee:,} so'm",
                warning="Sayohat davom etmoqda. Bekor qilsangiz to'liq to'lov olinadi!"
            )
        
        return CancelResult(
            allowed=False,
            fee_type=CancelFeeType.FREE,
            fee_amount=0,
            refund_amount=0,
            driver_compensation=0,
            message="❌ Xatolik yuz berdi"
        )
    
    @classmethod
    def can_driver_cancel(
        cls, 
        order: Order,
        current_time: datetime = None
    ) -> CancelResult:
        """
        Haydovchi buyurtmani bekor qila oladimi?
        
        Qoidalar:
        1. ACCEPTED - bepul (yo'lovchiga yangi haydovchi qidiriladi)
        2. DRIVER_ARRIVED - ogohlantirish bilan
        3. IN_PROGRESS - faqat favqulodda holatda
        """
        if current_time is None:
            current_time = datetime.utcnow()
        
        status = order.status
        
        # Yakunlangan yoki bekor qilingan
        if status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED, 
                      OrderStatus.PENDING, OrderStatus.SEARCHING]:
            return CancelResult(
                allowed=False,
                fee_type=CancelFeeType.FREE,
                fee_amount=0,
                refund_amount=0,
                driver_compensation=0,
                message="❌ Bu buyurtmani bekor qilib bo'lmaydi"
            )
        
        # Qabul qilgan, lekin hali yo'lda
        if status == OrderStatus.ACCEPTED:
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.FREE,
                fee_amount=0,
                refund_amount=0,
                driver_compensation=0,
                message="✅ Buyurtma bekor qilindi. Yo'lovchiga yangi haydovchi qidiriladi.",
                warning="Bekor qilsangiz, reytingingiz tushishi mumkin!"
            )
        
        # Yetib kelgan
        if status == OrderStatus.DRIVER_ARRIVED:
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.FREE,
                fee_amount=0,
                refund_amount=0,
                driver_compensation=0,
                message="⚠️ Siz allaqachon yetib keldingiz!",
                warning="Bekor qilsangiz, reytingingiz SEZILARLI tushadi! Davom etasizmi?"
            )
        
        # Sayohat boshlangan
        if status == OrderStatus.IN_PROGRESS:
            return CancelResult(
                allowed=True,
                fee_type=CancelFeeType.FREE,
                fee_amount=0,
                refund_amount=order.estimated_price if order.is_paid else 0,
                driver_compensation=0,
                message="🚨 FAVQULODDA bekor qilish!",
                warning="Sayohat davom etmoqda! Faqat favqulodda holatlarda bekor qiling. Reytingingiz JIDDIY tushadi!"
            )
        
        return CancelResult(
            allowed=False,
            fee_type=CancelFeeType.FREE,
            fee_amount=0,
            refund_amount=0,
            driver_compensation=0,
            message="❌ Xatolik yuz berdi"
        )
    
    @classmethod
    async def process_cancellation(
        cls,
        session: AsyncSession,
        order: Order,
        cancelled_by: str,  # "passenger" or "driver"
        reason: str = None
    ) -> Tuple[bool, str]:
        """
        Bekor qilishni bajarish
        
        Returns:
            (success, message)
        """
        # Tekshirish
        if cancelled_by == "passenger":
            result = cls.can_passenger_cancel(order)
        else:
            result = cls.can_driver_cancel(order)
        
        if not result.allowed:
            return False, result.message
        
        # Buyurtmani yangilash
        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.utcnow()
        order.cancelled_by = cancelled_by
        order.cancel_reason = reason
        order.cancel_fee = result.fee_amount
        
        # Haydovchini bo'shatish
        if order.driver_id:
            driver_result = await session.execute(
                select(Driver).where(Driver.id == order.driver_id)
            )
            driver = driver_result.scalar_one_or_none()
            
            if driver:
                driver.is_busy = False
                
                # Kompensatsiya
                if result.driver_compensation > 0 and cancelled_by == "passenger":
                    driver.balance += result.driver_compensation
                
                # Reyting pasaytirish (haydovchi bekor qilganda)
                if cancelled_by == "driver":
                    if order.status == OrderStatus.IN_PROGRESS:
                        driver.rating = max(1.0, driver.rating - 0.5)
                    elif order.status == OrderStatus.DRIVER_ARRIVED:
                        driver.rating = max(1.0, driver.rating - 0.2)
                    else:
                        driver.rating = max(1.0, driver.rating - 0.1)
        
        # Yo'lovchi bonuslarini olish (agar to'langan bo'lsa va qaytarish kerak bo'lsa)
        if result.refund_amount > 0 and order.payment_method == "bonus":
            passenger_result = await session.execute(
                select(User).where(User.id == order.passenger_id)
            )
            passenger = passenger_result.scalar_one_or_none()
            if passenger:
                passenger.bonus_balance += result.refund_amount
        
        await session.commit()
        
        return True, result.message
    
    @classmethod
    def get_cancel_confirmation_text(
        cls,
        order: Order,
        is_driver: bool,
        language: str = "uz"
    ) -> Tuple[str, bool]:
        """
        Bekor qilish tasdiqlash matni
        
        Returns:
            (text, needs_confirmation)
        """
        if is_driver:
            result = cls.can_driver_cancel(order)
        else:
            result = cls.can_passenger_cancel(order)
        
        if not result.allowed:
            return result.message, False
        
        texts = {
            "uz": {
                "free": "Buyurtmani bekor qilasizmi?",
                "partial": f"Bekor qilish uchun {result.fee_amount:,} so'm to'lov olinadi.\n\nDavom etasizmi?",
                "full": f"To'liq to'lov: {result.fee_amount:,} so'm olinadi.\n\nDavom etasizmi?",
            },
            "ru": {
                "free": "Отменить заказ?",
                "partial": f"За отмену будет списано {result.fee_amount:,} сум.\n\nПродолжить?",
                "full": f"Будет списана полная сумма: {result.fee_amount:,} сум.\n\nПродолжить?",
            },
            "kaa": {
                "free": "Buyırtpanı biykar etesiz be?",
                "partial": f"Biykar etiw ushın {result.fee_amount:,} som alınadı.\n\nDawam etesiz be?",
                "full": f"Tolıq tólem: {result.fee_amount:,} som alınadı.\n\nDawam etesiz be?",
            }
        }
        
        t = texts.get(language, texts["uz"])
        
        if result.warning:
            warning_text = f"⚠️ {result.warning}\n\n"
        else:
            warning_text = ""
        
        if result.fee_type == CancelFeeType.FREE:
            return warning_text + t["free"], True
        elif result.fee_type == CancelFeeType.PARTIAL:
            return warning_text + t["partial"], True
        else:
            return warning_text + t["full"], True


# Global instance
cancel_service = CancelService()
