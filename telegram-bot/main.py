import logging
import time
import asyncio
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import nest_asyncio
from config import CONFIG
from db import init_db, insert_message, get_all_messages, update_call_status, message_exists_by_id

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

def make_alert_call(instance_url, tg_message_id=None):
    """ارسال تماس با استفاده از MessageID متناسب با Instance برای همه شماره‌ها"""
    message_id = CONFIG["avancall"]["message_map"].get(instance_url)
    if not message_id:
        print("⏸ Instance ناشناخته بود، تماس انجام نشد.")
        return

    for number in CONFIG["avancall"]["alert_numbers"]:
        send_url = "https://portal.avanak.ir/Rest/QuickSend"
        payload = {
            "Token": CONFIG["avancall"]["token"],
            "Number": number,
            "MessageID": message_id
        }

        try:
            send_response = requests.get(send_url, params=payload).json()
        except Exception as e:
            print(f"❌ خطا در ارسال درخواست به {number}: {e}")
            continue

        print(f"🔹 QuickSend Response for {number}:", send_response)
        qs_id = send_response.get("QuickSendID", 0)

        if qs_id > 0:
            status_url = f"https://portal.avanak.ir/Rest/GetQuickSend?Token={CONFIG['avancall']['token']}&QuickSendID={qs_id}"
            try:
                status_response = requests.get(status_url).json()
            except Exception as e:
                print(f"❌ خطا در گرفتن وضعیت تماس برای {number}: {e}")
                continue

            print(f"🔹 GetQuickSend Response for {number}:", status_response)

            if status_response.get("Status") == "Success":
                print(f"✅ تماس با {number} با موفقیت ارسال شد! ({instance_url})")
                if tg_message_id:
                    update_call_status(tg_message_id, "Success", str(status_response))
            else:
                print(f"❌ خطا در ارسال تماس به {number}: {status_response.get('Message', 'نامشخص')}")
                if tg_message_id:
                    update_call_status(tg_message_id, "Failed", str(status_response))
        else:
            print(f"❌ تماس به {number} ثبت نشد (MessageID نامعتبر بود).")
            if tg_message_id:
                update_call_status(tg_message_id, "Invalid", str(send_response))

# مقدار اولیه
last_message_time = None
last_called_message_id = None

# --- تابع مشترک برای پردازش پیام ---
async def process_message(chat_id, message_id, text, context, source_type):
    global last_message_time, last_called_message_id

    # فقط چت‌های مجاز
    if chat_id not in CONFIG["telegram"]["allowed_chat_ids"]:
        print(f"⏸ پیام از {source_type} غیرمجاز دریافت شد، رد شد. ChatID={chat_id}")
        return

    print(f"📌 ChatID {source_type}:", chat_id)
    print("📌 MessageID:", message_id)
    print("📌 متن پیام:", repr(text))

    if message_exists_by_id(message_id):
        print("⏸ این MessageID قبلاً در دیتابیس ذخیره شده، تماس نمی‌زنم.")
        return

    last_message_time = time.time()
    insert_message(chat_id, message_id, text, None)

    await context.bot.send_message(
        chat_id=CONFIG["telegram"]["my_chat_id"],
        text=f"✅ پیام جدید در {source_type} ذخیره شد: {text or 'بدون متن'}"
    )

    # --- شرط firing ---
    if "🚨 Alert firing:" in text and "https://abin.ir/service" in text:
        make_alert_call("https://abin.ir/service", message_id)
        last_called_message_id = message_id
    elif "🚨 Alert firing:" in text and "https://abin.ir/mag" in text:
        make_alert_call("https://abin.ir/mag", message_id)
        last_called_message_id = message_id
    elif "🚨 Alert firing:" in text and "https://abin.ir" in text:
        make_alert_call("https://abin.ir", message_id)
        last_called_message_id = message_id

    # --- شرط resolved ---
    elif "✅ Alert resolved:" in text and "https://abin.ir/service" in text:
        make_alert_call("resolved_service", message_id)
        last_called_message_id = None
    elif "✅ Alert resolved:" in text and "https://abin.ir/mag" in text:
        make_alert_call("resolved_mag", message_id)
        last_called_message_id = None
    elif "✅ Alert resolved:" in text and "https://abin.ir" in text:
        make_alert_call("resolved_site", message_id)
        last_called_message_id = None
    else:
        print("⏸ پیام شرایط تماس نداشت، رد شد.")

# --- تابع مخصوص کانال ---
async def new_channel_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.channel_post.chat.id
    message_id = update.channel_post.message_id
    text = (update.channel_post.text or update.channel_post.caption or "").strip()
    await process_message(chat_id, message_id, text, context, "کانال")

# --- تابع مخصوص گروه ---
async def new_group_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat.id
    message_id = update.message.message_id
    text = (update.message.text or update.message.caption or "").strip()
    await process_message(chat_id, message_id, text, context, "گروه")

async def monitor_channel(application):
    global last_message_time
    while True:
        await asyncio.sleep(300)
        if last_message_time is None:
            continue
        delay = time.time() - last_message_time
        if delay >= 300:
            await application.bot.send_message(
                chat_id=CONFIG["telegram"]["my_chat_id"],
                text="ℹ️ بیش از 5 دقیقه از آخرین پیام گذشت (بدون تماس دوباره)."
            )

async def test_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ ربات سالم است!")

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    messages = get_all_messages()
    if not messages:
        await update.message.reply_text("📭 هیچ پیامی در دیتابیس ثبت نشده.")
        return

    header = "📊 گزارش پیام‌ها:\n\n"
    report_text = header
    for chat_id, msg_id, text, received, called, status in messages:
        line = (
            f"ChatID={chat_id if chat_id is not None else '-'}, "
            f"MsgID={msg_id if msg_id is not None else '-'}, "
            f"متن={(text[:200] + '…') if (text and len(text) > 200) else (text or '-')}, "
            f"دریافت={received or '-'}, "
            f"تماس={called or '-'}, "
            f"وضعیت={status or '-'}\n"
        )
        if len(report_text) + len(line) > 3500:
            await update.message.reply_text(report_text)
            report_text = "📊 ادامه گزارش:\n\n"
        report_text += line

    if report_text.strip():
        await update.message.reply_text(report_text)

async def main():
    init_db()
    application = ApplicationBuilder().token(CONFIG["telegram"]["token"]).build()

    application.add_handler(CommandHandler("test", test_command))
    application.add_handler(CommandHandler("report", report_command))

    # هندلر کانال
    application.add_handler(MessageHandler(filters.ChatType.CHANNEL, new_channel_post))

    # هندلر گروه
    application.add_handler(MessageHandler(filters.ChatType.GROUPS, new_group_post))

    print("🤖 ربات با موفقیت اجرا شد!")
    asyncio.create_task(monitor_channel(application))
    await application.run_polling()

if __name__ == "__main__":
    import asyncio
    nest_asyncio.apply()
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
