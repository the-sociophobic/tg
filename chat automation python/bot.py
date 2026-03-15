"""
Telegram AI Bot через Telethon + Groq API
==========================================
Установка зависимостей:
    pip install telethon groq python-dotenv aiofiles loguru

Запуск:
    python bot.py
"""

import asyncio
import os
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from loguru import logger
from telethon import TelegramClient, events
from telethon.tl.types import User, Chat, Channel
from groq import AsyncGroq

load_dotenv()

# ─── Конфиг ────────────────────────────────────────────────────────────────────

TELEGRAM_API_ID = int(os.getenv("TELEGRAM_API_ID", "0"))
TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH", "")
TELEGRAM_PHONE = os.getenv("TELEGRAM_PHONE", "")  # +79991234567
SESSION_NAME = os.getenv("SESSION_NAME", "my_account")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")  # или mixtral-8x7b-32768

# Системный промпт — как бот будет себя вести
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", """
Ты помощник, отвечающий на сообщения в Telegram от имени пользователя.
Отвечай кратко, по-русски, дружелюбно и по существу.
Не раскрывай, что ты — ИИ, если тебя напрямую не спросят.
""".strip())

# Задержка перед ответом (имитация печати), в секундах
REPLY_DELAY_MIN = 2
REPLY_DELAY_MAX = 8

# Отвечать только в личных чатах? (False = отвечать везде)
ONLY_PRIVATE = os.getenv("ONLY_PRIVATE", "true").lower() == "true"

# Игнорировать ботов?
IGNORE_BOTS = True

# Список username или chat_id, которым НЕ отвечать
BLACKLIST: set[str] = set(
    x.strip() for x in os.getenv("BLACKLIST", "").split(",") if x.strip()
)

# Максимум сообщений в истории для контекста
MAX_HISTORY = 10

# ─── История диалогов ─────────────────────────────────────────────────────────

class DialogHistory:
    """Хранит историю сообщений по chat_id для контекста."""

    def __init__(self, max_messages: int = MAX_HISTORY):
        self.max_messages = max_messages
        self._history: dict[int, list[dict]] = {}

    def add(self, chat_id: int, role: str, content: str):
        if chat_id not in self._history:
            self._history[chat_id] = []
        self._history[chat_id].append({"role": role, "content": content})
        # Обрезаем старые сообщения
        if len(self._history[chat_id]) > self.max_messages:
            self._history[chat_id] = self._history[chat_id][-self.max_messages:]

    def get(self, chat_id: int) -> list[dict]:
        return self._history.get(chat_id, [])

    def clear(self, chat_id: int):
        self._history.pop(chat_id, None)


history = DialogHistory()

# ─── AI клиент ────────────────────────────────────────────────────────────────

groq_client = AsyncGroq(api_key=GROQ_API_KEY)


async def generate_reply(chat_id: int, user_message: str) -> str:
    """Генерирует ответ через Groq API с учётом истории диалога."""
    history.add(chat_id, "user", user_message)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history.get(chat_id)

    try:
        response = await groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            max_tokens=1024,
            temperature=0.7,
        )
        reply = response.choices[0].message.content.strip()
        history.add(chat_id, "assistant", reply)
        return reply

    except Exception as e:
        logger.error(f"Groq API error: {e}")
        return "Извини, сейчас не могу ответить. Напиши позже."


# ─── Telegram клиент ──────────────────────────────────────────────────────────

client = TelegramClient(SESSION_NAME, TELEGRAM_API_ID, TELEGRAM_API_HASH)


@client.on(events.NewMessage(incoming=True))
async def handle_message(event: events.NewMessage.Event):
    """Обработчик входящих сообщений."""
    msg = event.message
    sender = await event.get_sender()
    chat = await event.get_chat()

    # Игнорируем ботов
    if IGNORE_BOTS and isinstance(sender, User) and sender.bot:
        return

    # Только личные чаты (если настроено)
    if ONLY_PRIVATE and not isinstance(chat, User):
        return

    # Чёрный список
    sender_id = str(sender.id) if sender else ""
    sender_username = (sender.username or "").lower() if sender else ""
    if sender_id in BLACKLIST or sender_username in BLACKLIST:
        logger.info(f"Blacklisted sender: {sender_id} / @{sender_username}")
        return

    # Пропускаем пустые сообщения или только медиа
    text = msg.text or msg.message or ""
    if not text.strip():
        return

    chat_id = event.chat_id
    logger.info(f"[{chat_id}] Входящее от {sender_id}: {text[:80]}")

    # Случайная задержка (имитация живого человека)
    delay = random.uniform(REPLY_DELAY_MIN, REPLY_DELAY_MAX)
    await asyncio.sleep(delay)

    # Показываем индикатор "печатает..."
    async with client.action(chat_id, "typing"):
        reply = await generate_reply(chat_id, text)
        await asyncio.sleep(min(len(reply) * 0.03, 4))  # время "печати"

    await event.reply(reply)
    logger.info(f"[{chat_id}] Ответ отправлен: {reply[:80]}")


# ─── Команды управления ───────────────────────────────────────────────────────

@client.on(events.NewMessage(pattern=r"^/clear_history$", outgoing=True))
async def cmd_clear_history(event):
    """Очищает историю диалога в текущем чате."""
    history.clear(event.chat_id)
    await event.reply("🗑 История диалога очищена.")


@client.on(events.NewMessage(pattern=r"^/status$", outgoing=True))
async def cmd_status(event):
    """Показывает статус бота."""
    me = await client.get_me()
    await event.reply(
        f"✅ Бот активен\n"
        f"👤 Аккаунт: @{me.username}\n"
        f"🤖 Модель: {GROQ_MODEL}\n"
        f"💬 Режим: {'только личные' if ONLY_PRIVATE else 'все чаты'}"
    )


# ─── Запуск ───────────────────────────────────────────────────────────────────

async def main():
    logger.info("Запуск Telegram AI бота...")

    if not TELEGRAM_API_ID or not TELEGRAM_API_HASH:
        logger.error("Не заданы TELEGRAM_API_ID и TELEGRAM_API_HASH в .env")
        return

    if not GROQ_API_KEY:
        logger.error("Не задан GROQ_API_KEY в .env")
        return

    await client.start(phone=TELEGRAM_PHONE)
    me = await client.get_me()
    logger.success(f"Авторизован как: {me.first_name} (@{me.username})")
    logger.info(f"Модель: {GROQ_MODEL} | Только личные: {ONLY_PRIVATE}")

    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
