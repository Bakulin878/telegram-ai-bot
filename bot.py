import json
import requests
import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

# === Загружаем переменные окружения ===
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
IO_API_KEY = os.getenv("IOINTELLIGENCE_API_KEY")
IO_API_URL = os.getenv("IO_API_URL")

# === Загружаем JSON с организациями ===
with open("data.json", encoding="utf-8") as f:
    data = json.load(f)

# === Поиск по ИНН ===
def find_by_inn(inn):
    for item in data:
        if item["inn"] == inn:
            return item
    return None

# === Поиск по ФИО ===
def find_by_fio(fio):
    return [i for i in data if fio.lower() in i["fio"].lower()]

# === Функция запроса к IO Intelligence API ===
def ask_io_ai(org_data):
    headers = {
        "Authorization": f"Bearer {IO_API_KEY}",
        "Content-Type": "application/json"
    }
    try:
        response = requests.post(IO_API_URL, headers=headers, json={"org": org_data})
        response.raise_for_status()
        data = response.json()
        return data.get("choices", [{}])[0].get("message", {}).get("content", "ИИ не ответил 😕")
    except Exception as e:
        print("Ошибка при запросе к ИИ:", e)
        return "Ошибка связи с ИИ 😞"

# === Команда /start ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я бот для поиска организаций по ИНН и ФИО.\n\n"
        "Введите ИНН (например 203001874-1), и я покажу данные, а затем подключу ИИ для анализа."
    )

# === Обработка сообщений ===
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if text.replace("-", "").isdigit():
        org = find_by_inn(text)
        if not org:
            await update.message.reply_text("Организация не найдена 😕")
            return

        info = (
            f"📘 <b>Полное:</b> {org['full_name']}\n"
            f"📍 <b>Район:</b> {org['district']}\n"
            f"👤 <b>ФИО:</b> {org['fio']}\n"
            f"💼 <b>Должность:</b> {org['position']}\n"
            f"🏠 <b>Адрес:</b> {org['address']}"
        )
        await update.message.reply_text(info, parse_mode="HTML")

        await update.message.reply_text("⌛ ИИ думает над ответом...")
        ai_text = ask_io_ai(org)
        await update.message.reply_text(f"🤖 {ai_text}", parse_mode="HTML")

    else:
        results = find_by_fio(text)
        if not results:
            await update.message.reply_text("Совпадений не найдено 😕")
            return

        reply = "\n\n".join([
            f"📘 {r['full_name']} | {r['district']} | {r['fio']} | {r['position']} | {r['address']}"
            for r in results
        ])
        await update.message.reply_text(reply)

# === Запуск ===
if __name__ == "__main__":
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("✅ Бот запущен с IO Intelligence API.")
    app.run_polling()