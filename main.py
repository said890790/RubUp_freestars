import os
import sqlite3
import time
import random
import threading
import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
APP_URL = "https://rubup-freestars.onrender.com/"
TG_API = "https://" + "api.telegram.org/bot"

app = FastAPI()

def bot_polling():
    if not BOT_TOKEN:
        return
    offset = 0
    while True:
        try:
            url = f"{TG_API}{BOT_TOKEN}/getUpdates?offset={offset}&timeout=30"
            res = requests.get(url, timeout=35).json()
            for item in res.get("result", []):
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                chat_id = msg.get("chat", {}).get("id")
                if chat_id:
                    requests.post(f"{TG_API}{BOT_TOKEN}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": "👋 Добро пожаловать в RubUp Stars!\nЗабирай 10 000 ⭐ каждые 5 минут и крути рулетку.",
                        "reply_markup": {
                            "inline_keyboard": [[
                                {"text": "🎰 Играть в RubUp Stars", "web_app": {"url": APP_URL}}
                            ]]
                        }
                    })
        except Exception:
            time.sleep(3)

threading.Thread(target=bot_polling, daemon=True).start()

def init_db():
    conn = sqlite3.connect("game.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        balance INTEGER DEFAULT 10000,
        last_claim INTEGER DEFAULT 0,
        completed_tasks TEXT DEFAULT ''
    )""")
    conn.commit()
    conn.close()

init_db()

class UserReq(BaseModel):
    user_id: int

class TaskReq(BaseModel):
    user_id: int
    task_id: str

class SpinReq(BaseModel):
    user_id: int
    bet: int
    color: str

def get_user(user_id: int):
    conn = sqlite3.connect("game.db")
    c = conn.cursor()
    c.execute("SELECT balance, last_claim, completed_tasks FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, balance, last_claim, completed_tasks) VALUES (?, 10000, 0, '')", (user_id,))
        conn.commit()
        row = (10000, 0, "")
    conn.close()
    return {"balance": row[0], "last_claim": row[1], "tasks": row[2].split(",") if row[2] else []}

@app.get("/", response_class=HTMLResponse)
def index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/state")
def api_state(req: UserReq):
    user = get_user(req.user_id)
    now = int(time.time())
    wait_seconds = max(0, 300 - (now - user["last_claim"]))
    return {"balance": user["balance"], "wait_seconds": wait_seconds, "tasks": user["tasks"]}

@app.post("/api/claim")
def api_claim(req: UserReq):
    user = get_user(req.user_id)
    now = int(time.time())
    if now - user["last_claim"] < 300:
        return {"ok": False, "wait_seconds": 300 - (now - user["last_claim"])}
    
    new_balance = user["balance"] + 10000
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ?, last_claim = ? WHERE user_id = ?", (new_balance, now, req.user_id))
    conn.commit()
    conn.close()
    return {"ok": True, "balance": new_balance, "wait_seconds": 300}

@app.post("/api/task")
def api_task(req: TaskReq):
    user = get_user(req.user_id)
    if req.task_id in user["tasks"]:
        return {"ok": False, "error": "Задание уже выполнено"}
    
    user["tasks"].append(req.task_id)
    new_balance = user["balance"] + 5000
    tasks_str = ",".join(user["tasks"])
    
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ?, completed_tasks = ? WHERE user_id = ?", (new_balance, tasks_str, req.user_id))
    conn.commit()
    conn.close()
    return {"ok": True, "balance": new_balance, "tasks": user["tasks"]}

@app.post("/api/spin")
def api_spin(req: SpinReq):
    user = get_user(req.user_id)
    if req.bet <= 0 or req.bet > user["balance"]:
        return {"ok": False, "error": "Недостаточно звезд"}
    
    roll = random.randint(0, 14)
    win_color = "green" if roll == 0 else ("red" if roll <= 7 else "black")
    
    multiplier = 14 if (win_color == "green" and req.color == "green") else (2 if win_color == req.color else 0)
    win_amount = req.bet * multiplier
    new_balance = user["balance"] - req.bet + win_amount
    
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, req.user_id))
    conn.commit()
    conn.close()
    
    return {"ok": True, "roll": roll, "win_color": win_color, "win_amount": win_amount, "balance": new_balance}
