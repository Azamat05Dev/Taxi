"""
Promo kod modeli
"""
from sqlalchemy import BigInteger, String, Boolean, Integer, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, List
from datetime import datetime
import enum

from bot.database.base import Base, TimestampMixin


class DiscountType(str, enum.Enum):
    """Chegirma turi"""
    PERCENT = "percent"   # Foiz
    FIXED = "fixed"       # Belgilangan summa


class PromoCode(Base, TimestampMixin):
    """Promo kodlar jadvali"""
    __tablename__ = "promo_codes"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Kod
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    
    # Chegirma
    discount_type: Mapped[DiscountType] = mapped_column(
        Enum(DiscountType),
        default=DiscountType.PERCENT,
        nullable=False
    )
    discount_value: Mapped[int] = mapped_column(Integer, nullable=False)  # % yoki so'm
    max_discount: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # max chegirma so'mda
    
    # Limitlar
    min_order_amount: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # min buyurtma summasi
    max_uses_total: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # jami ishlatishlar
    max_uses_per_user: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # har user uchun
    current_uses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Amal qilish muddati
    valid_from: Mapped[datetime] = mapped_column(nullable=False)
    valid_until: Mapped[datetime] = mapped_column(nullable=False)
    
    # Holat
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Tavsif
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Kim yaratdi
    created_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    
    # Relationship
    usages: Mapped[List["PromoUsage"]] = relationship("PromoUsage", back_populates="promo_code")
    
    def __repr__(self) -> str:
        return f"<PromoCode(code={self.code})>"
    
    @property
    def is_valid(self) -> bool:
        """Promo kod hali amalda ekanligini tekshirish"""
        now = datetime.utcnow()
        if not self.is_active:
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.max_uses_total and self.current_uses >= self.max_uses_total:
            return False
        return True
    
    def calculate_discount(self, amount: int) -> int:
        """Chegirmani hisoblash"""
        if self.discount_type == DiscountType.PERCENT:
            discount = int(amount * self.discount_value / 100)
            if self.max_discount:
                discount = min(discount, self.max_discount)
        else:
            discount = self.discount_value
        return min(discount, amount)  # Chegirma summadan katta bo'lmasligi kerak


class PromoUsage(Base, TimestampMixin):
    """Promo kodlarni ishlatish tarixi"""
    __tablename__ = "promo_usages"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    promo_code_id: Mapped[int] = mapped_column(ForeignKey("promo_codes.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    
    discount_applied: Mapped[int] = mapped_column(Integer, nullable=False)  # qo'llangan chegirma
    
    # Relationship
    promo_code: Mapped["PromoCode"] = relationship("PromoCode", back_populates="usages")
    
    def __repr__(self) -> str:
        return f"<PromoUsage(promo={self.promo_code_id}, user={self.user_id})>"
