import os
import logging
import asyncio
from urllib.parse import urlparse
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
import aiohttp

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Xin chào! Mình là BaoLinkBot.\n"
        "Gửi link cần phân tích, mình sẽ tìm đường dẫn đích."
    )

async def resolve_url(session, url):
    try:
        async with session.get(
            url,
            allow_redirects=True,
            timeout=aiohttp.ClientTimeout(total=20)
        ) as response:
            return str(response.url)
    except Exception:
        return None

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not url.startswith(("http://", "https://")):
        await update.message.reply_text("Link không hợp lệ!")
        return

    await update.message.reply_text("Đang phân tích link...")

    try:
        async with aiohttp.ClientSession() as session:
            result = url

            for _ in range(10):
                new_url = await resolve_url(session, result)

                if not new_url or new_url == result:
                    break

                result = new_url

        await update.message.reply_text(
            f"Link ban đầu:\n{url}\n\n"
            f"Link tìm được:\n{result}"
        )

    except Exception as e:
        await update.message.reply_text(f"Lỗi: {e}")

def main():
    if not TOKEN:
        raise ValueError("Chưa cấu hình BOT_TOKEN")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link)
    )

    app.run_polling()

if __name__ == "__main__":
    main()
