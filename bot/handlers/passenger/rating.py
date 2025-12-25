"""
Reyting va sharh handlerlari
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.database.models import User, Driver, Order, Review
from bot.database.models.order import OrderStatus
from bot.states.passenger import ReviewState
from bot.keyboards.passenger import get_rating_keyboard, get_main_menu_keyboard
from bot.utils.i18n import t


router = Router(name="rating")


# Tez sharhlar
QUICK_TAGS = {
    "uz": ["Tozalik", "Xushmuomalalik", "Tezlik", "Xavfsiz haydash", "Yoqimli musiqa"],
    "ru": ["Чистота", "Вежливость", "Скорость", "Безопасное вождение", "Приятная музыка"],
    "kaa": ["Tazalıq", "Izzet", "Tezlik", "Qáwipsiz haydaw", "Jaqsı muzıka"]
}


def get_quick_tags_keyboard(language: str = "uz"):
    """Tez sharh tugmalari"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    tags = QUICK_TAGS.get(language, QUICK_TAGS["uz"])
    
    for i, tag in enumerate(tags):
        builder.add(InlineKeyboardButton(text=f"✓ {tag}", callback_data=f"tag:{i}"))
    
    builder.row(InlineKeyboardButton(text="⏭️ O'tkazib yuborish", callback_data="tag:skip"))
    builder.row(InlineKeyboardButton(text="✅ Saqlash", callback_data="tag:save"))
    builder.adjust(2)
    return builder.as_markup()


@router.callback_query(F.data.regexp(r"rating:\d"))
async def process_rating(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Baho qabul qilish"""
    await callback.answer()
    
    rating = int(callback.data.split(":")[1])
    
    # Foydalanuvchini olish
    result = await session.execute(
        select(User).where(User.telegram_id == callback.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        return
    
    language = user.language
    
    # Oxirgi yakunlangan buyurtmani topish
    order_result = await session.execute(
        select(Order).where(
            Order.passenger_id == user.id,
            Order.status == OrderStatus.COMPLETED
        ).order_by(Order.completed_at.desc())
    )
    order = order_result.scalar_one_or_none()
    
    if not order:
        await callback.message.edit_text("❌ Buyurtma topilmadi")
        return
    
    await state.update_data(
        rating=rating,
        order_id=order.id,
        driver_id=order.driver_id,
        language=language,
        selected_tags=[]
    )
    
    stars = "⭐" * rating
    
    texts = {
        "uz": f"Siz {stars} baho berdingiz!\n\nQo'shimcha sharh yozing yoki tez teglardan tanlang:",
        "ru": f"Вы поставили {stars}!\n\nНапишите отзыв или выберите быстрые теги:",
        "kaa": f"Siz {stars} baha berdińiz!\n\nQosımsha pikir jazıń yamasa tez teglerden tańlań:"
    }
    
    await callback.message.edit_text(
        texts.get(language, texts["uz"]),
        reply_markup=get_quick_tags_keyboard(language)
    )
    
    await state.set_state(ReviewState.comment)


@router.callback_query(ReviewState.comment, F.data.startswith("tag:"))
async def process_tag(callback: CallbackQuery, state: FSMContext):
    """Teg tanlash"""
    data = await state.get_data()
    language = data.get("language", "uz")
    
    action = callback.data.split(":")[1]
    
    if action == "skip":
        await callback.answer()
        await save_review(callback, state, None)
        return
    
    if action == "save":
        await callback.answer()
        tags = data.get("selected_tags", [])
        tag_names = [QUICK_TAGS[language][i] for i in tags]
        await save_review(callback, state, ", ".join(tag_names) if tag_names else None)
        return
    
    # Tegni qo'shish/olib tashlash
    tag_index = int(action)
    selected_tags = data.get("selected_tags", [])
    
    if tag_index in selected_tags:
        selected_tags.remove(tag_index)
        await callback.answer("❌ Olib tashlandi")
    else:
        selected_tags.append(tag_index)
        await callback.answer(f"✅ {QUICK_TAGS[language][tag_index]}")
    
    await state.update_data(selected_tags=selected_tags)


@router.message(ReviewState.comment)
async def process_review_comment(message: Message, state: FSMContext, session: AsyncSession):
    """Sharh matnini qabul qilish"""
    await save_review_with_comment(message, state, session, message.text)


async def save_review(callback: CallbackQuery, state: FSMContext, tags: str = None):
    """Sharhni saqlash (callback orqali)"""
    from bot.database.session import get_session
    
    data = await state.get_data()
    language = data.get("language", "uz")
    
    async with get_session() as session:
        # Foydalanuvchini olish
        result = await session.execute(
            select(User).where(User.telegram_id == callback.from_user.id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return
        
        # Sharh yaratish
        review = Review(
            order_id=data.get("order_id"),
            reviewer_id=user.id,
            reviewed_id=data.get("driver_id"),
            rating=data.get("rating", 5),
            tags=tags
        )
        
        session.add(review)
        
        # Haydovchi reytingini yangilash
        driver_result = await session.execute(
            select(Driver).where(Driver.id == data.get("driver_id"))
        )
        driver = driver_result.scalar_one_or_none()
        
        if driver:
            # O'rtacha reytingni hisoblash
            total_reviews = driver.total_trips or 1
            new_rating = ((driver.rating * (total_reviews - 1)) + data.get("rating", 5)) / total_reviews
            driver.rating = round(new_rating, 2)
        
        await session.commit()
    
    await state.clear()
    
    texts = {
        "uz": "✅ Rahmat sizning bahongiz uchun! ⭐",
        "ru": "✅ Спасибо за вашу оценку! ⭐",
        "kaa": "✅ Raxmet sizińi bahańız ushın! ⭐"
    }
    
    await callback.message.edit_text(texts.get(language, texts["uz"]))
    await callback.message.answer(
        "🚕 Asosiy menyu",
        reply_markup=get_main_menu_keyboard(language)
    )


async def save_review_with_comment(message: Message, state: FSMContext, session: AsyncSession, comment: str):
    """Sharh matn bilan saqlash"""
    data = await state.get_data()
    language = data.get("language", "uz")
    
    # Foydalanuvchini olish
    result = await session.execute(
        select(User).where(User.telegram_id == message.from_user.id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        return
    
    # Sharh yaratish
    review = Review(
        order_id=data.get("order_id"),
        reviewer_id=user.id,
        reviewed_id=data.get("driver_id"),
        rating=data.get("rating", 5),
        comment=comment
    )
    
    session.add(review)
    
    # Haydovchi reytingini yangilash
    driver_result = await session.execute(
        select(Driver).where(Driver.id == data.get("driver_id"))
    )
    driver = driver_result.scalar_one_or_none()
    
    if driver:
        total_reviews = driver.total_trips or 1
        new_rating = ((driver.rating * (total_reviews - 1)) + data.get("rating", 5)) / total_reviews
        driver.rating = round(new_rating, 2)
    
    await session.commit()
    await state.clear()
    
    texts = {
        "uz": "✅ Rahmat sizning sharhingiz uchun! ⭐",
        "ru": "✅ Спасибо за ваш отзыв! ⭐",
        "kaa": "✅ Raxmet sizińi pikir ushın! ⭐"
    }
    
    await message.answer(
        texts.get(language, texts["uz"]),
        reply_markup=get_main_menu_keyboard(language)
    )
