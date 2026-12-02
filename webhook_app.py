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
    TypeHandler,
    filters,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
sys.path.insert(0, BASE_DIR)

from dotenv import load_dotenv
load_dotenv()

import bot as telegram_bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
# Token logga tushib qolmasligi uchun
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ["WEBAPP_URL"].strip()
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
WEBHOOK_URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/") + "/telegram-webhook"

flask_app = Flask(__name__)

# Bot FAQAT xizmat koʻrsatayotgan jarayon ichida ishga tushadi (fork dan keyin).
state = {"pid": None, "app": None, "loop": None}
lock = threading.Lock()


async def log_update(update, context):
    logging.info("PROCESSING UPDATE: %s", update.update_id)


async def error_handler(update, context):
    error = context.error
    logging.error("UPDATE ERROR: %s", error, exc_info=(type(error), error, error.__traceback__))


def build_app():
    app = (
        Application.builder()
        .token(TOKEN)
        .persistence(PicklePersistence(filepath="xtl_data.pkl"))
        .build()
    )
    app.add_handler(TypeHandler(Update, log_update), group=-1)
    app.add_handler(CommandHandler("start", telegram_bot.start))
    app.add_handler(CommandHandler("help", telegram_bot.help_cmd))
    app.add_handler(CommandHandler("scale", telegram_bot.scale_cmd))

   # AI News Analyzer
    app.add_handler(CommandHandler("news", telegram_bot.news_cmd))
    app.add_handler(CommandHandler("cancel", telegram_bot.cancel_cmd))

   # Oddiy matnli xabarlar
    app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        telegram_bot.on_text
    )
)
    app.add_error_handler(error_handler)
    return app


async def startup(app):
    await app.initialize()
    await app.start()
    logging.info("UPDATE PROCESSOR RUNNING: %s (pid %s)", app.running, os.getpid())
    await app.bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(text="Ilova", web_app=WebAppInfo(url=WEBAPP_URL))
    )
    await app.bot.set_webhook(url=WEBHOOK_URL, secret_token=WEBHOOK_SECRET)
    logging.info("BOT STARTED SUCCESSFULLY, WEBHOOK URL: %s", WEBHOOK_URL)


def ensure_started():
    """Bot hozirgi jarayonda ishlamayotgan boʻlsa, ishga tushiradi."""
    with lock:
        if state["pid"] == os.getpid() and state["app"] is not None:
            return state["app"], state["loop"]

        loop = asyncio.new_event_loop()
        app = build_app()
        ready = threading.Event()
        errors = []

        def runner():
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(startup(app))
            except Exception as error:
                errors.append(error)
                logging.exception("BOT STARTUP ERROR")
            finally:
                ready.set()
            if not errors:
                loop.run_forever()

        threading.Thread(target=runner, daemon=True).start()
        ready.wait(timeout=30)
        if errors or not ready.is_set():
            raise RuntimeError("Bot ishga tushmadi")

        state.update(pid=os.getpid(), app=app, loop=loop)
        return app, loop


@flask_app.get("/")
def home():
    try:
        ensure_started()
    except Exception:
        logging.exception("ENSURE STARTED ERROR")
    return "X Trade Levels bot is running", 200


@flask_app.post("/telegram-webhook")
def telegram_webhook():
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        abort(403)
    try:
        app, loop = ensure_started()
        update = Update.de_json(request.get_json(force=True), app.bot)
        logging.info("TELEGRAM UPDATE RECEIVED: %s", update.update_id)
        loop.call_soon_threadsafe(app.update_queue.put_nowait, update)
        return "OK", 200
    except Exception:
        logging.exception("WEBHOOK PROCESSING ERROR")
        return "ERROR", 500
