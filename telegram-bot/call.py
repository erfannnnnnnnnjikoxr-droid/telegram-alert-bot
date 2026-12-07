import requests
from db import update_call_status   # برای ثبت وضعیت تماس در دیتابیس

# ثابت‌ها
AVANCALL_TOKEN = "32F8C7686C90434CC4AE467905622208E903F382"
ALERT_NUMBERS = [
    "+989368574288",   # شماره اول
    "+989353704931",   # شماره دوم
    "+989120689914"    # شماره جدید برای تست
]

# نگاشت Instance به MessageID آوانکال (firing + resolved)
MESSAGE_MAP = {
    # firing IDs
    "https://abin.ir/service": 41049264,
    "https://abin.ir/mag": 41049328,
    "https://abin.ir": 41049007,

    # resolved IDs (هماهنگ با main.py)
    "resolved_service": 41049792,
    "resolved_mag": 41049750,
    "resolved_site": 41049495
}

def make_alert_call(instance_url, tg_message_id=None):
    """
    ارسال تماس از طریق API آوانکال با MessageID متناسب با Instance
    و ثبت وضعیت تماس بر اساس MessageID تلگرام
    """
    send_url = "https://portal.avanak.ir/Rest/QuickSend"
    message_id = MESSAGE_MAP.get(instance_url)

    if not message_id:
        print("⏸ Instance ناشناخته بود، تماس انجام نشد.")
        return

    for number in ALERT_NUMBERS:
        payload = {
            "Token": AVANCALL_TOKEN,
            "Number": number,
            "MessageID": message_id
        }

        try:
            send_response = requests.get(send_url, params=payload).json()
        except Exception as e:
            print(f"❌ خطا در ارسال درخواست به {number}: {e}")
            if tg_message_id:
                update_call_status(tg_message_id, "Error", str(e))
            continue

        print(f"🔹 QuickSend Response for {number}:", send_response)
        qs_id = send_response.get("QuickSendID", 0)

        if qs_id > 0:
            status_url = f"https://portal.avanak.ir/Rest/GetQuickSend?Token={AVANCALL_TOKEN}&QuickSendID={qs_id}"
            try:
                status_response = requests.get(status_url).json()
            except Exception as e:
                print(f"❌ خطا در گرفتن وضعیت تماس برای {number}: {e}")
                if tg_message_id:
                    update_call_status(tg_message_id, "Error", str(e))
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
