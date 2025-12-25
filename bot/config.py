"""
Bot konfiguratsiyasi - barcha sozlamalar shu yerda
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
import os
from pathlib import Path


class Settings(BaseSettings):
    """Bot uchun asosiy sozlamalar"""
    
    # Bot Token
    bot_token: str = Field(..., env="BOT_TOKEN")
    
    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./taxi_bot.db",
        env="DATABASE_URL"
    )
    
    # Redis
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        env="REDIS_URL"
    )
    
    # Admin IDs
    admin_ids: str = Field(default="", env="ADMIN_IDS")
    
    @property
    def admin_list(self) -> List[int]:
        """Admin ID larini list qilib qaytarish"""
        if not self.admin_ids:
            return []
        return [int(id.strip()) for id in self.admin_ids.split(",") if id.strip()]
    
    # Pricing (so'mda)
    base_fare: int = Field(default=5000, env="BASE_FARE")
    price_per_km: int = Field(default=2000, env="PRICE_PER_KM")
    min_fare: int = Field(default=8000, env="MIN_FARE")
    
    # Komissiya (foizda)
    driver_commission: int = Field(default=15, env="DRIVER_COMMISSION")
    
    # Bot info
    bot_username: str = Field(default="ManzildenManzilgeBot", env="BOT_USERNAME")
    support_username: str = Field(default="ManzildenManzilge_Support", env="SUPPORT_USERNAME")
    
    # Geo
    default_city: str = Field(default="Nukus", env="DEFAULT_CITY")
    default_country: str = Field(default="Uzbekistan", env="DEFAULT_COUNTRY")
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent
    locales_dir: Path = base_dir / "bot" / "locales"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Global settings instance
settings = Settings()


# Car classes with prices
CAR_CLASSES = {
    "economy": {
        "name": "🚗 Ekonom",
        "multiplier": 1.0,
        "description": "Oddiy va arzon"
    },
    "comfort": {
        "name": "🚙 Komfort",
        "multiplier": 1.5,
        "description": "Qulay va shinam"
    },
    "premium": {
        "name": "🚘 Premium",
        "multiplier": 2.0,
        "description": "Hashamatli mashinalar"
    }
}


# Order statuses
class OrderStatus:
    PENDING = "pending"           # Kutilmoqda
    SEARCHING = "searching"       # Haydovchi qidirilmoqda
    ACCEPTED = "accepted"         # Haydovchi qabul qildi
    DRIVER_ARRIVED = "arrived"    # Haydovchi yetib keldi
    IN_PROGRESS = "in_progress"   # Sayohat boshlandi
    COMPLETED = "completed"       # Yakunlandi
    CANCELLED = "cancelled"       # Bekor qilindi


# Payment methods
class PaymentMethod:
    CASH = "cash"         # Naqd
    CARD = "card"         # Karta (Click/Payme)
    BONUS = "bonus"       # Bonus ballar


# Languages
LANGUAGES = {
    "kaa": "🇺🇿 Qaraqalpaqsha",
    "uz": "🇺🇿 O'zbekcha",
    "ru": "🇷🇺 Русский"
}
