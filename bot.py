import os
import re
import asyncio
import logging
from urllib.parse import urljoin, urlparse, unquote
from html.parser import HTMLParser

import aiohttp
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
MAX_REDIRECTS = 10


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "meta":
            if attrs.get("http-equiv", "").lower() == "refresh":
                content = attrs.get("content", "")
                match = re.search(
                    r"url\s*=\s*['\"]?([^'\"]+)",
                    content,
                    re.I
                )
                if match:
                    self.links.append(match.group(1))

        if tag == "a":
            href = attrs.get("href")
            if href:
                self.links.append(href)


def find_js_urls(html):
    patterns = [
        r'window\.location\.href\s*=\s*["\']([^"\']+)',
        r'window\.location\s*=\s*["\']([^"\']+)',
        r'location\.href\s*=\s*["\']([^"\']+)',
        r'location\.replace\(["\']([^"\']+)',
        r'location\.assign\(["\']([^"\']+)',
    ]

    found = []

    for pattern in patterns:
        found.extend(re.findall(pattern, html, re.I))

    return found


def valid_url(url):
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


async def resolve(session, url):
    try:
        async with session.get(
            url,
            allow_redirects=True,
            timeout=aiohttp.ClientTimeout(total=20)
        ) as response:

            final_url = str(response.url)
            html = await response.text(errors="ignore")

            parser = LinkParser()
            parser.feed(html)

            candidates = parser.links + find_js_urls(html)

            for candidate in candidates:
                candidate = unquote(candidate.strip())
                candidate = urljoin(final_url, candidate)

                if valid_url(candidate) and candidate != final_url:
                    return candidate

            return final_url

    except Exception as error:
        logging.warning("Resolve error: %s", error)
        return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Xin chào! Mình là BaoLinkBot.\n\n"
        "Gửi link để mình phân tích và tìm đường dẫn đích."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text("Link không hợp lệ!")
        return

    message = await update.message.reply_text(
        "🔎 Đang phân tích đường dẫn..."
    )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 10) "
            "AppleWebKit/537.36 Chrome/120 Safari/537.36"
        )
    }

    try:
        async with aiohttp.ClientSession(headers=headers) as session:

            current = url
            visited = {current}

            for _ in range(MAX_REDIRECTS):
                result = await resolve(session, current)

                if not result or result in visited:
                    break

                visited.add(result)
                current = result

        if current != url:
            text = (
                "✅ Đã tìm thấy đường dẫn:\n\n"
                f"{current}"
            )
        else:
            text = (
                "⚠️ Chưa tìm được link đích.\n\n"
                "Trang có thể yêu cầu JavaScript, "
                "đếm ngược hoặc tương tác trình duyệt.\n\n"
                f"Link hiện tại:\n{current}"
            )

        await message.edit_text(text)

    except Exception as error:
        await message.edit_text(f"❌ Lỗi xử lý: {error}")


def main():
    if not TOKEN:
        raise ValueError("Thiếu BOT_TOKEN")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_link
        )
    )

    app.run_polling()


if __name__ == "__main__":
    main()
