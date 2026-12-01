import os
import sys
import asyncio
import logging
import threading
from concurrent.futures import TimeoutError

from flask import Flask, request, abort
from telegram import Update, MenuButtonWebApp, WebAppInfo
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    PicklePersistence,
    filters,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.insert(0, BASE_DIR)

from dotenv import load_dotenv
load_dotenv()

import bot as telegram_bot

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ["WEBAPP_URL"].strip()
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
WEBHOOK_URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/") + "/telegram-webhook"

tg_app = (
    Application.builder()
    .token(TOKEN)
    .persistence(PicklePersistence(filepath="xtl_data.pkl"))
    .build()
)

tg_app.add_handler(CommandHandler("start", telegram_bot.start))
tg_app.add_handler(CommandHandler("help", telegram_bot.help_cmd))
tg_app.add_handler(CommandHandler("scale", telegram_bot.scale_cmd))
tg_app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, telegram_bot.on_text)
)

loop = asyncio.new_event_loop()
ready = threading.Event()
startup_error = []


async def startup():
    await tg_app.initialize()
    await tg_app.start()

    await tg_app.bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="Ilova",
            web_app=WebAppInfo(url=WEBAPP_URL),
        )
    )

    await tg_app.bot.set_webhook(
        url=WEBHOOK_URL,
        secret_token=WEBHOOK_SECRET,
    )


def run_bot():
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(startup())
    except Exception as error:
        startup_error.append(error)
    finally:
        ready.set()

    if not startup_error:
        loop.run_forever()


threading.Thread(target=run_bot, daemon=True).start()
ready.wait(timeout=30)

flask_app = Flask(__name__)


@flask_app.get("/")
def home():
    return "X Trade Levels bot is running", 200


@flask_app.post("/telegram-webhook")
def telegram_webhook():
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        abort(403)

    update = Update.de_json(request.get_json(force=True), tg_app.bot)

    future = asyncio.run_coroutine_threadsafe(
        tg_app.process_update(update),
        loop,
    )

    try:
        future.result(timeout=30)
    except TimeoutError:
        return "Processing timeout", 503

    return "OK", 200
