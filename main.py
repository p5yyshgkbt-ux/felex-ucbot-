
import os
import sqlite3
import requests
from flask import Flask, request

TOKEN = os.getenv("BOT_TOKEN")
CHANNEL = "@FLEXY_SALE"

app = Flask(__name__)
db = sqlite3.connect("users.db", check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    coins INTEGER DEFAULT 0
)
""")
db.commit()

def send(chat_id, text, keyboard=None):
    data = {"chat_id": chat_id, "text": text}
    if keyboard:
        data["reply_markup"] = keyboard
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json=data
    )

def button(text, data):
    return {"text": text, "callback_data": data}

def keyboard(rows):
    return {"inline_keyboard": rows}

def check_member(user_id):
    r = requests.get(
        f"https://api.telegram.org/bot{TOKEN}/getChatMember",
        params={"chat_id": CHANNEL, "user_id": user_id}
    ).json()
    if not r.get("ok"):
        return False
    return r["result"]["status"] in (
        "member", "administrator", "creator"
    )

def update_user(user_id):
    db.execute(
        "INSERT OR IGNORE INTO users(user_id) VALUES(?)",
        (user_id,)
    )
    db.commit()

@app.route("/", methods=["GET"])
def home():
    return "Felex bot ishlayapti!"

@app.route("/", methods=["POST"])
def webhook():
    data = request.json or {}

    if "message" in data:
        msg = data["message"]
        user_id = msg["from"]["id"]
        chat_id = msg["chat"]["id"]
        text = msg.get("text", "")

        if text == "/start":
            if not check_member(user_id):
                send(chat_id, "Avval kanalga a'zo bo'ling!",
                     keyboard([[
                         button("Obunani tekshirish", "check")
                     ]]))
                return "OK"

            update_user(user_id)
            send(chat_id, "♟️ FELEX O'YIN BOTIGA XUSH KELIBSIZ!",
                 keyboard([
                     [button("♟️ Shaxmat", "chess")],
                     [button("🎲 Shashka", "checkers")],
                     [button("🪙 Tangalarim", "balance")]
                 ]))

    if "callback_query" in data:
        q = data["callback_query"]
        user_id = q["from"]["id"]
        chat_id = q["message"]["chat"]["id"]
        action = q["data"]

        requests.post(
            f"https://api.telegram.org/bot{TOKEN}/answerCallbackQuery",
            json={"callback_query_id": q["id"]}
        )

        if action == "check":
            if check_member(user_id):
                update_user(user_id)
                send(chat_id, "Obuna tasdiqlandi! 🎉",
                     keyboard([
                         [button("♟️ Shaxmat", "chess")],
                         [button("🎲 Shashka", "checkers")],
                         [button("🪙 Tangalarim", "balance")]
                     ]))
            else:
                send(chat_id, "Iltimos, avval kanalga a'zo bo'ling!")

        elif not check_member(user_id):
            send(chat_id, "Avval @FLEXY_SALE kanaliga a'zo bo'ling!")

        elif action == "balance":
            update_user(user_id)
            coins = db.execute(
                "SELECT coins FROM users WHERE user_id=?",
                (user_id,)
            ).fetchone()[0]
            send(chat_id, f"🪙 Sizning tangalaringiz: {coins}")

        elif action == "chess":
            send(chat_id, "♟️ Shaxmat rejimi tanlandi!")

        elif action == "checkers":
            send(chat_id, "🎲 Shashka rejimi tanlandi!")

    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 10000)))
