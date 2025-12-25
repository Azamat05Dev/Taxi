"""
Buyurtmani bekor qilish handlerlari - To'liq versiya
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from bot.database.models import User, Driver, Order
from bot.database.models.order import OrderStatus
from bot.keyboards.passenger import get_main_menu_keyboard
from bot.keyboards.driver import get_driver_main_menu
from bot.services.cancel import cancel_service, CancelFeeType
from bot.config import settings


router = Router(name="cancel")


def get_cancel_reason_keyboard(is_driver: bool = False, language: str = "uz"):
    """Bekor qilish sabablari"""
    reasons_passenger = {
        "uz": [
            ("🚶 Boshqa transport topdim", "cancel_reason:other_transport"),
            ("⏰ Uzoq kutish", "cancel_reason:long_wait"),
            ("💰 Narx qimmat", "cancel_reason:price"),
            ("🔄 Fikrimni o'zgartirdim", "cancel_reason:changed_mind"),
            ("📍 Xato manzil", "cancel_reason:wrong_address")
        ],
        "ru": [
            ("🚶 Нашёл другой транспорт", "cancel_reason:other_transport"),
            ("⏰ Долгое ожидание", "cancel_reason:long_wait"),
            ("💰 Дорого", "cancel_reason:price"),
            ("🔄 Передумал", "cancel_reason:changed_mind"),
            ("📍 Неверный адрес", "cancel_reason:wrong_address")
        ],
        "kaa": [
            ("🚶 Basqa transport taptım", "cancel_reason:other_transport"),
            ("⏰ Uzaq kútiw", "cancel_reason:long_wait"),
            ("💰 Baha qımmat", "cancel_reason:price"),
            ("🔄 Pikrimdi ózgerttim", "cancel_reason:changed_mind"),
            ("📍 Qáte manzil", "cancel_reason:wrong_address")
        ]
    }
    
    reasons_driver = {
        "uz": [
            ("🚗 Texnik nosozlik", "cancel_reason:car_problem"),
            ("📍 Juda uzoq", "cancel_reason:too_far"),
            ("⏰ Shaxsiy sabab", "cancel_reason:personal"),
            ("🚨 Favqulodda holat", "cancel_reason:emergency")
        ],
        "ru": [
            ("🚗 Техническая проблема", "cancel_reason:car_problem"),
            ("📍 Слишком далеко", "cancel_reason:too_far"),
            ("⏰ Личные причины", "cancel_reason:personal"),
            ("🚨 Экстренная ситуация", "cancel_reason:emergency")
        ],
        "kaa": [
            ("🚗 Texnik máselesi", "cancel_reason:car_problem"),
            ("📍 Juda alıs", "cancel_reason:too_far"),
            ("⏰ Shaxsıy sebep", "cancel_reason:personal"),
            ("🚨 Favqulodda jaǵday", "cancel_reason:emergency")
        ]
    }
    
    builder = InlineKeyboardBuilder()
    reasons = reasons_driver.get(language, reasons_driver["uz"]) if is_driver else reasons_passenger.get(language, reasons_passenger["uz"])
    
    for text, callback in reasons:
        builder.row(InlineKeyboardButton(text=text, callback_data=callback))
    
    back_text = {"uz": "⬅️ Orqaga", "ru": "⬅️ Назад", "kaa": "⬅️ Artqa"}
    builder.row(InlineKeyboardButton(text=back_text.get(language, "⬅️ Orqaga"), callback_data="cancel_flow:back"))
    return builder.as_markup()


def get_cancel_confirm_keyboard(order_id: int, language: str = "uz"):
    """Bekor qilish tasdiqlash"""
    texts = {
        "uz": {"yes": "✅ Ha, bekor qilish", "no": "❌ Yo'q, davom etish"},
        "ru": {"yes": "✅ Да, отменить", "no": "❌ Нет, продолжить"},
        "kaa": {"yes": "✅ Awa, biykar etiw", "no": "❌ Yaq, dawam etiw"}
    }
    t = texts.get(language, texts["uz"])
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t["yes"], callback_data=f"cancel_confirm:{order_id}:yes"),
        InlineKeyboardButton(text=t["no"], callback_data=f"cancel_confirm:{order_id}:no")
    )
    return builder.as_markup()


# ==================== YO'LOVCHI BEKOR QILISH ====================

@router.callback_query(F.data.regexp(r"order:\d+:cancel"))
async def passenger_start_cancel(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Yo'lovchi bekor qilish boshlash"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    # Buyurtmani topish
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        await callback.message.edit_text("❌ Buyurtma topilmadi")
        return
    
    # Foydalanuvchi tilini olish
    user_result = await session.execute(
        select(User).where(User.telegram_id == callback.from_user.id)
    )
    user = user_result.scalar_one_or_none()
    language = user.language if user else "uz"
    
    # Bekor qilish mumkinligini tekshirish
    cancel_result = cancel_service.can_passenger_cancel(order)
    
    if not cancel_result.allowed:
        await callback.message.edit_text(cancel_result.message)
        return
    
    # State saqlash
    await state.update_data(
        cancel_order_id=order_id, 
        language=language, 
        is_driver=False,
        fee_amount=cancel_result.fee_amount,
        fee_type=cancel_result.fee_type.value
    )
    
    # Tasdiqlash yoki sabab so'rash
    if cancel_result.fee_type == CancelFeeType.FREE:
        # Bepul - darhol sabab so'rash
        await callback.message.edit_text(
            "❓ Bekor qilish sababini tanlang:",
            reply_markup=get_cancel_reason_keyboard(False, language)
        )
    else:
        # To'lov bor - avval ogohlantirish
        text, _ = cancel_service.get_cancel_confirmation_text(order, False, language)
        await callback.message.edit_text(
            text,
            reply_markup=get_cancel_confirm_keyboard(order_id, language)
        )


@router.callback_query(F.data.regexp(r"cancel_confirm:\d+:yes"))
async def passenger_confirm_cancel(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Yo'lovchi bekor qilishni tasdiqladi"""
    await callback.answer()
    
    data = await state.get_data()
    language = data.get("language", "uz")
    
    await callback.message.edit_text(
        "❓ Bekor qilish sababini tanlang:",
        reply_markup=get_cancel_reason_keyboard(data.get("is_driver", False), language)
    )


