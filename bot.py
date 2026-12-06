import os
import re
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

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
MAX_WAIT = 45


def valid_url(url):
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


async def resolve_browser(url):
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=["--no-sandbox"]
            )

            page = await browser.new_page()

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            start_url = page.url

            for _ in range(MAX_WAIT):
                await asyncio.sleep(1)

                current_url = page.url

                if current_url != start_url:
                    await browser.close()
                    return current_url

            title = await page.title()
            text = await page.locator("body").inner_text(
                timeout=5000
            )

            current_url = page.url
            await browser.close()

            return {
                "url": current_url,
                "title": title,
                "text": text[:2500]
            }

    except Exception as error:
        logging.warning("Browser error: %s", error)
        return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Xin chào! Mình là BaoLinkBot V3.\n\n"
        "Gửi link để mình phân tích bằng trình duyệt."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text("Link không hợp lệ!")
        return

    message
