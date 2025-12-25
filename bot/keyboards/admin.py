"""
Admin klaviaturalar
"""
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import List


def get_admin_main_menu() -> ReplyKeyboardMarkup:
    """Admin asosiy menyusi"""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📊 Dashboard"),
        KeyboardButton(text="📋 Buyurtmalar")
    )
    builder.row(
        KeyboardButton(text="👥 Foydalanuvchilar"),
        KeyboardButton(text="🚗 Haydovchilar")
    )
    builder.row(
        KeyboardButton(text="🎁 Promo kodlar"),
        KeyboardButton(text="📍 Manzillar")
    )
    builder.row(
        KeyboardButton(text="💰 Moliya"),
        KeyboardButton(text="⚙️ Sozlamalar")
    )
    builder.row(KeyboardButton(text="📢 Xabar yuborish"))
    return builder.as_markup(resize_keyboard=True)


def get_driver_approval_keyboard(driver_id: int) -> InlineKeyboardMarkup:
    """Haydovchini tasdiqlash/rad etish"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"admin_driver:{driver_id}:approve"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"admin_driver:{driver_id}:reject")
    )
    builder.row(
        InlineKeyboardButton(text="📄 Hujjatlarni ko'rish", callback_data=f"admin_driver:{driver_id}:docs")
    )
    return builder.as_markup()


def get_user_actions_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Foydalanuvchi bilan amallar"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💬 Xabar yuborish", callback_data=f"admin_user:{user_id}:message"),
        InlineKeyboardButton(text="🎁 Bonus berish", callback_data=f"admin_user:{user_id}:bonus")
    )
    builder.row(
        InlineKeyboardButton(text="🚫 Bloklash", callback_data=f"admin_user:{user_id}:ban"),
        InlineKeyboardButton(text="📜 Tarixi", callback_data=f"admin_user:{user_id}:history")
    )
    return builder.as_markup()


def get_order_management_keyboard(order_id: int) -> InlineKeyboardMarkup:
    """Buyurtmani boshqarish"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👤 Yo'lovchi", callback_data=f"admin_order:{order_id}:passenger"),
        InlineKeyboardButton(text="🚗 Haydovchi", callback_data=f"admin_order:{order_id}:driver")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"admin_order:{order_id}:cancel"),
        InlineKeyboardButton(text="🔄 Qayta tayinlash", callback_data=f"admin_order:{order_id}:reassign")
    )
    return builder.as_markup()


def get_promo_create_keyboard() -> InlineKeyboardMarkup:
    """Promo kod yaratish"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📝 Yangi promo", callback_data="promo:create"),
        InlineKeyboardButton(text="📋 Barcha promolar", callback_data="promo:list")
    )
    builder.row(
        InlineKeyboardButton(text="🔍 Promoni qidirish", callback_data="promo:search")
    )
    return builder.as_markup()


def get_broadcast_keyboard() -> InlineKeyboardMarkup:
    """Xabar yuborish"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👥 Barcha yo'lovchilarga", callback_data="broadcast:passengers"),
        InlineKeyboardButton(text="🚗 Barcha haydovchilarga", callback_data="broadcast:drivers")
    )
    builder.row(
        InlineKeyboardButton(text="📍 Nukusdagilarga", callback_data="broadcast:nukus"),
        InlineKeyboardButton(text="🎯 Tanlangan guruhga", callback_data="broadcast:custom")
    )
    return builder.as_markup()


def get_settings_keyboard() -> InlineKeyboardMarkup:
    """Sozlamalar"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💰 Narxlar", callback_data="settings:pricing"),
        InlineKeyboardButton(text="📊 Komissiya", callback_data="settings:commission")
    )
    builder.row(
        InlineKeyboardButton(text="🗺️ Zonalar", callback_data="settings:zones"),
        InlineKeyboardButton(text="⏰ Ish vaqti", callback_data="settings:hours")
    )
    builder.row(
        InlineKeyboardButton(text="👨‍💼 Adminlar", callback_data="settings:admins")
    )
    return builder.as_markup()


def get_pagination_keyboard(
    current_page: int, 
    total_pages: int, 
    prefix: str
) -> InlineKeyboardMarkup:
    """Sahifalash"""
    builder = InlineKeyboardBuilder()
    
    buttons = []
    if current_page > 1:
        buttons.append(
            InlineKeyboardButton(text="◀️", callback_data=f"{prefix}:page:{current_page - 1}")
        )
    
    buttons.append(
        InlineKeyboardButton(text=f"{current_page}/{total_pages}", callback_data="noop")
    )
    
    if current_page < total_pages:
        buttons.append(
            InlineKeyboardButton(text="▶️", callback_data=f"{prefix}:page:{current_page + 1}")
        )
    
    builder.row(*buttons)
    return builder.as_markup()


def get_confirm_keyboard(action: str, item_id: int) -> InlineKeyboardMarkup:
    """Tasdiqlash"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Ha", callback_data=f"confirm:{action}:{item_id}"),
        InlineKeyboardButton(text="❌ Yo'q", callback_data=f"cancel:{action}:{item_id}")
    )
    return builder.as_markup()
