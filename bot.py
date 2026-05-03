"""
=============================================================================
  bot.py — MJ (Hinglish Savage Queen) Telegram bot — entry point.

  Run karne ke liye:
    python bot.py

  Aiogram v3 + Groq + SQLite par chalta hai.
  Config .env se load hota hai — .env.example dekh ke apni .env bana.
=============================================================================
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import database
import handlers
from ai_engine import AIEngine
from viral_memes import VIRAL_MEME_SEED

log = logging.getLogger("mj.bot")


# ─────────────────────────────────────────────────────────────────────────────
# CONFIG — .env se load, fallback to environment variables
# ─────────────────────────────────────────────────────────────────────────────
def _load_dotenv() -> None:
    """Minimal .env loader — no external dependency needed."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.isfile(env_path):
        return
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("'\"")
            if key and value:
                os.environ.setdefault(key, value)


_load_dotenv()

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
if not TELEGRAM_BOT_TOKEN:
    sys.exit("TELEGRAM_BOT_TOKEN set nahi hai. .env file bana ya env var set kar.")

_raw_keys = os.environ.get("GROQ_API_KEYS", "") or os.environ.get("GROQ_API_KEY", "")
GROQ_API_KEYS = [k.strip() for k in re.split(r"[,\s]+", _raw_keys) if k.strip()]
if not GROQ_API_KEYS:
    sys.exit("GROQ_API_KEYS set nahi hai. .env file mein Groq keys daal.")

MEME_FETCH_ENABLED = os.environ.get("MEME_FETCH_ENABLED", "false").lower() in (
    "1", "true", "yes",
)
MEME_FETCH_INTERVAL_SEC = int(os.environ.get("MEME_FETCH_INTERVAL_SEC", "86400"))

# Admin user IDs (comma-separated in env)
_admin_raw = os.environ.get("MJ_ADMIN_IDS", "")
ADMIN_IDS: list[int] = [
    int(x) for x in re.split(r"[,\s]+", _admin_raw) if x.strip().isdigit()
]

STICKER_RATE = float(os.environ.get("MJ_STICKER_RATE", "0.05"))
# ─────────────────────────────────────────────────────────────────────────────


async def _resolve_bot_username(bot: Bot) -> str:
    me = await bot.get_me()
    return (me.username or "mjbot").strip()


def _seed_viral_memes_once() -> None:
    inserted = 0
    for dialogue, tags in VIRAL_MEME_SEED:
        if database.add_viral_meme(dialogue, tags, source="manual"):
            inserted += 1
    if inserted:
        log.info("Seeded %d viral memes into the dynamic DB.", inserted)
    else:
        log.info("Viral meme seed: nothing new to add (already seeded).")


async def _maybe_start_meme_fetcher() -> None:
    if not MEME_FETCH_ENABLED:
        return
    try:
        from meme_fetcher import run_fetch
    except ImportError:
        return
    interval = MEME_FETCH_INTERVAL_SEC

    async def _loop() -> None:
        while True:
            try:
                stats = await asyncio.to_thread(run_fetch)
                log.info("Background meme fetch done: %s", stats)
            except Exception as e:  # noqa: BLE001
                log.warning("Background meme fetch failed: %s", e)
            await asyncio.sleep(interval)

    asyncio.create_task(_loop())
    log.info("Background meme fetcher scheduled every %ds.", interval)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    database.init_db()
    _seed_viral_memes_once()
    await _maybe_start_meme_fetcher()

    bot = Bot(
        token=TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    bot_username = await _resolve_bot_username(bot)

    ai = AIEngine(api_keys=GROQ_API_KEYS)
    handlers.HandlerContext.init(bot=bot, ai=ai, bot_username=bot_username)

    dp = Dispatcher()
    handlers.attach(dp)

    log.info(
        "MJ ready as @%s with %d Groq key(s) — start roasting 🔥💅",
        bot_username,
        len(GROQ_API_KEYS),
    )
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\n💅 MJ ne shop bandh kar diya. Tata.")
