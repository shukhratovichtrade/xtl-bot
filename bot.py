
"""| X | Trade Levels — Telegram bot (chat + Mini App).
AI News Analyzer: Make.com + Gemini.
Asoschisi: Sh. Shukhratovich
"""

import logging
import os
import json
import httpx

from dotenv import load_dotenv
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Update,
    WebAppInfo,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PicklePersistence,
    filters,
)

import gann


# =========================================================
# SOZLAMALAR
# =========================================================

load_dotenv()

TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip()
MAKE_WEBHOOK_URL = os.environ.get("MAKE_WEBHOOK_URL", "").strip()

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(message)s",
    level=logging.INFO,
)

# Token va HTTP so'rovlar loglarda ko'rinmasligi uchun
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

NAME = "| X | Trade Levels"
FOUNDER = "Asoschi: Sh. Shukhratovich"

DISCLAIMER = (
    "Darajalar geometrik hisob, kafolat emas. "
    "Moliyaviy maslahat emas."
)


# =========================================================
# MINI APP TUGMASI
# =========================================================

def app_keyboard():
    if not WEBAPP_URL:
        return None

    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "📈 Ilovani ochish",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )


# =========================================================
# GANN HISOBLASH
# =========================================================

def build_reply(text, scale):
    parsed = gann.parse_price(text)

    if not parsed:
        return None

    raw, price = parsed
    k = gann.pick_scale(price, scale)
    d = gann.decimals(raw, k)

    res, sup = gann.compute(price, k)

    def line(tag, coefficient, value):
        pct = f"{(value / price - 1) * 100:+.2f}%"

        return (
            f"{tag:<3} "
            f"{coefficient:<5} "
            f"{value:>{d + 5}.{d}f} "
            f"{pct:>8}"
        )

    rows = []

    for i in range(4, -1, -1):
        rows.append(
            line(
                f"R{i + 1}",
                f"{gann.CONSTANTS[i][0]:.3f}",
                res[i],
            )
        )

    rows.append(
        f"{'Narx':<9} {price:>{d + 5}.{d}f}"
    )

    for i in range(5):
        rows.append(
            line(
                f"S{i + 1}",
                f"{gann.CONSTANTS[i][0]:.3f}",
                sup[i],
            )
        )

    return (
        f"<b>{NAME}</b>\n"
        f"Narx: <code>{raw}</code> (×{k})\n\n"
        f"<pre>{chr(10).join(rows)}</pre>\n"
        f"<i>{DISCLAIMER}</i>"
    )


# =========================================================
# START
# =========================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    logging.info("START HANDLER IS RUNNING")

    await update.message.reply_text(
        f"<b>{NAME}</b>\n\n"
        "Joriy narxni yuboring (masalan "
        "<code>1.0850</code> yoki <code>2650.5</code>), "
        "men 5 ta resistance va 5 ta support darajasini "
        "hisoblab beraman.\n\n"
        "📰 Yangiliklarni AI yordamida tahlil qilish: /news\n\n"
        "Buyruqlar: /scale, /help, /news\n\n"
        f"{FOUNDER}",
        parse_mode=ParseMode.HTML,
        reply_markup=app_keyboard(),
    )

    logging.info("START REPLY SENT SUCCESSFULLY")


# =========================================================
# HELP
# =========================================================

