import asyncio
import logging
import os
from pathlib import Path
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
# На Render підстави свій публічний URL сервісу, наприклад: https://my-zombie-bot.onrender.com
PUBLIC_URL = os.getenv("PUBLIC_URL", "https://your-app.onrender.com").rstrip("/")
WEB_HOST = os.getenv("HOST", "0.0.0.0")
WEB_PORT = int(os.getenv("PORT", "8080"))

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"

dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    game_url = f"{PUBLIC_URL}/"

    inline_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔥 Відкрити міні-апп",
                    web_app=WebAppInfo(url=game_url),
                )
            ]
        ]
    )

    reply_kb = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="🏕️ Грати в міні-апп",
                    web_app=WebAppInfo(url=game_url),
                )
            ]
        ],
        resize_keyboard=True,
    )

    await message.answer(
        "Табір готовий до виживання. Тисни кнопку, щоб відкрити гру:",
        reply_markup=inline_kb,
    )
    await message.answer(
        "Кнопка запуску закріплена внизу.",
        reply_markup=reply_kb,
    )


@dp.message(F.web_app_data)
async def on_webapp_data(message: Message) -> None:
    await message.answer(f"Отримано дані з міні-аппу: {message.web_app_data.data}")


async def handle_index(request: web.Request) -> web.Response:
    if not INDEX_FILE.exists():
        return web.Response(status=404, text="index.html not found next to bot.py")
    return web.FileResponse(path=INDEX_FILE, headers={"Cache-Control": "no-cache"})


async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK")


async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/index.html", handle_index)
    app.router.add_get("/health", handle_health)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host=WEB_HOST, port=WEB_PORT)
    await site.start()
    logging.info("Web server started on http://%s:%s", WEB_HOST, WEB_PORT)
    return runner


async def main() -> None:
    runner = await start_web_server()
    bot = Bot(token=BOT_TOKEN)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())