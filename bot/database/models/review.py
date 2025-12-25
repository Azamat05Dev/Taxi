"""
Sharh va reyting modeli
"""
from sqlalchemy import BigInteger, String, Integer, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional

from bot.database.base import Base, TimestampMixin


class Review(Base, TimestampMixin):
    """Sharhlar jadvali"""
    __tablename__ = "reviews"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False, unique=True)
    
    # Kimdan kimga
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)  # Sharh yozuvchi
    reviewed_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), nullable=False)  # Baho berilgan
    
    # Baho
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    
    # Sharh matni
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Tez sharhlar (masalan: "Tozalik", "Xushmuomalalik", "Tezlik")
    tags: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # vergul bilan ajratilgan
    
    # Relationships
    order: Mapped["Order"] = relationship("Order", back_populates="review")
    reviewer: Mapped["User"] = relationship("User", back_populates="reviews_given")
    reviewed: Mapped["Driver"] = relationship("Driver", back_populates="reviews")
    
    def __repr__(self) -> str:
        return f"<Review(id={self.id}, rating={self.rating})>"
