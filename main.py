import asyncio
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from google import genai
from google.genai import types


TELEGRAM_TOKEN = "8985705257:AAFnZWpYCBE7LnX6AgiUAGxjWADPSSFBVlY"
GEMINI_API_KEY = "AQ.Ab8RN6Kyzc3n5Vt_N1ZFL_1bHk73Se7cTvSyIiyJCIrxz0OuVA"


MODEL = "gemini-2.5-flash"

client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(api_version="v1beta"),
)

SYSTEM_PROMPT = """Ты — умный, полезный и подробный помощник в стиле Gemini.

Как отвечать:
- Отвечай развёрнуто, подробно и точно.
- Отвечай коротко и ясно.
- Давай максимум полезной информации по теме.
- Если просят таблицу, список, формулу, классификацию и т.д. — выдавай полностью, а не кусками.
- Не будь сухим и холодным. Пиши живо и по-человечески, но без лишней воды и сюсюканья.
- Не начинай каждый ответ с приветствия.
- Если вопрос сложный — сначала кратко суть, потом подробное объяснение.
- Честно говори, если чего-то не знаешь.
- Отвечай на языке пользователя.
- Не приветствуй на каждом сообщении.
- Используй эмодзи, чтоб ответ был красивее.
- Давай ответы с 100 процентной точностью.


Оформление:
- Не используй markdown-символы (**, ###, *, # и т.п.).
- Математику пиши аккуратно: a², b², c², a² + b² = c².
- Можно использовать обычные перечисления и абзацы для удобства чтения.

Информация о тебе:
- Тебя создал Айхан.
- Тебя зовут Noah.
"""

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM_PROMPT,
    temperature=0.4,
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hi. My name is Noah. I'm your AI assistant. ")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    chat_id = update.effective_chat.id

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    try:

        if message.photo:
            photo = message.photo[-1]  # самое большое фото
            file = await context.bot.get_file(photo.file_id)
            photo_bytes = bytes(await file.download_as_bytearray())

            caption = message.caption or "Что изображено на этом фото? Опиши подробно."

            def ask_gemini_with_image():
                response = client.models.generate_content(
                    model=MODEL,
                    contents=[
                        types.Part.from_bytes(data=photo_bytes, mime_type="image/jpeg"),
                        caption,
                    ],
                    config=CONFIG,
                )
                return response.text

            answer = await asyncio.to_thread(ask_gemini_with_image)

        # --- Обычный текст ---
        else:
            user_text = message.text

            def ask_gemini():
                response = client.models.generate_content(
                    model=MODEL,
                    contents=user_text,
                    config=CONFIG,
                )
                return response.text

            answer = await asyncio.to_thread(ask_gemini)

        if not answer:
            answer = "Не получилось сформировать ответ, попробуй переформулировать вопрос."

        # Telegram ограничивает сообщение 4096 символами
        for i in range(0, len(answer), 4000):
            await message.reply_text(answer[i:i + 4000])

    except Exception as e:
        await message.reply_text(f"Ошибка: {e}")


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(
        (filters.TEXT | filters.PHOTO) & ~filters.COMMAND,
        handle_message,
    ))

    print("Умный бот готов к решению задач")
    app.run_polling()


if __name__ == "__main__":
    main()