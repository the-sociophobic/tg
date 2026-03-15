# 🤖 Telegram AI Bot — Telethon + Groq

Бот управляет твоим Telegram аккаунтом и автоматически отвечает на сообщения через бесплатный Groq API.

---

## 📦 Установка

```bash
# 1. Клонируй/скопируй файлы в папку
mkdir telegram_ai_bot && cd telegram_ai_bot

# 2. Создай виртуальное окружение
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# или: venv\Scripts\activate  # Windows

# 3. Установи зависимости
pip install -r requirements.txt
```

---

## 🔑 Получение API ключей

### Telegram API
1. Зайди на https://my.telegram.org/apps
2. Войди в свой аккаунт
3. Создай приложение → получишь `api_id` и `api_hash`

### Groq API (бесплатно, работает из РФ)
1. Зайди на https://console.groq.com
2. Зарегистрируйся (можно через Google)
3. Создай API ключ в разделе "API Keys"
4. **Бесплатные лимиты**: ~14,400 запросов/день, 30 req/min

---

## ⚙️ Настройка

```bash
# Скопируй пример конфига
cp .env.example .env

# Отредактируй .env — вставь свои ключи
nano .env
```

---

## 🚀 Запуск

```bash
# Активируй venv
source venv/bin/activate

# Первый запуск — введёшь номер телефона и код из Telegram
python bot.py
```

При первом запуске Telethon попросит:
- Номер телефона (в формате +7...)
- Код подтверждения из Telegram
- Пароль 2FA (если включён)

После этого создастся файл сессии `my_session.session` — он сохраняет авторизацию.

---

## 🛡️ Стабильная работа 24/7

### Вариант 1: systemd (рекомендуется для Linux VPS)

```bash
# Отредактируй telegram-bot.service — замени YOUR_USER на своё имя пользователя
nano telegram-bot.service

# Скопируй в systemd
sudo cp telegram-bot.service /etc/systemd/system/

# Включи автозапуск
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot

# Проверь статус
sudo systemctl status telegram-bot

# Просмотр логов
sudo journalctl -u telegram-bot -f
# или
tail -f /var/log/telegram_bot.log
```

### Вариант 2: screen (простой способ)

```bash
# Установи screen
sudo apt install screen

# Запусти в фоне
screen -S tgbot
source venv/bin/activate
python bot.py

# Отсоединись от сессии: Ctrl+A, затем D
# Подключиться обратно: screen -r tgbot
```

### Вариант 3: pm2 (если уже используешь Node.js)

```bash
npm install -g pm2
pm2 start bot.py --name tgbot --interpreter python3
pm2 startup
pm2 save
```

---

## 💬 Команды бота (пишешь сам себе)

| Команда | Действие |
|---|---|
| `/status` | Показывает статус и текущую модель |
| `/clear_history` | Очищает историю диалога в чате |

---

## 🔄 Смена AI провайдера

Если хочешь попробовать другой API, замени функцию `generate_reply` в `bot.py`:

### OpenRouter (альтернатива, много бесплатных моделей)
```python
# pip install openai
from openai import AsyncOpenAI

openrouter_client = AsyncOpenAI(
    api_key="sk-or-...",  # ключ с openrouter.ai
    base_url="https://openrouter.ai/api/v1"
)

async def generate_reply(chat_id, user_message):
    response = await openrouter_client.chat.completions.create(
        model="mistralai/mistral-7b-instruct:free",  # бесплатная модель
        messages=[{"role": "user", "content": user_message}]
    )
    return response.choices[0].message.content
```

---

## ⚠️ Важные предупреждения

- **Не злоупотребляй автоответами** — Telegram может заблокировать аккаунт за спам-подобное поведение
- Храни файл `.session` в безопасности — он даёт доступ к аккаунту
- Не добавляй `.env` и `.session` в git (добавь в `.gitignore`)
- Рекомендуется использовать отдельный аккаунт для тестов

---

## 📁 Структура файлов

```
telegram_ai_bot/
├── bot.py                  # основной скрипт
├── .env                    # твои ключи (не коммитить!)
├── .env.example            # пример конфига
├── requirements.txt        # зависимости
├── telegram-bot.service    # systemd unit
├── my_session.session      # создаётся автоматически
└── README.md
```
