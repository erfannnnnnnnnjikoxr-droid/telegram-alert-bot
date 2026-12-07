import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

DB_FILE = "voice_messages.db"
LOCAL_TZ = ZoneInfo("Asia/Tehran")  # ذخیره زمان بر اساس تهران

def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS voice_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER,
            tg_message_id INTEGER UNIQUE,   -- یکتا بودن MessageID تلگرام
            message_text TEXT,
            file_id TEXT,
            file_path TEXT,
            received_at DATETIME,
            called_at DATETIME,
            call_status TEXT,
            call_log TEXT,
            external_notified TEXT
        )
        """)
        print("✅ Database initialized.")

def insert_message(chat_id, tg_message_id, message_text, file_id):
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute(
            "SELECT id FROM voice_messages WHERE tg_message_id = ?",
            (tg_message_id,)
        )
        existing = cursor.fetchone()

        if existing:
            conn.execute("""
            UPDATE voice_messages
            SET chat_id = ?, message_text = ?, file_id = ?, received_at = ?
            WHERE id = ?
            """, (
                chat_id,
                message_text,
                file_id,
                datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S"),
                existing[0]
            ))
        else:
            conn.execute("""
            INSERT INTO voice_messages (chat_id, tg_message_id, message_text, file_id, received_at)
            VALUES (?, ?, ?, ?, ?)
            """, (
                chat_id,
                tg_message_id,
                message_text,
                file_id,
                datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
            ))

def get_all_messages():
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute("""
            SELECT chat_id, tg_message_id, message_text, received_at, called_at, call_status
            FROM voice_messages
            ORDER BY id DESC
        """)
        return cursor.fetchall()

def update_call_status(tg_message_id, status, log):
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
        UPDATE voice_messages
        SET called_at = ?, call_status = ?, call_log = ?
        WHERE tg_message_id = ?
        """, (
            datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S"),
            status,
            log,
            tg_message_id
        ))

def message_exists_by_id(tg_message_id):
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.execute("SELECT 1 FROM voice_messages WHERE tg_message_id = ?", (tg_message_id,))
        return cursor.fetchone() is not None
