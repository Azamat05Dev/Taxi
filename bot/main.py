"""
🚕 Manzilden Manzilge - Taxi Bot
Main entry point - Botni ishga tushirish
"""
import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from bot.config import settings
from bot.database.session import init_db, close_db, async_session
from bot.handlers.passenger import get_passenger_router
from bot.handlers.driver import get_driver_router
from bot.handlers.admin import get_admin_router
from bot.handlers.common import get_common_router
from bot.services.geo import geo_service


# Logging sozlash
logging.basicConfig(level=logging.INFO)


class DatabaseMiddleware:
    """Database sessiya middleware"""
    
    async def __call__(self, handler, event, data):
        async with async_session() as session:
            data["session"] = session
            return await handler(event, data)


async def on_startup(bot: Bot):
    """Bot ishga tushganda"""
    logger.info("🚀 Bot ishga tushmoqda...")
    
    # Database yaratish
    await init_db()
    logger.info("✅ Database tayyor")
    
    # Bot ma'lumotlari
    bot_info = await bot.get_me()
    logger.info(f"🤖 Bot: @{bot_info.username}")
    
    # Admin larga xabar
    for admin_id in settings.admin_list:
        try:
            await bot.send_message(
                admin_id,
                "🟢 <b>Bot ishga tushdi!</b>\n\n"
                f"🤖 @{bot_info.username}\n"
                f"⏰ {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                parse_mode="HTML"
            )
        except Exception:
            pass


async def on_shutdown(bot: Bot):
    """Bot to'xtaganda"""
    logger.info("🔴 Bot to'xtatilmoqda...")
    
    # Geo servisni yopish
    await geo_service.close()
    
    # Database yopish
    await close_db()
    
    logger.info("👋 Bot to'xtatildi")


def setup_routers(dp: Dispatcher):
    """Routerlarni sozlash"""
    # Common router (cancel va boshqalar)
    dp.include_router(get_common_router())
    
    # Passenger router
    dp.include_router(get_passenger_router())
    
    # Driver router
    dp.include_router(get_driver_router())
    
    # Admin router
    dp.include_router(get_admin_router())


async def main():
    """Asosiy funksiya"""
    # .env faylini tekshirish
    env_file = Path(__file__).parent.parent / ".env"
    if not env_file.exists():
        logger.error("❌ .env fayli topilmadi!")
        logger.info("📝 .env.example faylidan nusxa oling va .env deb nomlang")
        logger.info("📝 BOT_TOKEN ni @BotFather dan oling")
        return
    
    # Token tekshirish
    if not settings.bot_token or settings.bot_token == "your_bot_token_here":
        logger.error("❌ BOT_TOKEN o'rnatilmagan!")
        logger.info("📝 .env faylida BOT_TOKEN ni to'g'ri kiriting")
        return
    
    # Bot yaratish
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Dispatcher yaratish
    dp = Dispatcher(storage=MemoryStorage())
    
    # Middleware qo'shish
    dp.update.middleware(DatabaseMiddleware())
    
    # Routerlarni sozlash
    setup_routers(dp)
    
    # Startup/Shutdown hodisalari
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    # Botni ishga tushirish
    logger.info("🚕 Manzilden Manzilge Bot")
    logger.info("=" * 40)
    
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Bot to'xtatildi (Ctrl+C)")
    except Exception as e:
        logger.error(f"❌ Xatolik: {e}")
