"""
Xavfsizlik xizmati - SOS, jonli lokatsiya
"""
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from bot.database.models import User, Driver, Order
from bot.database.models.order import OrderStatus
from bot.config import settings


router = Router(name="safety")


def get_sos_keyboard(order_id: int, language: str = "uz") -> InlineKeyboardMarkup:
    """SOS tugmalari"""
    texts = {
        "uz": {
            "call_police": "🚔 Politsiyaga qo'ng'iroq",
            "call_support": "📞 Qo'llab-quvvatlash",
            "share_location": "📍 Joylashuvni ulashish",
            "cancel": "❌ Bekor qilish"
        },
        "ru": {
            "call_police": "🚔 Вызвать полицию",
            "call_support": "📞 Поддержка",
            "share_location": "📍 Поделиться локацией",
            "cancel": "❌ Отмена"
        },
        "kaa": {
            "call_police": "🚔 Politsiyaǵa qońıraw",
            "call_support": "📞 Járdem",
            "share_location": "📍 Ornıńızdı úlesiw",
            "cancel": "❌ Biykar etiw"
        }
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=t["call_police"], callback_data=f"sos:{order_id}:police"))
    builder.row(InlineKeyboardButton(text=t["call_support"], callback_data=f"sos:{order_id}:support"))
    builder.row(InlineKeyboardButton(text=t["share_location"], callback_data=f"sos:{order_id}:location"))
    builder.row(InlineKeyboardButton(text=t["cancel"], callback_data=f"sos:{order_id}:cancel"))
    return builder.as_markup()


@router.message(F.text.in_(["🆘 SOS", "🆘"]))
async def sos_button(message: Message, session: AsyncSession):
    """SOS tugmasi bosilganda"""
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Avval ro'yxatdan o'ting")
        return
    
    language = user.language
    
    # Faol buyurtmani topish
    order_result = await session.execute(
        select(Order).where(
            Order.passenger_id == user.id,
            Order.status.in_([OrderStatus.ACCEPTED, OrderStatus.DRIVER_ARRIVED, OrderStatus.IN_PROGRESS])
        ).order_by(Order.created_at.desc())
    )
    order = order_result.scalar_one_or_none()
    
    order_id = order.id if order else 0
    
    texts = {
        "uz": (
            "🆘 <b>XAVFSIZLIK</b>\n\n"
            "Agar xavf ostida bo'lsangiz, quyidagi tugmalardan birini bosing.\n\n"
            "⚠️ Soxta chaqiruvlar uchun jazolar qo'llaniladi!"
        ),
        "ru": (
            "🆘 <b>БЕЗОПАСНОСТЬ</b>\n\n"
            "Если вы в опасности, нажмите одну из кнопок ниже.\n\n"
            "⚠️ За ложные вызовы предусмотрены штрафы!"
        ),
        "kaa": (
            "🆘 <b>QÁWIPSIZLIK</b>\n\n"
            "Eger qáwip astında bolsańız, tómendegi túymelerden birin basıń.\n\n"
            "⚠️ Jalǵan shaqırıwlar ushın jazalar qollanıladı!"
        )
    }
    
    await message.answer(
        texts.get(language, texts["uz"]),
        reply_markup=get_sos_keyboard(order_id, language),
        parse_mode="HTML"
    )


@router.callback_query(F.data.regexp(r"sos:\d+:police"))
async def sos_police(callback: CallbackQuery, session: AsyncSession):
    """Politsiyaga xabar"""
    await callback.answer("🚔 Politsiyaga xabar yuborilmoqda...")
    
    order_id = int(callback.data.split(":")[1])
    
    # Adminlarga xabar yuborish
    for admin_id in settings.admin_list:
        try:
            await callback.bot.send_message(
                admin_id,
                f"🚨 <b>SOS SIGNAL!</b>\n\n"
                f"👤 Foydalanuvchi: {callback.from_user.full_name}\n"
                f"🆔 ID: {callback.from_user.id}\n"
                f"📋 Buyurtma: #{order_id}\n"
                f"⏰ Vaqt: {datetime.now().strftime('%H:%M:%S')}\n\n"
                f"🚔 POLITSIYA CHAQIRILDI!",
                parse_mode="HTML"
            )
        except Exception:
            pass
    
    await callback.message.edit_text(
        "🚔 <b>Politsiyaga xabar yuborildi!</b>\n\n"
        "Iltimos, joylashuvingizda turing.\n"
        "Politsiya: 102\n\n"
        "📞 Tez yordam: 103",
        parse_mode="HTML"
    )


@router.callback_query(F.data.regexp(r"sos:\d+:support"))
async def sos_support(callback: CallbackQuery, session: AsyncSession):
    """Qo'llab-quvvatlashga xabar"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    # Adminlarga xabar
    for admin_id in settings.admin_list:
        try:
            await callback.bot.send_message(
                admin_id,
                f"⚠️ <b>Yordam so'raldi</b>\n\n"
                f"👤 Foydalanuvchi: {callback.from_user.full_name}\n"
                f"🆔 ID: {callback.from_user.id}\n"
                f"📋 Buyurtma: #{order_id}\n\n"
                f"Foydalanuvchi bilan bog'laning!",
                parse_mode="HTML"
            )
        except Exception:
            pass
    
    await callback.message.edit_text(
        "📞 <b>Yordam so'rovi yuborildi!</b>\n\n"
        "Tez orada siz bilan bog'lanamiz.\n\n"
        f"📱 Qo'llab-quvvatlash: @{settings.support_username}",
        parse_mode="HTML"
    )


@router.callback_query(F.data.regexp(r"sos:\d+:location"))
async def sos_share_location(callback: CallbackQuery, session: AsyncSession):
    """Joylashuvni ulashish"""
    await callback.answer()
    
    await callback.message.edit_text(
        "📍 <b>Joylashuvingizni yuboring</b>\n\n"
        "Joylashuvingizni yuboring, biz uni xavfsizlik xizmatiga yuboramiz.",
        parse_mode="HTML"
    )


@router.callback_query(F.data.regexp(r"sos:\d+:cancel"))
async def sos_cancel(callback: CallbackQuery):
    """SOS bekor qilish"""
    await callback.answer()
    await callback.message.delete()
