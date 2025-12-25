"""
Haydovchilar uchun klaviaturalar
"""
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import List


def get_driver_main_menu(language: str = "uz", is_online: bool = False) -> ReplyKeyboardMarkup:
    """Haydovchi asosiy menyusi"""
    texts = {
        "uz": {
            "online": "🟢 Onlayn",
            "offline": "🔴 Oflayn",
            "orders": "📋 Buyurtmalar",
            "stats": "📊 Statistika",
            "profile": "👤 Profil",
            "balance": "💰 Balans",
            "settings": "⚙️ Sozlamalar"
        },
        "ru": {
            "online": "🟢 Онлайн",
            "offline": "🔴 Оффлайн",
            "orders": "📋 Заказы",
            "stats": "📊 Статистика",
            "profile": "👤 Профиль",
            "balance": "💰 Баланс",
            "settings": "⚙️ Настройки"
        },
        "kaa": {
            "online": "🟢 Onlayn",
            "offline": "🔴 Oflayn",
            "orders": "📋 Buyırtpalar",
            "stats": "📊 Statistika",
            "profile": "👤 Profil",
            "balance": "💰 Balans",
            "settings": "⚙️ Sazlawlar"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = ReplyKeyboardBuilder()
    
    # Online/Offline tugmasi
    status_btn = t["offline"] if is_online else t["online"]
    builder.row(KeyboardButton(text=status_btn))
    
    builder.row(
        KeyboardButton(text=t["orders"]),
        KeyboardButton(text=t["stats"])
    )
    builder.row(
        KeyboardButton(text=t["balance"]),
        KeyboardButton(text=t["profile"])
    )
    builder.row(KeyboardButton(text=t["settings"]))
    
    return builder.as_markup(resize_keyboard=True)


def get_driver_registration_keyboard(language: str = "uz") -> ReplyKeyboardMarkup:
    """Ro'yxatdan o'tish boshlash"""
    texts = {
        "uz": {"start": "🚗 Ro'yxatdan o'tish", "back": "⬅️ Orqaga"},
        "ru": {"start": "🚗 Регистрация", "back": "⬅️ Назад"},
        "kaa": {"start": "🚗 Dizimnen ótiw", "back": "⬅️ Artqa"}
    }
    t = texts.get(language, texts["uz"])
    
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=t["start"]))
    builder.row(KeyboardButton(text=t["back"]))
    return builder.as_markup(resize_keyboard=True)


def get_order_accept_keyboard(order_id: int, language: str = "uz") -> InlineKeyboardMarkup:
    """Buyurtmani qabul qilish"""
    texts = {
        "uz": {"accept": "✅ Qabul qilish", "reject": "❌ Rad etish"},
        "ru": {"accept": "✅ Принять", "reject": "❌ Отклонить"},
        "kaa": {"accept": "✅ Qabıl etiw", "reject": "❌ Ret etiw"}
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t["accept"], callback_data=f"driver_order:{order_id}:accept"),
        InlineKeyboardButton(text=t["reject"], callback_data=f"driver_order:{order_id}:reject")
    )
    return builder.as_markup()


def get_order_progress_keyboard(order_id: int, status: str, language: str = "uz") -> InlineKeyboardMarkup:
    """Buyurtma jarayoni tugmalari"""
    texts = {
        "uz": {
            "arrived": "📍 Yetib keldim",
            "start": "▶️ Sayohat boshlash",
            "complete": "✅ Yakunlash",
            "navigate": "🗺️ Navigatsiya",
            "call": "📞 Qo'ng'iroq",
            "cancel": "❌ Bekor qilish"
        },
        "ru": {
            "arrived": "📍 Прибыл",
            "start": "▶️ Начать поездку",
            "complete": "✅ Завершить",
            "navigate": "🗺️ Навигация",
            "call": "📞 Позвонить",
            "cancel": "❌ Отменить"
        },
        "kaa": {
            "arrived": "📍 Jetip keldim",
            "start": "▶️ Sapardı baslaw",
            "complete": "✅ Tamamlaw",
            "navigate": "🗺️ Navigaciya",
            "call": "📞 Qońıraw",
            "cancel": "❌ Biykar etiw"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    
    if status == "accepted":
        builder.row(
            InlineKeyboardButton(text=t["arrived"], callback_data=f"driver_order:{order_id}:arrived")
        )
    elif status == "arrived":
        builder.row(
            InlineKeyboardButton(text=t["start"], callback_data=f"driver_order:{order_id}:start")
        )
    elif status == "in_progress":
        builder.row(
            InlineKeyboardButton(text=t["complete"], callback_data=f"driver_order:{order_id}:complete")
        )
    
    builder.row(
        InlineKeyboardButton(text=t["navigate"], callback_data=f"driver_order:{order_id}:navigate"),
        InlineKeyboardButton(text=t["call"], callback_data=f"driver_order:{order_id}:call")
    )
    
    if status in ["accepted", "arrived"]:
        builder.row(
            InlineKeyboardButton(text=t["cancel"], callback_data=f"driver_order:{order_id}:cancel")
        )
    
    return builder.as_markup()


def get_stats_period_keyboard(language: str = "uz") -> InlineKeyboardMarkup:
    """Statistika davri"""
    texts = {
        "uz": {
            "today": "📅 Bugun",
            "week": "📆 Hafta",
            "month": "🗓️ Oy",
            "all": "📊 Hammasi"
        },
        "ru": {
            "today": "📅 Сегодня",
            "week": "📆 Неделя",
            "month": "🗓️ Месяц",
            "all": "📊 Все"
        },
        "kaa": {
            "today": "📅 Búgin",
            "week": "📆 Apta",
            "month": "🗓️ Ay",
            "all": "📊 Barlıǵı"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t["today"], callback_data="stats:today"),
        InlineKeyboardButton(text=t["week"], callback_data="stats:week")
    )
    builder.row(
        InlineKeyboardButton(text=t["month"], callback_data="stats:month"),
        InlineKeyboardButton(text=t["all"], callback_data="stats:all")
    )
    return builder.as_markup()


def get_document_upload_keyboard(language: str = "uz") -> InlineKeyboardMarkup:
    """Hujjatlarni yuklash"""
    texts = {
        "uz": {
            "license": "📄 Haydovchilik guvohnomasi",
            "passport": "🪪 Pasport",
            "car_doc": "🚗 Mashina hujjatlari",
            "skip": "⏭️ Keyinroq"
        },
        "ru": {
            "license": "📄 Водительское удостоверение",
            "passport": "🪪 Паспорт",
            "car_doc": "🚗 Документы авто",
            "skip": "⏭️ Позже"
        },
        "kaa": {
            "license": "📄 Haydawshılıq guwáligi",
            "passport": "🪪 Pasport",
            "car_doc": "🚗 Mashina hújjetleri",
            "skip": "⏭️ Keyinrek"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=t["license"], callback_data="doc:license"))
    builder.row(InlineKeyboardButton(text=t["passport"], callback_data="doc:passport"))
    builder.row(InlineKeyboardButton(text=t["car_doc"], callback_data="doc:car"))
    builder.row(InlineKeyboardButton(text=t["skip"], callback_data="doc:skip"))
    return builder.as_markup()
