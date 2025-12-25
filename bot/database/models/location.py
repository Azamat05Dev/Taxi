"""
Joylashuv modeli
"""
from sqlalchemy import BigInteger, String, Boolean, Integer, Float, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional

from bot.database.base import Base, TimestampMixin


class SavedLocation(Base, TimestampMixin):
    """Foydalanuvchi saqlagan manzillar"""
    __tablename__ = "saved_locations"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    
    # Manzil ma'lumotlari
    name: Mapped[str] = mapped_column(String(100), nullable=False)  # "Uyim", "Ishim" ...
    address: Mapped[str] = mapped_column(Text, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Ikon
    icon: Mapped[str] = mapped_column(String(10), default="📍", nullable=False)
    
    # Tartib
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="saved_locations")
    
    def __repr__(self) -> str:
        return f"<SavedLocation(id={self.id}, name={self.name})>"


class PopularLocation(Base, TimestampMixin):
    """Mashhur joylar (admin tomonidan qo'shiladi)"""
    __tablename__ = "popular_locations"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Ma'lumotlar
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_uz: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    name_ru: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    name_kaa: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    address: Mapped[str] = mapped_column(Text, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Kategoriya
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # airport, station, hospital, market...
    icon: Mapped[str] = mapped_column(String(10), default="📍", nullable=False)
    
    # Statistika
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Holat
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    def __repr__(self) -> str:
        return f"<PopularLocation(id={self.id}, name={self.name})>"
    
    def get_name(self, language: str = "uz") -> str:
        """Tilga qarab nom olish"""
        if language == "ru" and self.name_ru:
            return self.name_ru
        elif language == "kaa" and self.name_kaa:
            return self.name_kaa
        elif language == "uz" and self.name_uz:
            return self.name_uz
        return self.name
