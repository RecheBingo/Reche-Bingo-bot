import os
import time
import requests
from flask import Flask, request

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID", "YOUR_TELEGRAM_USER_ID_HERE")
MINI_APP_URL = os.environ.get("MINI_APP_URL", "https://YOUR_GITHUB_USERNAME.github.io/YOUR_REPO/")
FIREBASE_DB_URL = "https://reche-bingo-default-rtdb.firebaseio.com"

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
app = Flask(__name__)


def send_message(chat_id, text, reply_markup=None):
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        requests.post(f"{API_URL}/sendMessage", json=payload, timeout=10)
    except Exception:
        pass


def answer_callback_query(callback_query_id, text):
    try:
        requests.post(
            f"{API_URL}/answerCallbackQuery",
            json={"callback_query_id": callback_query_id, "text": text, "show_alert": False},
            timeout=10
        )
    except Exception:
        pass


def edit_message_text(chat_id, message_id, text):
    try:
        requests.post(
            f"{API_URL}/editMessageText",
            json={
                "chat_id": chat_id,
                "message_id": message_id,
                "text": text,
                "parse_mode": "HTML"
            },
            timeout=10
        )
    except Exception:
        pass


def get_live_game():
    try:
        res = requests.get(f"{FIREBASE_DB_URL}/live_bingo_247.json", timeout=8)
        if res.status_code == 200 and isinstance(res.json(), dict):
            return res.json()
    except Exception:
        pass
    return {}


def add_birr_to_wallet(tg_user_id, player_name, amount_birr):
    player_id = f"tg_{tg_user_id}"
    wallet_url = f"{FIREBASE_DB_URL}/live_bingo_247/wallets/{player_id}.json"
    current_bal = 0
    try:
        res = requests.get(wallet_url, timeout=8)
        if res.status_code == 200 and res.json() is not None:
            data = res.json()
            if isinstance(data, (int, float)):
                current_bal = int(data)
            elif isinstance(data, dict):
                current_bal = int(data.get("balance", 0))
    except Exception:
        pass

    new_bal = max(0, current_bal + int(amount_birr))
    try:
        requests.put(
            wallet_url,
            json={"player": player_name, "balance": new_bal},
            timeout=8
        )
    except Exception:
        pass
    return new_bal


def save_deposit_and_notify_admin(tg_user_id, player_name, method, amount_birr, tx_id):
    dep_key = f"dep_{int(time.time() * 1000)}"
    player_id = f"tg_{tg_user_id}"

    record = {
        "playerId": player_id,
        "player": player_name,
        "method": method,
        "amountBirr": amount_birr,
        "txId": tx_id,
        "status": "pending",
        "source": "telegram_bot",
        "time": time.strftime("%H:%M:%S")
    }

    try:
        requests.put(
            f"{FIREBASE_DB_URL}/live_bingo_247/deposits/{dep_key}.json",
            json=record,
            timeout=10
        )
    except Exception:
        pass

    if ADMIN_CHAT_ID and str(ADMIN_CHAT_ID) != "YOUR_TELEGRAM_USER_ID_HERE":
        admin_text = (
            "🔔 <b>አዲስ የክፍያ ማረጋገጫ (Transaction ID) ደርሷል!</b>\n\n"
            f"👤 <b>ተጫዋች፦</b> {player_name} (<code>{tg_user_id}</code>)\n"
            f"💳 <b>ዘዴ፦</b> {method}\n"
            f"💰 <b>ብር፦</b> {amount_birr} ብር\n"
            f"🧾 <b>Transaction ID፦</b> <code>{tx_id}</code>\n"
            f"🔑 <b>Ref Key፦</b> <code>{dep_key}</code>\n"
            "📌 <b>ሁኔታ፦</b> በመጠባበቅ ላይ (Pending)"
        )
        safe_name = str(player_name)[:10].replace("|", "").replace(":
