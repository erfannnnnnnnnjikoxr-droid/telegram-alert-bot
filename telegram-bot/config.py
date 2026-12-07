import os
from dotenv import load_dotenv

# بارگذاری متغیرهای محیطی از فایل .env
load_dotenv()

CONFIG = {
    "telegram": {
        "token": os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE"), 
        "my_chat_id": int(os.getenv("MY_CHAT_ID", 123456789)),
        "allowed_chat_ids": [
            int(os.getenv("CHAT_ID_MAIN", -1000000000000)),
            int(os.getenv("CHAT_ID_GROUP", -1000000000000)),
            int(os.getenv("CHAT_ID_TEST", -1000000000000))
        ]
    },
    "avancall": {
        "token": os.getenv("AVANCALL_TOKEN", "YOUR_AVANCALL_TOKEN_HERE"),
        "alert_numbers": [
            "+989120000000",
            "+989120000000"
        ],
        "message_map": {
            "https://abin.ir/service": 41049264,
            "https://abin.ir/mag": 41049328,
            "https://abin.ir": 41049007,
            "resolved_service": 41049792,
            "resolved_mag": 41049750,
            "resolved_site": 41049495
        }
    }
}