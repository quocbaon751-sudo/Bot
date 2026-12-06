import os
import asyncio
import logging
from urllib.parse import urlparse

from playwright.async_api import async_playwright
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

TOKEN = os.getenv("BOT_TOKEN")
MAX_WAIT = 45


def valid_url(url):
    try:
        parsed = urlparse(url)
        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
        )
    except Exception:
        return False


async def resolve_browser(url):
    browser = None

    try:
        async with async_playwright() as p:

            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu"
                ]
            )

            page = await browser.new_page(
                user_agent=(
                    "Mozilla/5.0 (Linux; Android 10) "
                    "AppleWebKit/537.36 "
                    "Chrome/120.0.0.0 Mobile Safari/537.36"
                )
            )

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            start_url = page.url

            for _ in range(MAX_WAIT):
                await asyncio.sleep(1)

                if page.url != start_url:
                    return {
                        "redirect": page.url
                    }

            title = await page.title()

            try:
                text = await page.locator("body").inner_text(
                    timeout=10000
                )
            except Exception:
                text = "Không đọc được nội dung trang."

            return {
                "url": page.url,
                "title": title,
                "text": text[:2500]
            }

    except Exception as error:
        logging.exception("Browser error")

        return {
            "error": (
                f"{type(error).__name__}: {error}"
            )
        }

    finally:
        if browser:
            try:
                await browser.close()
            except Exception:
                pass


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "Xin chào! Mình là BaoLinkBot V3.\n\n"
        "Gửi link để mình phân tích bằng trình duyệt."
    )


async def handle_link(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text(
            "❌ Link không hợp lệ!"
        )
        return

    message = await update.message.reply_text(
        "🌐 Đang mở trình duyệt và phân tích..."
    )

    result = await resolve_browser(url)

    if not isinstance(result, dict):
        await message.edit_text(
            "❌ Không nhận được kết quả."
        )
        return

    if "error" in result:
        await message.edit_text(
            "❌ Lỗi mở trình duyệt:\n\n"
            + result["error"][:3000]
        )
        return

    if "redirect" in result:
        await message.edit_text(
            "✅ Phát hiện chuyển hướng:\n\n"
            + result["redirect"]
        )
        return

    await message.edit_text(
        "🔎 Chưa tìm thấy link cuối.\n\n"
        f"Tiêu đề: {result['title']}\n\n"
        f"Nội dung trang:\n{result['text']}\n\n"
        f"Link hiện tại:\n{result['url']}"
    )


async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):
    logging.exception(
        "Telegram error",
        exc_info=context.error
    )


def main():
    if not TOKEN:
        raise ValueError(
            "Thiếu BOT_TOKEN trong Env Vars"
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_link
        )
    )

    app.add_error_handler(error_handler)

    logging.info("BaoLinkBot V3 đang khởi động...")

    app.run_polling()


if __name__ == "__main__":
    main()
