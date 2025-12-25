"""
Yo'lovchilar uchun klaviaturalar
"""
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import List, Optional

from bot.config import CAR_CLASSES, LANGUAGES


# ===================== REPLY KEYBOARDS =====================

def get_main_menu_keyboard(language: str = "uz") -> ReplyKeyboardMarkup:
    """Yo'lovchi asosiy menyusi"""
    texts = {
        "uz": {
            "order": "🚕 Taxi chaqirish",
            "history": "📜 Sayohatlarim",
            "profile": "👤 Profil",
            "support": "💬 Yordam",
            "driver": "🚗 Haydovchi bo'lish",
            "sos": "🆘 SOS"
        },
        "ru": {
            "order": "🚕 Вызвать такси",
            "history": "📜 Мои поездки",
            "profile": "👤 Профиль",
            "support": "💬 Поддержка",
            "driver": "🚗 Стать водителем",
            "sos": "🆘 SOS"
        },
        "kaa": {
            "order": "🚕 Taxi shaqırıw",
            "history": "📜 Saparlarm",
            "profile": "👤 Profil",
            "support": "💬 Járdem",
            "driver": "🚗 Haydawshı bolıw",
            "sos": "🆘 SOS"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=t["order"]))
    builder.row(
        KeyboardButton(text=t["history"]),
        KeyboardButton(text=t["profile"])
    )
    builder.row(
        KeyboardButton(text=t["support"]),
        KeyboardButton(text=t["sos"])
    )
    builder.row(KeyboardButton(text=t["driver"]))
    return builder.as_markup(resize_keyboard=True)


def get_location_keyboard(language: str = "uz") -> ReplyKeyboardMarkup:
    """Joylashuvni yuborish klaviaturasi"""
    texts = {
        "uz": {
            "location": "📍 Joylashuvimni yuborish",
            "back": "⬅️ Orqaga"
        },
        "ru": {
            "location": "📍 Отправить местоположение",
            "back": "⬅️ Назад"
        },
        "kaa": {
            "location": "📍 Ornımı jiberiw",
            "back": "⬅️ Artqa"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=t["location"], request_location=True))
    builder.row(KeyboardButton(text=t["back"]))
    return builder.as_markup(resize_keyboard=True)


def get_phone_keyboard(language: str = "uz") -> ReplyKeyboardMarkup:
    """Telefon raqamini yuborish"""
    texts = {
        "uz": {"phone": "📱 Telefon raqamimni yuborish"},
        "ru": {"phone": "📱 Отправить номер телефона"},
        "kaa": {"phone": "📱 Telefon nomerimdi jiberiw"}
    }
    t = texts.get(language, texts["uz"])
    
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=t["phone"], request_contact=True))
    return builder.as_markup(resize_keyboard=True)


def get_cancel_keyboard(language: str = "uz") -> ReplyKeyboardMarkup:
    """Bekor qilish tugmasi"""
    texts = {
        "uz": "❌ Bekor qilish",
        "ru": "❌ Отмена",
        "kaa": "❌ Biykar etiw"
    }
    
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text=texts.get(language, texts["uz"])))
    return builder.as_markup(resize_keyboard=True)


# ===================== INLINE KEYBOARDS =====================

def get_language_keyboard() -> InlineKeyboardMarkup:
    """Tilni tanlash"""
    builder = InlineKeyboardBuilder()
    for code, name in LANGUAGES.items():
        builder.row(InlineKeyboardButton(text=name, callback_data=f"lang:{code}"))
    return builder.as_markup()


def get_car_class_keyboard(language: str = "uz") -> InlineKeyboardMarkup:
    """Mashina sinfini tanlash"""
    builder = InlineKeyboardBuilder()
    
    for key, info in CAR_CLASSES.items():
        multiplier = info["multiplier"]
        price_text = f" (+{int((multiplier - 1) * 100)}%)" if multiplier > 1 else ""
        builder.row(
            InlineKeyboardButton(
                text=f"{info['name']}{price_text}",
                callback_data=f"car_class:{key}"
            )
        )
    return builder.as_markup()