@router.callback_query(F.data.regexp(r"cancel_confirm:\d+:no"))
async def passenger_reject_cancel(callback: CallbackQuery, state: FSMContext):
    """Yo'lovchi bekor qilishdan voz kechdi"""
    await callback.answer("✅ Buyurtma davom etmoqda")
    await state.clear()
    await callback.message.delete()


@router.callback_query(F.data.startswith("cancel_reason:"))
async def process_cancel_reason(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Bekor qilish sababini qabul qilish va bajarish"""
    await callback.answer()
    
    reason = callback.data.split(":")[1]
    data = await state.get_data()
    order_id = data.get("cancel_order_id")
    language = data.get("language", "uz")
    is_driver = data.get("is_driver", False)
    
    if not order_id:
        await callback.message.delete()
        return
    
    # Buyurtmani topish
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        await callback.message.edit_text("❌ Buyurtma topilmadi")
        return
    
    # Bekor qilishni bajarish
    success, message = await cancel_service.process_cancellation(
        session=session,
        order=order,
        cancelled_by="driver" if is_driver else "passenger",
        reason=reason
    )
    
    if not success:
        await callback.message.edit_text(message)
        return
    
    # To'lov haqida xabar
    fee_amount = data.get("fee_amount", 0)
    fee_type = data.get("fee_type", "free")
    
    if fee_type == "free":
        cancel_msg = {
            "uz": "✅ Buyurtma bekor qilindi.",
            "ru": "✅ Заказ отменён.",
            "kaa": "✅ Buyırtpa biykar etildi."
        }
    elif fee_type == "partial":
        cancel_msg = {
            "uz": f"✅ Buyurtma bekor qilindi.\n💰 To'lov: {fee_amount:,} so'm",
            "ru": f"✅ Заказ отменён.\n💰 Списано: {fee_amount:,} сум",
            "kaa": f"✅ Buyırtpa biykar etildi.\n💰 Tólem: {fee_amount:,} som"
        }
    else:
        cancel_msg = {
            "uz": f"✅ Buyurtma bekor qilindi.\n💰 To'liq to'lov: {fee_amount:,} so'm",
            "ru": f"✅ Заказ отменён.\n💰 Полная оплата: {fee_amount:,} сум",
            "kaa": f"✅ Buyırtpa biykar etildi.\n💰 Tolıq tólem: {fee_amount:,} som"
        }
    
    await callback.message.edit_text(cancel_msg.get(language, cancel_msg["uz"]))
    
    # Boshqa tarafga xabar yuborish
    if is_driver and order.passenger_id:
        passenger_result = await session.execute(
            select(User).where(User.id == order.passenger_id)
        )
        passenger = passenger_result.scalar_one_or_none()
        if passenger:
            try:
                notify_msg = {
                    "uz": "😔 Afsuski, haydovchi buyurtmani bekor qildi.\n\nYangi buyurtma berishingiz mumkin.",
                    "ru": "😔 К сожалению, водитель отменил заказ.\n\nВы можете сделать новый заказ.",
                    "kaa": "😔 Ápsuski, haydawshı buyırtpanı biykar etti.\n\nJańa buyırtpa beriwińiz múmkin."
                }
                await callback.bot.send_message(
                    passenger.telegram_id,
                    notify_msg.get(passenger.language, notify_msg["uz"]),
                    reply_markup=get_main_menu_keyboard(passenger.language)
                )
            except Exception:
                pass
    
    elif not is_driver and order.driver_id:
        driver_result = await session.execute(
            select(Driver).where(Driver.id == order.driver_id)
        )
        driver = driver_result.scalar_one_or_none()
        if driver:
            try:
                notify_msg = {
                    "uz": f"❌ Yo'lovchi buyurtmani bekor qildi.\n\n💰 Kompensatsiya: {fee_amount:,} so'm" if fee_amount > 0 else "❌ Yo'lovchi buyurtmani bekor qildi.",
                    "ru": f"❌ Пассажир отменил заказ.\n\n💰 Компенсация: {fee_amount:,} сум" if fee_amount > 0 else "❌ Пассажир отменил заказ.",
                    "kaa": f"❌ Jolovshı buyırtpanı biykar etti.\n\n💰 Kompensaciya: {fee_amount:,} som" if fee_amount > 0 else "❌ Jolovshı buyırtpanı biykar etti."
                }
                await callback.bot.send_message(
                    driver.telegram_id,
                    notify_msg.get(driver.language, notify_msg["uz"]),
                    reply_markup=get_driver_main_menu(driver.language, driver.is_online)
                )
            except Exception:
                pass
    
    await state.clear()
    
    # Asosiy menyuga qaytish
    if is_driver:
        driver_result = await session.execute(
            select(Driver).where(Driver.telegram_id == callback.from_user.id)
        )
        driver = driver_result.scalar_one_or_none()
        await callback.message.answer(
            "🚕 Asosiy menyu",
            reply_markup=get_driver_main_menu(language, driver.is_online if driver else False)
        )
    else:
        await callback.message.answer(
            "🚕 Asosiy menyu",
            reply_markup=get_main_menu_keyboard(language)
        )


@router.callback_query(F.data == "cancel_flow:back")
async def cancel_back(callback: CallbackQuery, state: FSMContext):
    """Bekor qilishdan qaytish"""
    await callback.answer()
    await state.clear()
    await callback.message.delete()


# ==================== HAYDOVCHI BEKOR QILISH ====================

@router.callback_query(F.data.regexp(r"driver_order:\d+:cancel"))
async def driver_start_cancel(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Haydovchi bekor qilish boshlash"""
    await callback.answer()
    
    order_id = int(callback.data.split(":")[1])
    
    # Buyurtmani topish
    result = await session.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        await callback.message.edit_text("❌ Buyurtma topilmadi")
        return
    
    # Haydovchi tilini olish
    driver_result = await session.execute(
        select(Driver).where(Driver.telegram_id == callback.from_user.id)
    )
    driver = driver_result.scalar_one_or_none()
    language = driver.language if driver else "uz"
    
    # Bekor qilish mumkinligini tekshirish
    cancel_result = cancel_service.can_driver_cancel(order)
    
    if not cancel_result.allowed:
        await callback.message.edit_text(cancel_result.message)
        return
    
    await state.update_data(
        cancel_order_id=order_id, 
        language=language, 
        is_driver=True,
        fee_amount=0,
        fee_type="free"
    )
    
    # Ogohlantirish bilan tasdiqlash
    text, _ = cancel_service.get_cancel_confirmation_text(order, True, language)
    await callback.message.edit_text(
        text,
        reply_markup=get_cancel_confirm_keyboard(order_id, language)
    )


@router.callback_query(F.data.regexp(r"driver_order:\d+:reject"))
async def driver_reject_new_order(callback: CallbackQuery, session: AsyncSession):
    """Haydovchi yangi buyurtmani rad etish (qabul qilmasdan)"""
    await callback.answer("❌ Rad etildi")
    
    # Bu yerda faqat xabarni o'chirish, buyurtma hali tayinlanmagan
    await callback.message.delete()