async def help_cmd(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    await update.message.reply_text(
        "📌 <b>BOT BUYRUQLARI</b>\n\n"
        "Narx yuboring — Gann darajalarini hisoblaydi.\n\n"
        "/scale auto — avtomatik ko‘paytirgich\n"
        "/scale 1 — aksiya, indeks, kripto, oltin\n"
        "/scale 100 — JPY juftliklari\n"
        "/scale 10000 — EUR/USD kabi juftliklar\n\n"
        "/news — AI News Analyzer\n"
        "/cancel — AI tahlil rejimini bekor qilish\n\n"
        "<b>Gann formulasi:</b>\n"
        "R = (√(P×k) + f)² ÷ k\n"
        "S = (√(P×k) − f)² ÷ k\n"
        "f = 0,125…0,625\n\n"
        f"{FOUNDER}",
        parse_mode=ParseMode.HTML,
        reply_markup=app_keyboard(),
    )


# =========================================================
# SCALE
# =========================================================

async def scale_cmd(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    current = context.user_data.get("scale", "auto")

    if not context.args:
        await update.message.reply_text(
            f"Hozirgi ko‘paytirgich: {current}.\n"
            "O‘zgartirish: /scale auto | 1 | 100 | 10000"
        )
        return

    value = context.args[0].lower()

    if value not in gann.SCALES:
        await update.message.reply_text(
            "Noto‘g‘ri qiymat.\n"
            "Variantlar: auto, 1, 100, 10000"
        )
        return

    context.user_data["scale"] = value

    await update.message.reply_text(
        f"Ko‘paytirgich muvaffaqiyatli o‘zgartirildi: {value}"
    )


# =========================================================
# AI NEWS ANALYZER
# =========================================================

async def news_cmd(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not MAKE_WEBHOOK_URL:
        await update.message.reply_text(
            "❌ AI News Analyzer hozir sozlanmagan.\n"
            "Administrator MAKE_WEBHOOK_URL sozlamasini tekshirishi kerak."
        )
        return

    context.user_data["awaiting_news"] = True

    await update.message.reply_text(
        "📰 <b>AI NEWS ANALYZER</b>\n\n"
        "Tahlil qilinadigan iqtisodiy yangilikni yuboring.\n\n"
        "<b>Masalan:</b>\n"
        "<code>US CPI | Actual: 3.1% | Forecast: 3.0% | Previous: 2.9%</code>\n\n"
        "Yoki yangilik haqida batafsil ma’lumot yuboring.\n\n"
        "Gemini AI USD, XAUUSD (Gold) va NAS100 "
        "bozorlariga ehtimoliy ta’sirni tahlil qiladi.\n\n"
        "Bekor qilish: /cancel",
        parse_mode=ParseMode.HTML,
    )


async def cancel_cmd(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.pop("awaiting_news", None)

    await update.message.reply_text(
        "AI News Analyzer rejimi bekor qilindi.\n"
        "Narx yuborib Gann hisoblashni davom ettirishingiz mumkin."
    )


async def analyze_news(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    news_text: str,
):
    status = await update.message.reply_text(
        "⏳ <b>Gemini AI tahlil qilmoqda...</b>\n\n"
        "Iltimos, biroz kuting.",
        parse_mode=ParseMode.HTML,
    )

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                MAKE_WEBHOOK_URL,
                json={
                    "news": news_text,
                },
            )

            response.raise_for_status()

            result = json.loads(response.text, strict=False)

        if not isinstance(result, dict):
            raise ValueError("Make.com noto‘g‘ri javob qaytardi.")

        if result.get("success") is not True:
            raise ValueError("Make.com tahlilni bajara olmadi.")

        analysis = result.get("analysis")

        if not isinstance(analysis, str) or not analysis.strip():
            raise ValueError("Gemini tahlili bo‘sh qaytdi.")

        await status.delete()

        # Telegram xabar limiti uchun bo'lib yuborish
        analysis = analysis.strip()

        for start_index in range(0, len(analysis), 4000):
            part = analysis[start_index:start_index + 4000]

            await update.message.reply_text(part)

    except httpx.TimeoutException:
        logging.exception("AI NEWS TIMEOUT")

        await status.edit_text(
            "⏰ Gemini javob berishi uchun ko‘p vaqt ketdi.\n"
            "Iltimos, keyinroq qayta urinib ko‘ring."
        )

    except Exception:
        logging.exception("AI NEWS ANALYZER ERROR")

        await status.edit_text(
            "❌ Tahlil vaqtida xatolik yuz berdi.\n\n"
            "Make.com scenario va Gemini API sozlamalarini "
            "tekshirib, qayta urinib ko‘ring."
        )


# =========================================================
# MATNLI XABARLAR
# =========================================================

async def on_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    message = update.message.text.strip()

    # Avval AI News Analyzer rejimini tekshiramiz
    if context.user_data.get("awaiting_news"):
        context.user_data.pop("awaiting_news", None)

        await analyze_news(
            update,
            context,
            message,
        )
        return

    # Oddiy Gann hisoblash
    reply = build_reply(
        message,
        context.user_data.get("scale", "auto"),
    )

    if reply is None:
        await update.message.reply_text(
            "❗ Narxni son ko‘rinishida yuboring.\n"
            "Masalan: 1.0850 yoki 2650.5\n\n"
            "Iqtisodiy yangilik tahlili uchun /news buyrug‘ini yuboring."
        )
        return

    await update.message.reply_text(
        reply,
        parse_mode=ParseMode.HTML,
        reply_markup=app_keyboard(),
    )


# =========================================================
# MINI APP MENU BUTTON
# =========================================================

async def post_init(app: Application):
    if WEBAPP_URL:
        await app.bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="Ilova",
                web_app=WebAppInfo(url=WEBAPP_URL),
            )
        )


# =========================================================
# POLLING MODE — LOCAL TEST UCHUN
# Render webhook rejimida bu funksiya chaqirilmaydi.
# =========================================================

def main():
    persistence = PicklePersistence(
        filepath="xtl_data.pkl"
    )

    app = (
        Application.builder()
        .token(TOKEN)
        .persistence(persistence)
        .post_init(post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("scale", scale_cmd))
    app.add_handler(CommandHandler("news", news_cmd))
    app.add_handler(CommandHandler("cancel", cancel_cmd))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            on_text,
        )
    )

    app.run_polling()


if __name__ == "__main__":
    main()
