
import os
import sys
import asyncio
import logging
import threading

from flask import Flask, request, abort
from telegram import Update, MenuButtonWebApp, WebAppInfo
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    PicklePersistence,
    filters,
)

# Loyiha papkasi
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.insert(0, BASE_DIR)

from dotenv import load_dotenv
load_dotenv()

import bot as telegram_bot

# Log sozlamalari
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

# Muhit o'zgaruvchilari
TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ["WEBAPP_URL"].strip()
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
WEBHOOK_URL = (
    os.environ["RENDER_EXTERNAL_URL"].rstrip("/")
    + "/telegram-webhook"
)

# Telegram bot ilovasini yaratish
tg_app = (
    Application.builder()
    .token(TOKEN)
    .persistence(
        PicklePersistence(filepath="xtl_data.pkl")
    )
    .build()
)

# Buyruqlar va xabarlar handlerlari
tg_app.add_handler(
    CommandHandler("start", telegram_bot.start)
)

tg_app.add_handler(
    CommandHandler("help", telegram_bot.help_cmd)
)

tg_app.add_handler(
    CommandHandler("scale", telegram_bot.scale_cmd)
)

tg_app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        telegram_bot.on_text,
    )
)

# Xatolarni logga yozish
async def error_handler(update, context):
    error = context.error
    logging.error(
        "UPDATE ERROR: %s",
        error,
        exc_info=(
            type(error),
            error,
            error.__traceback__,
        ),
    )

tg_app.add_error_handler(error_handler)

# Asinxron event loop
loop = asyncio.new_event_loop()
ready = threading.Event()
startup_error = []


async def startup():
    await tg_app.initialize()
    await tg_app.start()

    logging.info("UPDATE PROCESSOR RUNNING: %s", tg_app.running)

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

    logging.info("BOT STARTED SUCCESSFULLY")
    logging.info("WEBHOOK URL: %s", WEBHOOK_URL)


def run_bot():
    asyncio.set_event_loop(loop)

    try:
        loop.run_until_complete(startup())

    except Exception as error:
        startup_error.append(error)
        logging.exception("BOT STARTUP ERROR")

    finally:
        ready.set()

    if not startup_error:
        loop.run_forever()


threading.Thread(
    target=run_bot,
    daemon=True,
).start()

ready.wait(timeout=30)

# Flask server
flask_app = Flask(__name__)


@flask_app.get("/")
def home():
    return "X Trade Levels bot is running", 200


@flask_app.post("/telegram-webhook")
def telegram_webhook():

    # Webhook xavfsizlik tekshiruvi
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        abort(403)

    try:
        data = request.get_json(force=True)
        update = Update.de_json(data, tg_app.bot)

        logging.info(
            "TELEGRAM UPDATE RECEIVED: %s",
            update.update_id,
        )

        loop.call_soon_threadsafe(
            tg_app.update_queue.put_nowait,
            update,
        )

        return "OK", 200

    except Exception:
        logging.exception("WEBHOOK PROCESSING ERROR")
        return "ERROR", 500