def get_payment_method_keyboard(language: str = "uz") -> InlineKeyboardMarkup:
    """To'lov usulini tanlash"""
    texts = {
        "uz": {
            "cash": "💵 Naqd",
            "click": "💳 Click",
            "payme": "💳 Payme",
            "bonus": "🎁 Bonus"
        },
        "ru": {
            "cash": "💵 Наличные",
            "click": "💳 Click",
            "payme": "💳 Payme",
            "bonus": "🎁 Бонус"
        },
        "kaa": {
            "cash": "💵 Naqt",
            "click": "💳 Click",
            "payme": "💳 Payme",
            "bonus": "🎁 Bonus"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t["cash"], callback_data="payment:cash"),
        InlineKeyboardButton(text=t["click"], callback_data="payment:click")
    )
    builder.row(
        InlineKeyboardButton(text=t["payme"], callback_data="payment:payme"),
        InlineKeyboardButton(text=t["bonus"], callback_data="payment:bonus")
    )
    return builder.as_markup()


def get_confirm_order_keyboard(language: str = "uz") -> InlineKeyboardMarkup:
    """Buyurtmani tasdiqlash"""
    texts = {
        "uz": {"confirm": "✅ Tasdiqlash", "cancel": "❌ Bekor qilish"},
        "ru": {"confirm": "✅ Подтвердить", "cancel": "❌ Отменить"},
        "kaa": {"confirm": "✅ Tastıyıqlaw", "cancel": "❌ Biykar etiw"}
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t["confirm"], callback_data="order:confirm"),
        InlineKeyboardButton(text=t["cancel"], callback_data="order:cancel")
    )
    return builder.as_markup()


def get_rating_keyboard() -> InlineKeyboardMarkup:
    """Baho berish (1-5 yulduz)"""
    builder = InlineKeyboardBuilder()
    for i in range(1, 6):
        builder.add(InlineKeyboardButton(text="⭐" * i, callback_data=f"rating:{i}"))
    builder.adjust(1)
    return builder.as_markup()


def get_order_actions_keyboard(order_id: int, language: str = "uz") -> InlineKeyboardMarkup:
    """Buyurtma bilan amallar"""
    texts = {
        "uz": {
            "cancel": "❌ Bekor qilish",
            "call": "📞 Qo'ng'iroq",
            "message": "💬 Xabar"
        },
        "ru": {
            "cancel": "❌ Отменить",
            "call": "📞 Позвонить",
            "message": "💬 Сообщение"
        },
        "kaa": {
            "cancel": "❌ Biykar etiw",
            "call": "📞 Qońıraw",
            "message": "💬 Xabar"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t["call"], callback_data=f"order:{order_id}:call"),
        InlineKeyboardButton(text=t["message"], callback_data=f"order:{order_id}:message")
    )
    builder.row(
        InlineKeyboardButton(text=t["cancel"], callback_data=f"order:{order_id}:cancel")
    )
    return builder.as_markup()


def get_saved_locations_keyboard(
    locations: List[dict],
    language: str = "uz"
) -> InlineKeyboardMarkup:
    """Saqlangan manzillar"""
    texts = {
        "uz": {"home": "🏠 Uyim", "work": "🏢 Ishim", "new": "➕ Yangi manzil"},
        "ru": {"home": "🏠 Дом", "work": "🏢 Работа", "new": "➕ Новый адрес"},
        "kaa": {"home": "🏠 Úyim", "work": "🏢 Isim", "new": "➕ Jańa manzil"}
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    
    for loc in locations:
        builder.row(
            InlineKeyboardButton(
                text=f"{loc.get('icon', '📍')} {loc['name']}",
                callback_data=f"location:{loc['id']}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text=t["new"], callback_data="location:new")
    )
    return builder.as_markup()


def get_popular_locations_keyboard(
    locations: List[dict],
    language: str = "uz"
) -> InlineKeyboardMarkup:
    """Mashhur joylar"""
    builder = InlineKeyboardBuilder()
    
    for loc in locations[:10]:  # max 10 ta
        name = loc.get(f"name_{language}", loc["name"])
        builder.row(
            InlineKeyboardButton(
                text=f"{loc.get('icon', '📍')} {name}",
                callback_data=f"popular:{loc['id']}"
            )
        )
    
    return builder.as_markup()
