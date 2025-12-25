"""
Foydalanuvchi (Yo'lovchi) modeli
"""
from sqlalchemy import BigInteger, String, Boolean, Integer, Float, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, List

from bot.database.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """Yo'lovchilar jadvali"""
    __tablename__ = "users"
    
    # Asosiy ma'lumotlar
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Aloqa ma'lumotlari
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    
    # Sozlamalar
    language: Mapped[str] = mapped_column(String(5), default="uz", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Bonus va VIP
    bonus_balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_vip: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    referral_code: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True)
    referred_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    
    # Statistika
    total_trips: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_spent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # so'mda
    rating: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    
    # Saqlangan manzillar
    home_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    home_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    home_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    work_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    work_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    work_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Relationships
    orders: Mapped[List["Order"]] = relationship(
        "Order", 
        back_populates="passenger",
        foreign_keys="Order.passenger_id"
    )
    saved_locations: Mapped[List["SavedLocation"]] = relationship(
        "SavedLocation",
        back_populates="user"
    )
    reviews_given: Mapped[List["Review"]] = relationship(
        "Review",
        back_populates="reviewer",
        foreign_keys="Review.reviewer_id"
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, telegram_id={self.telegram_id}, name={self.first_name})>"
    
    @property
    def full_name(self) -> str:
        """To'liq ism"""
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name
    
    @property
    def display_name(self) -> str:
        """Ko'rsatiladigan ism"""
        if self.username:
            return f"@{self.username}"
        return self.full_name
