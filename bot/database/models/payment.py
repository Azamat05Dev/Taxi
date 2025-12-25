"""
To'lov modeli
"""
from sqlalchemy import BigInteger, String, Boolean, Integer, Text, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional
import enum

from bot.database.base import Base, TimestampMixin


class PaymentStatus(str, enum.Enum):
    """To'lov holati"""
    PENDING = "pending"       # Kutilmoqda
    PROCESSING = "processing"  # Jarayonda
    COMPLETED = "completed"   # To'landi
    FAILED = "failed"         # Xatolik
    REFUNDED = "refunded"     # Qaytarildi


class Payment(Base, TimestampMixin):
    """To'lovlar jadvali"""
    __tablename__ = "payments"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False, unique=True)
    
    # Summa
    amount: Mapped[int] = mapped_column(Integer, nullable=False)  # so'mda
    
    # Provider ma'lumotlari
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False)
    transaction_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    provider_response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Holat
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus),
        default=PaymentStatus.PENDING,
        nullable=False
    )
    
    # Xatolik
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relationship
    order: Mapped["Order"] = relationship("Order", back_populates="payment")
    
    def __repr__(self) -> str:
        return f"<Payment(id={self.id}, amount={self.amount}, status={self.status})>"
