"""
Buyurtma modeli
"""
from sqlalchemy import BigInteger, String, Boolean, Integer, Float, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, List
import enum
from datetime import datetime

from bot.database.base import Base, TimestampMixin


class OrderStatus(str, enum.Enum):
    """Buyurtma holati"""
    PENDING = "pending"           # Kutilmoqda
    SEARCHING = "searching"       # Haydovchi qidirilmoqda
    ACCEPTED = "accepted"         # Haydovchi qabul qildi
    DRIVER_ARRIVED = "arrived"    # Haydovchi yetib keldi
    IN_PROGRESS = "in_progress"   # Sayohat boshlandi
    COMPLETED = "completed"       # Yakunlandi
    CANCELLED = "cancelled"       # Bekor qilindi


class PaymentMethod(str, enum.Enum):
    """To'lov usullari"""
    CASH = "cash"
    CLICK = "click"
    PAYME = "payme"
    UZUM = "uzum"
    BONUS = "bonus"


class Order(Base, TimestampMixin):
    """Buyurtmalar jadvali"""
    __tablename__ = "orders"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Tomonlar
    passenger_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    driver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("drivers.id"), nullable=True, index=True)
    
    # Boshlang'ich manzil
    pickup_address: Mapped[str] = mapped_column(Text, nullable=False)
    pickup_lat: Mapped[float] = mapped_column(Float, nullable=False)
    pickup_lon: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Manzil
    destination_address: Mapped[str] = mapped_column(Text, nullable=False)
    destination_lat: Mapped[float] = mapped_column(Float, nullable=False)
    destination_lon: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Qo'shimcha to'xtashlar (JSON array)
    stops: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Masofa va narx
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_price: Mapped[int] = mapped_column(Integer, nullable=False)  # so'mda
    final_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Chegirma
    promo_code_id: Mapped[Optional[int]] = mapped_column(ForeignKey("promo_codes.id"), nullable=True)
    discount_amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Holat
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus),
        default=OrderStatus.PENDING,
        nullable=False,
        index=True
    )
    
    # To'lov
    payment_method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod),
        default=PaymentMethod.CASH,
        nullable=False
    )
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Mashina sinfi
    car_class: Mapped[str] = mapped_column(String(20), default="economy", nullable=False)
    
    # Qo'shimcha opsiyalar
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    passengers_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_child_seat: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_air_conditioner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Vaqtlar
    accepted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    driver_arrived_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    
    # Bekor qilish
    cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancelled_by: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # passenger/driver
    cancel_fee: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # Bekor qilish to'lovi
    
    # Relationships
    passenger: Mapped["User"] = relationship("User", back_populates="orders")
    driver: Mapped[Optional["Driver"]] = relationship("Driver", back_populates="orders")
    promo_code: Mapped[Optional["PromoCode"]] = relationship("PromoCode")
    stops_list: Mapped[List["OrderStop"]] = relationship("OrderStop", back_populates="order")
    review: Mapped[Optional["Review"]] = relationship("Review", back_populates="order", uselist=False)
    payment: Mapped[Optional["Payment"]] = relationship("Payment", back_populates="order", uselist=False)
    
    def __repr__(self) -> str:
        return f"<Order(id={self.id}, status={self.status})>"
    
    @property
    def duration_minutes(self) -> Optional[int]:
        """Sayohat davomiyligi (daqiqada)"""
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            return int(delta.total_seconds() / 60)
        return None
    
    @property
    def price_to_pay(self) -> int:
        """To'lanadigan summa"""
        return (self.final_price or self.estimated_price) - self.discount_amount


class OrderStop(Base, TimestampMixin):
    """Oraliq to'xtashlar"""
    __tablename__ = "order_stops"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    
    address: Mapped[str] = mapped_column(Text, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)  # Tartib raqami
    wait_time: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # Kutish vaqti (daqiqa)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Relationship
    order: Mapped["Order"] = relationship("Order", back_populates="stops_list")
    
    def __repr__(self) -> str:
        return f"<OrderStop(id={self.id}, order_id={self.order_id})>"
