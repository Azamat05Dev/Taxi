"""
Narx hisoblash xizmati
"""
from typing import Optional
from datetime import datetime
from dataclasses import dataclass

from bot.config import settings, CAR_CLASSES


@dataclass
class PriceBreakdown:
    """Narx tafsilotlari"""
    base_fare: int          # Boshlang'ich narx
    distance_fare: int      # Masofa uchun
    time_fare: int          # Vaqt koeffitsiyenti
    car_class_fare: int     # Mashina sinfi qo'shimchasi
    total: int              # Jami
    discount: int = 0       # Chegirma
    final: int = 0          # Yakuniy narx


class PricingService:
    """Narx hisoblash xizmati"""
    
    # Vaqt koeffitsiyentlari
    TIME_MULTIPLIERS = {
        "night": 1.2,      # 22:00 - 06:00
        "morning_rush": 1.3,   # 07:00 - 09:00
        "evening_rush": 1.3,   # 17:00 - 19:00
        "normal": 1.0
    }
    
    @classmethod
    def get_time_multiplier(cls) -> float:
        """Hozirgi vaqtga qarab koeffitsiyent"""
        hour = datetime.now().hour
        
        if 22 <= hour or hour < 6:
            return cls.TIME_MULTIPLIERS["night"]
        elif 7 <= hour <= 9:
            return cls.TIME_MULTIPLIERS["morning_rush"]
        elif 17 <= hour <= 19:
            return cls.TIME_MULTIPLIERS["evening_rush"]
        else:
            return cls.TIME_MULTIPLIERS["normal"]
    
    @classmethod
    def get_time_period_name(cls, language: str = "uz") -> str:
        """Hozirgi vaqt davrining nomi"""
        hour = datetime.now().hour
        
        names = {
            "uz": {
                "night": "🌙 Tungi tarif",
                "morning_rush": "🌅 Ertalabki",
                "evening_rush": "🌆 Kechqurun",
                "normal": "☀️ Oddiy"
            },
            "ru": {
                "night": "🌙 Ночной",
                "morning_rush": "🌅 Утренний",
                "evening_rush": "🌆 Вечерний",
                "normal": "☀️ Обычный"
            },
            "kaa": {
                "night": "🌙 Tún tarifi",
                "morning_rush": "🌅 Eertenglik",
                "evening_rush": "🌆 Keshqurın",
                "normal": "☀️ Ádettegi"
            }
        }
        
        if 22 <= hour or hour < 6:
            period = "night"
        elif 7 <= hour <= 9:
            period = "morning_rush"
        elif 17 <= hour <= 19:
            period = "evening_rush"
        else:
            period = "normal"
        
        return names.get(language, names["uz"]).get(period, "")
    
    @classmethod
    def calculate_price(
        cls,
        distance_km: float,
        car_class: str = "economy",
        apply_time_multiplier: bool = True
    ) -> PriceBreakdown:
        """
        Narxni hisoblash
        
        Args:
            distance_km: Masofa (km)
            car_class: Mashina sinfi
            apply_time_multiplier: Vaqt koeffitsiyentini qo'llash
            
        Returns:
            PriceBreakdown - narx tafsilotlari
        """
        # Boshlang'ich narx
        base_fare = settings.base_fare
        
        # Masofa uchun narx
        distance_fare = int(distance_km * settings.price_per_km)
        
        # Vaqt koeffitsiyenti
        time_multiplier = cls.get_time_multiplier() if apply_time_multiplier else 1.0
        time_fare = int((base_fare + distance_fare) * (time_multiplier - 1))
        
        # Mashina sinfi koeffitsiyenti
        car_class_info = CAR_CLASSES.get(car_class, CAR_CLASSES["economy"])
        class_multiplier = car_class_info["multiplier"]
        
        subtotal = base_fare + distance_fare + time_fare
        car_class_fare = int(subtotal * (class_multiplier - 1))
        
        # Jami
        total = subtotal + car_class_fare
        
        # Minimal narxdan kam bo'lmasligi kerak
        total = max(total, settings.min_fare)
        
        # 500 so'mga yaxlitlash
        total = round(total / 500) * 500
        
        return PriceBreakdown(
            base_fare=base_fare,
            distance_fare=distance_fare,
            time_fare=time_fare,
            car_class_fare=car_class_fare,
            total=total,
            final=total
        )
    
    @classmethod
    def apply_discount(
        cls,
        price: PriceBreakdown,
        discount_amount: int
    ) -> PriceBreakdown:
        """Chegirmani qo'llash"""
        price.discount = min(discount_amount, price.total)
        price.final = price.total - price.discount
        return price
    
    @classmethod
    def calculate_driver_earnings(
        cls,
        order_amount: int,
        commission_rate: Optional[int] = None
    ) -> int:
        """
        Haydovchi daromadini hisoblash
        
        Args:
            order_amount: Buyurtma summasi
            commission_rate: Komissiya foizi (None bo'lsa default ishlatiladi)
            
        Returns:
            Haydovchi daromadi
        """
        commission = commission_rate or settings.driver_commission
        return int(order_amount * (100 - commission) / 100)
    
    @classmethod
    def format_price(cls, amount: int, language: str = "uz") -> str:
        """Narxni formatlash"""
        # 1000 dan ajratish
        formatted = f"{amount:,}".replace(",", " ")
        
        currency = {
            "uz": "so'm",
            "ru": "сум",
            "kaa": "som"
        }
        
        return f"{formatted} {currency.get(language, 'so\'m')}"
    
    @classmethod
    def get_price_message(
        cls,
        breakdown: PriceBreakdown,
        distance_km: float,
        language: str = "uz"
    ) -> str:
        """Narx xabari"""
        texts = {
            "uz": {
                "distance": "📏 Masofa",
                "base": "🚕 Boshlang'ich",
                "distance_fare": "📍 Masofa uchun",
                "time": "⏰ Vaqt koeffitsiyenti",
                "car_class": "🚗 Mashina sinfi",
                "discount": "🎁 Chegirma",
                "total": "💰 Jami"
            },
            "ru": {
                "distance": "📏 Расстояние",
                "base": "🚕 Начальная",
                "distance_fare": "📍 За расстояние",
                "time": "⏰ Коэффициент времени",
                "car_class": "🚗 Класс авто",
                "discount": "🎁 Скидка",
                "total": "💰 Итого"
            },
            "kaa": {
                "distance": "📏 Uzaqlıq",
                "base": "🚕 Baslanǵısh",
                "distance_fare": "📍 Uzaqlıq ushın",
                "time": "⏰ Waqıt koeffitsiyenti",
                "car_class": "🚗 Mashina klası",
                "discount": "🎁 Shegirme",
                "total": "💰 Jámi"
            }
        }
        t = texts.get(language, texts["uz"])
        
        lines = [
            f"{t['distance']}: {distance_km:.1f} km",
            "",
            f"{t['base']}: {cls.format_price(breakdown.base_fare, language)}",
            f"{t['distance_fare']}: {cls.format_price(breakdown.distance_fare, language)}",
        ]
        
        if breakdown.time_fare > 0:
            lines.append(f"{t['time']}: +{cls.format_price(breakdown.time_fare, language)}")
        
        if breakdown.car_class_fare > 0:
            lines.append(f"{t['car_class']}: +{cls.format_price(breakdown.car_class_fare, language)}")
        
        if breakdown.discount > 0:
            lines.append(f"{t['discount']}: -{cls.format_price(breakdown.discount, language)}")
        
        lines.append("")
        lines.append(f"<b>{t['total']}: {cls.format_price(breakdown.final, language)}</b>")
        
        return "\n".join(lines)


# Shortcut funksiyalar
def calculate_price(distance_km: float, car_class: str = "economy") -> PriceBreakdown:
    return PricingService.calculate_price(distance_km, car_class)


def format_price(amount: int, language: str = "uz") -> str:
    return PricingService.format_price(amount, language)
