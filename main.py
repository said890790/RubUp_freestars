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
NFT_IMG = "https://" + "https://fragment.com"

app = FastAPI()

NFT_CATALOG = {
    "chill_flame": {"name": "Chill Flame #174414", "model": "Flamethrower (0.5%)", "bg": "linear-gradient(135deg, #ff4b2b, #ff416c)", "img": NFT_IMG + "chillflame-174414.medium.jpg", "icon": "🔥", "price": 150000, "weight": 2},
    "pepe_milano": {"name": "Plush Pepe #1240", "model": "Milano (2%)", "bg": "linear-gradient(135deg, #4b6cb7, #182848)", "img": NFT_IMG + "plushpepe-1240.medium.jpg", "icon": "🐸", "price": 100000, "weight": 4},
    "pepe_kungfu": {"name": "Plush Pepe #1620", "model": "Kung Fu Pepe (2%)", "bg": "linear-gradient(135deg, #f12711, #f5af19)", "img": NFT_IMG + "plushpepe-1620.medium.jpg", "icon": "🥋", "price": 80000, "weight": 5},
    "scared_cat": {"name": "Scared Cat #14773", "model": "Cat Nukem (4%)", "bg": "linear-gradient(135deg, #134e5e, #71b280)", "img": NFT_IMG + "scaredcat-14773.medium.jpg", "icon": "🐱", "price": 45000, "weight": 8},
    "witch_hat": {"name": "Witch Hat #6077", "model": "Mystic Hat (3%)", "bg": "linear-gradient(135deg, #654ea3, #eaafc8)", "img": NFT_IMG + "witchhat-6077.medium.jpg", "icon": "🧙‍♀️", "price": 30000, "weight": 11},
    "input_key": {"name": "Input Key #19056", "model": "Black Hole (2%)", "bg": "linear-gradient(135deg, #603813, #b29f94)", "img": NFT_IMG + "inputkey-19056.medium.jpg", "icon": "🔑", "price": 20000, "weight": 15},
    "hex_pot": {"name": "Hex Pot #23284", "model": "Full Moon (2.5%)", "bg": "linear-gradient(135deg, #56ab2f, #a8e063)", "img": NFT_IMG + "hexpot-23284.medium.jpg", "icon": "🧪", "price": 15000, "weight": 18},
    "eternal_candle": {"name": "Eternal Candle #38126", "model": "Sacred Flame", "bg": "linear-gradient(135deg, #b92b27, #1565c0)", "img": NFT_IMG + "eternalcandle-38126.medium.jpg", "icon": "🕯️", "price": 10000, "weight": 22},
    "eternal_rose": {"name": "Eternal Rose #31812", "model": "Crimson Bloom", "bg": "linear-gradient(135deg, #cb2d3e, #ef473a)", "img": NFT_IMG + "eternalrose-31812.medium.jpg", "icon": "🌹", "price": 7000, "weight": 28},
    "xmas_stocking": {"name": "Xmas Stocking #190470", "model": "Light Show (1%)", "bg": "linear-gradient(135deg, #11998e, #38ef7d)", "img": NFT_IMG + "xmasstocking-190470.medium.jpg", "icon": "🧦", "price": 3500, "weight": 37}
}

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
                        "text": "👋 Добро пожаловать в RubUp Stars 3D!\nЗабирай 10 000 ⭐ каждые 5 минут, играй в Рулетку, Краш, Мины и выбивай настоящие 3D NFT!",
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
        completed_tasks TEXT DEFAULT '',
        inventory TEXT DEFAULT ''
    )""")
    try:
        c.execute("ALTER TABLE users ADD COLUMN inventory TEXT DEFAULT ''")
    except Exception:
        pass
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

class BetReq(BaseModel):
    user_id: int
    bet: int

class WinReq(BaseModel):
    user_id: int
    amount: int

class SellReq(BaseModel):
    user_id: int
    index: int

def get_user(user_id: int):
    conn = sqlite3.connect("game.db")
    c = conn.cursor()
    c.execute("SELECT balance, last_claim, completed_tasks, inventory FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, balance, last_claim, completed_tasks, inventory) VALUES (?, 10000, 0, '', '')", (user_id,))
        conn.commit()
        row = (10000, 0, "", "")
    conn.close()
    inv = row[3].split(",") if row[3] else []
    tasks = row[2].split(",") if row[2] else []
    return {"balance": row[0], "last_claim": row[1], "tasks": tasks, "inventory": inv}

@app.get("/", response_class=HTMLResponse)
def index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/state")
def api_state(req: UserReq):
    user = get_user(req.user_id)
    now = int(time.time())
    wait_seconds = max(0, 300 - (now - user["last_claim"]))
    return {"balance": user["balance"], "wait_seconds": wait_seconds, "tasks": user["tasks"], "inventory": user["inventory"], "catalog": NFT_CATALOG}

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
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ?, completed_tasks = ? WHERE user_id = ?", (new_balance, ",".join(user["tasks"]), req.user_id))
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

@app.post("/api/bet")
def api_bet(req: BetReq):
    user = get_user(req.user_id)
    if req.bet <= 0 or req.bet > user["balance"]:
        return {"ok": False, "error": "Недостаточно звезд"}
    new_balance = user["balance"] - req.bet
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, req.user_id))
    conn.commit()
    conn.close()
    return {"ok": True, "balance": new_balance}

@app.post("/api/win")
def api_win(req: WinReq):
    user = get_user(req.user_id)
    new_balance = user["balance"] + max(0, req.amount)
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, req.user_id))
    conn.commit()
    conn.close()
    return {"ok": True, "balance": new_balance}

@app.post("/api/open_case")
def api_open_case(req: UserReq):
    case_price = 10000
    user = get_user(req.user_id)
    if user["balance"] < case_price:
        return {"ok": False, "error": "Нужно 10 000 ⭐ для открытия кейса"}
    keys = list(NFT_CATALOG.keys())
    weights = [NFT_CATALOG[k]["weight"] for k in keys]
    won_key = random.choices(keys, weights=weights, k=1)[0]
    user["inventory"].append(won_key)
    new_balance = user["balance"] - case_price
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?", (new_balance, ",".join(user["inventory"]), req.user_id))
    conn.commit()
    conn.close()
    return {"ok": True, "won_key": won_key, "balance": new_balance, "inventory": user["inventory"]}

@app.post("/api/sell_nft")
def api_sell_nft(req: SellReq):
    user = get_user(req.user_id)
    inv = user["inventory"]
    if req.index < 0 or req.index >= len(inv):
        return {"ok": False, "error": "Предмет не найден"}
    nft_key = inv.pop(req.index)
    price = NFT_CATALOG.get(nft_key, {}).get("price", 1000)
    new_balance = user["balance"] + price
    conn = sqlite3.connect("game.db")
    conn.execute("UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?", (new_balance, ",".join(inv), req.user_id))
    conn.commit()
    conn.close()
    return {"ok": True, "balance": new_balance, "inventory": inv}
