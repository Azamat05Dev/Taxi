"""
Admin xabar yuborish (Broadcast)
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import User, Driver
from bot.states.admin import BroadcastState
from bot.keyboards.admin import get_broadcast_keyboard
from bot.config import settings


router = Router(name="admin_broadcast")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_list


@router.message(F.text == "📢 Xabar yuborish")
async def show_broadcast_menu(message: Message):
    """Broadcast menyusi"""
    if not is_admin(message.from_user.id):
        return
    
    await message.answer(
        "📢 <b>Xabar yuborish</b>\n\n"
        "Kimga xabar yubormoqchisiz?",
        reply_markup=get_broadcast_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "broadcast:passengers")
async def broadcast_to_passengers(callback: CallbackQuery, state: FSMContext):
    """Yo'lovchilarga xabar"""
    if not is_admin(callback.from_user.id):
        return
    
    await callback.answer()
    await state.update_data(target="passengers")
    
    await callback.message.edit_text(
        "📢 <b>Barcha yo'lovchilarga xabar</b>\n\n"
        "Xabaringizni yozing:",
        parse_mode="HTML"
    )
    
    await state.set_state(BroadcastState.message)


@router.callback_query(F.data == "broadcast:drivers")
async def broadcast_to_drivers(callback: CallbackQuery, state: FSMContext):
    """Haydovchilarga xabar"""
    if not is_admin(callback.from_user.id):
        return
    
    await callback.answer()
    await state.update_data(target="drivers")
    
    await callback.message.edit_text(
        "📢 <b>Barcha haydovchilarga xabar</b>\n\n"
        "Xabaringizni yozing:",
        parse_mode="HTML"
    )
    
    await state.set_state(BroadcastState.message)


@router.message(BroadcastState.message)
async def process_broadcast_message(message: Message, state: FSMContext, session: AsyncSession):
    """Xabarni yuborish"""
    data = await state.get_data()
    target = data.get("target", "passengers")
    
    broadcast_text = message.text
    
    # Foydalanuvchilarni olish
    if target == "passengers":
        result = await session.execute(
            select(User).where(User.is_active == True, User.is_banned == False)
        )
        users = result.scalars().all()
        user_ids = [u.telegram_id for u in users]
    else:
        result = await session.execute(select(Driver))
        drivers = result.scalars().all()
        user_ids = [d.telegram_id for d in drivers]
    
    await state.clear()
    
    # Xabarni yuborish
    success = 0
    failed = 0
    
    status_msg = await message.answer(
        f"📢 Xabar yuborilmoqda... 0/{len(user_ids)}"
    )
    
    for i, user_id in enumerate(user_ids):
        try:
            await message.bot.send_message(
                user_id,
                f"📢 <b>E'lon</b>\n\n{broadcast_text}",
                parse_mode="HTML"
            )
            success += 1
        except Exception:
            failed += 1
        
        # Har 50 ta xabardan keyin status yangilash
        if (i + 1) % 50 == 0:
            try:
                await status_msg.edit_text(
                    f"📢 Xabar yuborilmoqda... {i + 1}/{len(user_ids)}"
                )
            except Exception:
                pass
    
    await status_msg.edit_text(
        f"✅ <b>Xabar yuborildi!</b>\n\n"
        f"📬 Muvaffaqiyatli: {success}\n"
        f"❌ Xatolik: {failed}",
        parse_mode="HTML"
    )
