"""| X | Trade Levels — Telegram bot (chat + Mini App). Asoschi: Sh. Shukhratovich"""
import logging
import os

from dotenv import load_dotenv
from telegram import (InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp,
                      Update, WebAppInfo)
from telegram.constants import ParseMode
from telegram.ext import (Application, CommandHandler, ContextTypes, MessageHandler,
                          PicklePersistence, filters)

import gann

load_dotenv()
TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip()

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)

NAME = "| X | Trade Levels"
FOUNDER = "Asoschi: Sh. Shukhratovich"
DISCLAIMER = "Darajalar geometrik hisob, kafolat emas. Moliyaviy maslahat emas."


def app_keyboard():
    if not WEBAPP_URL:
        return None
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("📈 Ilovani ochish", web_app=WebAppInfo(url=WEBAPP_URL))]])


def build_reply(text, scale):
    parsed = gann.parse_price(text)
    if not parsed:
        return None
    raw, price = parsed
    k = gann.pick_scale(price, scale)
    d = gann.decimals(raw, k)
    res, sup = gann.compute(price, k)

    def line(tag, c, v):
        pct = f"{(v / price - 1) * 100:+.2f}%"
        return f"{tag:<3} {c:<5} {v:>{d + 5}.{d}f} {pct:>8}"

    rows = []
    for i in range(4, -1, -1):
        rows.append(line(f"R{i + 1}", f"{gann.CONSTANTS[i][0]:.3f}", res[i]))
    rows.append(f"{'Narx':<9} {price:>{d + 5}.{d}f}")
    for i in range(5):
        rows.append(line(f"S{i + 1}", f"{gann.CONSTANTS[i][0]:.3f}", sup[i]))
    return (f"<b>{NAME}</b>\nNarx: <code>{raw}</code> (×{k})\n\n"
            f"<pre>{chr(10).join(rows)}</pre>\n<i>{DISCLAIMER}</i>")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.info("START HANDLER IS RUNNING")

    try:
        await update.message.reply_text(
            f"<b>{NAME}</b>\n\n"
            f"Joriy narxni yuboring (masalan <code>1.0850</code> yoki "
            f"<code>2650.5</code>), men 5 ta resistance va 5 ta support "
            f"darajasini hisoblab beraman.\n\n"
            "Buyruqlar: /scale, /help\n\n" + FOUNDER,
            parse_mode=ParseMode.HTML,
            reply_markup=app_keyboard(),
        )

        logging.info("START REPLY SENT SUCCESSFULLY")

    except Exception:
        logging.exception("START HANDLER ERROR")
        raise


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Narxni oddiy xabar qilib yuboring.\n\n"
        "/scale auto — narx kattaligiga qarab avtomatik (10 dan kichik narx ×10 000)\n"
        "/scale 1 — aksiya, indeks, kripto, oltin\n"
        "/scale 100 — JPY juftliklari\n"
        "/scale 10000 — EUR/USD kabi\n\n"
        "Formula: R = (√(P×k) + f)² ÷ k, S = (√(P×k) − f)² ÷ k, f = 0,125…0,625.\n" + FOUNDER,
        reply_markup=app_keyboard())


async def scale_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    current = context.user_data.get("scale", "auto")
    if not context.args:
        await update.message.reply_text(
            f"Hozirgi koʻpaytirgich: {current}. Oʻzgartirish: /scale auto | 1 | 100 | 10000")
        return
    value = context.args[0].lower()
    if value not in gann.SCALES:
        await update.message.reply_text("Notoʻgʻri qiymat. Variantlar: auto, 1, 100, 10000")
        return
    context.user_data["scale"] = value
    await update.message.reply_text(f"Koʻpaytirgich: {value}")


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = build_reply(update.message.text, context.user_data.get("scale", "auto"))
    if reply is None:
        await update.message.reply_text("Narxni son qilib yuboring, masalan 1.0850")
        return
    await update.message.reply_text(reply, parse_mode=ParseMode.HTML, reply_markup=app_keyboard())


async def post_init(app: Application):
    if WEBAPP_URL:
        await app.bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="Ilova", web_app=WebAppInfo(url=WEBAPP_URL)))


def main():
    persistence = PicklePersistence(filepath="xtl_data.pkl")
    app = Application.builder().token(TOKEN).persistence(persistence).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("scale", scale_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.run_polling()


if __name__ == "__main__":
    main()
