"""
Haydovchi modeli
"""
from sqlalchemy import BigInteger, String, Boolean, Integer, Float, Text, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, List
import enum

from bot.database.base import Base, TimestampMixin


class CarClass(str, enum.Enum):
    """Mashina sinflari"""
    ECONOMY = "economy"
    COMFORT = "comfort"
    PREMIUM = "premium"


class DriverStatus(str, enum.Enum):
    """Haydovchi holati"""
    PENDING = "pending"       # Tekshiruvda
    APPROVED = "approved"     # Tasdiqlangan
    REJECTED = "rejected"     # Rad etilgan
    SUSPENDED = "suspended"   # To'xtatilgan


class Driver(Base, TimestampMixin):
    """Haydovchilar jadvali"""
    __tablename__ = "drivers"
    
    # Asosiy
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    
    # Shaxsiy ma'lumotlar
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    
    # Guvohnoma
    license_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    license_expiry: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    # Mashina ma'lumotlari
    car_brand: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    car_model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    car_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    car_color: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    car_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    car_class: Mapped[CarClass] = mapped_column(
        Enum(CarClass), 
        default=CarClass.ECONOMY, 
        nullable=False
    )
    
    # Holat
    status: Mapped[DriverStatus] = mapped_column(
        Enum(DriverStatus),
        default=DriverStatus.PENDING,
        nullable=False
    )
    is_online: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_busy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Joylashuv
    current_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_location_update: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Statistika
    rating: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    total_trips: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # so'mda
    
    # Balans
    balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # so'mda
    commission_rate: Mapped[int] = mapped_column(Integer, default=15, nullable=False)  # foizda
    
    # Sozlamalar
    language: Mapped[str] = mapped_column(String(5), default="uz", nullable=False)
    max_distance: Mapped[int] = mapped_column(Integer, default=10, nullable=False)  # km
    
    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", backref="driver_profile")
    orders: Mapped[List["Order"]] = relationship(
        "Order",
        back_populates="driver",
        foreign_keys="Order.driver_id"
    )
    documents: Mapped[List["DriverDocument"]] = relationship(
        "DriverDocument",
        back_populates="driver"
    )
    reviews: Mapped[List["Review"]] = relationship(
        "Review",
        back_populates="reviewed",
        foreign_keys="Review.reviewed_id"
    )
    
    def __repr__(self) -> str:
        return f"<Driver(id={self.id}, name={self.first_name}, car={self.car_number})>"
    
    @property
    def full_name(self) -> str:
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name
    
    @property
    def car_info(self) -> str:
        """Mashina haqida ma'lumot"""
        parts = []
        if self.car_brand:
            parts.append(self.car_brand)
        if self.car_model:
            parts.append(self.car_model)
        if self.car_color:
            parts.append(f"({self.car_color})")
        if self.car_number:
            parts.append(f"[{self.car_number}]")
        return " ".join(parts) if parts else "Noma'lum"
    
    @property
    def is_available(self) -> bool:
        """Haydovchi buyurtma qabul qila oladimi"""
        return (
            self.status == DriverStatus.APPROVED and
            self.is_online and
            not self.is_busy
        )


class DriverDocument(Base, TimestampMixin):
    """Haydovchi hujjatlari"""
    __tablename__ = "driver_documents"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), nullable=False)
    
    # Hujjat turi: license, passport, car_registration, insurance
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_id: Mapped[str] = mapped_column(String(255), nullable=False)  # Telegram file_id
    
    # Holat
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relationship
    driver: Mapped["Driver"] = relationship("Driver", back_populates="documents")
    
    def __repr__(self) -> str:
        return f"<DriverDocument(id={self.id}, type={self.document_type})>"
