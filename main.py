import os
import sqlite3
import time
import random
import threading
import requests

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
APP_URL = os.environ.get("APP_URL", "https://rubup-freestars.onrender.com/")
TG_API = "https://api.telegram.org/bot"
NFT_IMG = "https://fragment.com"

app = FastAPI(title="StarPlay")
DB_NAME = "game.db"

NFT_CATALOG = {
    "chill_flame": {
        "name": "Chill Flame #174414", "model": "Flamethrower",
        "bg": "linear-gradient(135deg,#ff4b2b,#ff416c)",
        "img": NFT_IMG + "/nft/chillflame-174414.medium.jpg",
        "icon": "🔥", "price": 150000, "weight": 2
    },
    "pepe_milano": {
        "name": "Plush Pepe #1240", "model": "Milano",
        "bg": "linear-gradient(135deg,#4b6cb7,#182848)",
        "img": NFT_IMG + "/nft/plushpepe-1240.medium.jpg",
        "icon": "🐸", "price": 100000, "weight": 4
    },
    "pepe_kungfu": {
        "name": "Plush Pepe #1620", "model": "Kung Fu Pepe",
        "bg": "linear-gradient(135deg,#f12711,#f5af19)",
        "img": NFT_IMG + "/nft/plushpepe-1620.medium.jpg",
        "icon": "🥋", "price": 80000, "weight": 5
    },
    "scared_cat": {
        "name": "Scared Cat #14773", "model": "Cat Nukem",
        "bg": "linear-gradient(135deg,#134e5e,#71b280)",
        "img": NFT_IMG + "/nft/scaredcat-14773.medium.jpg",
        "icon": "🐱", "price": 45000, "weight": 8
    },
    "witch_hat": {
        "name": "Witch Hat #6077", "model": "Mystic Hat",
        "bg": "linear-gradient(135deg,#654ea3,#eaafc8)",
        "img": NFT_IMG + "/nft/witchhat-6077.medium.jpg",
        "icon": "🧙‍♀️", "price": 30000, "weight": 11
    },
    "input_key": {
        "name": "Input Key #19056", "model": "Black Hole",
        "bg": "linear-gradient(135deg,#603813,#b29f94)",
        "img": NFT_IMG + "/nft/inputkey-19056.medium.jpg",
        "icon": "🔑", "price": 20000, "weight": 15
    },
    "hex_pot": {
        "name": "Hex Pot #23284", "model": "Full Moon",
        "bg": "linear-gradient(135deg,#56ab2f,#a8e063)",
        "img": NFT_IMG + "/nft/hexpot-23284.medium.jpg",
        "icon": "🧪", "price": 15000, "weight": 18
    },
    "eternal_candle": {
        "name": "Eternal Candle #38126", "model": "Sacred Flame",
        "bg": "linear-gradient(135deg,#b92b27,#1565c0)",
        "img": NFT_IMG + "/nft/eternalcandle-38126.medium.jpg",
        "icon": "🕯️", "price": 10000, "weight": 22
    },
    "eternal_rose": {
        "name": "Eternal Rose #31812", "model": "Crimson Bloom",
        "bg": "linear-gradient(135deg,#cb2d3e,#ef473a)",
        "img": NFT_IMG + "/nft/eternalrose-31812.medium.jpg",
        "icon": "🌹", "price": 7000, "weight": 28
    },
    "xmas_stocking": {
        "name": "Xmas Stocking #190470", "model": "Light Show",
        "bg": "linear-gradient(135deg,#11998e,#38ef7d)",
        "img": NFT_IMG + "/nft/xmasstocking-190470.medium.jpg",
        "icon": "🧦", "price": 3500, "weight": 37
    }
}


def db():
    conn = sqlite3.connect(DB_NAME, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 20000")
    return conn


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance INTEGER DEFAULT 10000,
                last_claim INTEGER DEFAULT 0,
                completed_tasks TEXT DEFAULT '',
                inventory TEXT DEFAULT ''
            )
        """)


init_db()


class UserReq(BaseModel):
    user_id: int


class TaskReq(BaseModel):
    user_id: int
    task_id: str


class SpinReq(BaseModel):
    user_id: int
    bet: int = Field(gt=0, le=100000000)
    color: str


class BetReq(BaseModel):
    user_id: int
    bet: int = Field(gt=0, le=100000000)


class WinReq(BaseModel):
    user_id: int
    amount: int = Field(ge=0, le=100000000)


class SellReq(BaseModel):
    user_id: int
    index: int = Field(ge=0)


class UpgradeReq(BaseModel):
    user_id: int
    inventory_index: int = Field(ge=0)
    target_key: str


def get_user(user_id):
    with db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,)
        )
        row = conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()

    return {
        "balance": row["balance"],
        "last_claim": row["last_claim"],
        "tasks": row["completed_tasks"].split(",")
                 if row["completed_tasks"] else [],
        "inventory": row["inventory"].split(",")
                     if row["inventory"] else []
    }


def save_inventory(conn, user_id, inventory):
    conn.execute(
        "UPDATE users SET inventory = ? WHERE user_id = ?",
        (",".join(inventory), user_id)
    )


def bot_polling():
    if not BOT_TOKEN:
        return

    offset = 0
    while True:
        try:
            response = requests.get(
                f"{TG_API}{BOT_TOKEN}/getUpdates",
                params={"offset": offset, "timeout": 25},
                timeout=30
            )
            data = response.json()

            for item in data.get("result", []):
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                chat_id = msg.get("chat", {}).get("id")

                if chat_id:
                    requests.post(
                        f"{TG_API}{BOT_TOKEN}/sendMessage",
                        json={
                            "chat_id": chat_id,
                            "text": (
                                "👋 Добро пожаловать в StarPlay!\n"
                                "Забирай бесплатные звёзды и играй!"
                            ),
                            "reply_markup": {
                                "inline_keyboard": [[{
                                    "text": "🎮 Играть",
                                    "web_app": {"url": APP_URL}
                                }]]
                            }
                        },
                        timeout=10
                    )
        except Exception:
            time.sleep(3)


if BOT_TOKEN:
    threading.Thread(target=bot_polling, daemon=True).start()


@app.get("/", response_class=HTMLResponse)
def index():
    try:
        with open("index.html", "r", encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        return HTMLResponse(
            "<h2>Не найден index.html. Добавь index.html рядом с main.py.</h2>",
            status_code=500
        )


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/state")
def api_state(req: UserReq):
    user = get_user(req.user_id)
    wait = max(0, 300 - (int(time.time()) - user["last_claim"]))
    return {
        "balance": user["balance"],
        "wait_seconds": wait,
        "tasks": user["tasks"],
        "inventory": user["inventory"],
        "catalog": NFT_CATALOG
    }


@app.post("/api/claim")
def api_claim(req: UserReq):
    now = int(time.time())

    # Транзакция начинается ДО INSERT. Это устраняет ошибку
    # SQLite "cannot start a transaction within a transaction".
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")

        conn.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
            (req.user_id,)
        )

        row = conn.execute(
            "SELECT balance, last_claim FROM users WHERE user_id = ?",
            (req.user_id,)
        ).fetchone()

        remaining = 300 - (now - row["last_claim"])
        if remaining > 0:
            return {
                "ok": False,
                "wait_seconds": remaining,
                "error": "Бонус пока недоступен"
            }

        new_balance = row["balance"] + 10000
        conn.execute(
            "UPDATE users SET balance = ?, last_claim = ? WHERE user_id = ?",
            (new_balance, now, req.user_id)
        )

    return {"ok": True, "balance": new_balance, "wait_seconds": 300}


@app.post("/api/task")
def api_task(req: TaskReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
            (req.user_id,)
        )
        row = conn.execute(
            "SELECT balance, completed_tasks FROM users WHERE user_id = ?",
            (req.user_id,)
        ).fetchone()

        tasks = row["completed_tasks"].split(",") if row["completed_tasks"] else []
        if req.task_id in tasks:
            return {"ok": False, "error": "Задание уже выполнено"}

        tasks.append(req.task_id)
        new_balance = row["balance"] + 5000
        conn.execute(
            "UPDATE users SET balance = ?, completed_tasks = ? WHERE user_id = ?",
            (new_balance, ",".join(tasks), req.user_id)
        )

    return {"ok": True, "balance": new_balance, "tasks": tasks}


@app.post("/api/spin")
def api_spin(req: SpinReq):
    if req.color not in ("red", "black", "green"):
        return {"ok": False, "error": "Неверный цвет"}

    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT balance FROM users WHERE user_id = ?", (req.user_id,)
        ).fetchone()

        if not row:
            return {"ok": False, "error": "Пользователь не найден"}
        if req.bet > row["balance"]:
            return {"ok": False, "error": "Недостаточно звёзд"}

        roll = random.randint(0, 14)
        win_color = "green" if roll == 0 else "red" if roll <= 7 else "black"
        multiplier = (
            14 if win_color == "green" and req.color == "green"
            else 2 if win_color == req.color
            else 0
        )
        win_amount = req.bet * multiplier
        new_balance = row["balance"] - req.bet + win_amount

        conn.execute(
            "UPDATE users SET balance = ? WHERE user_id = ?",
            (new_balance, req.user_id)
        )

    return {
        "ok": True, "roll": roll, "win_color": win_color,
        "win_amount": win_amount, "balance": new_balance
    }


@app.post("/api/bet")
def api_bet(req: BetReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT balance FROM users WHERE user_id = ?", (req.user_id,)
        ).fetchone()

        if not row or req.bet > row["balance"]:
            return {"ok": False, "error": "Недостаточно звёзд"}

        new_balance = row["balance"] - req.bet
        conn.execute(
            "UPDATE users SET balance = ? WHERE user_id = ?",
            (new_balance, req.user_id)
        )

    return {"ok": True, "balance": new_balance}


@app.post("/api/win")
def api_win(req: WinReq):
    # Совместимость со старой клиентской версией игры.
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT balance FROM users WHERE user_id = ?", (req.user_id,)
        ).fetchone()

        if not row:
            return {"ok": False, "error": "Пользователь не найден"}

        new_balance = row["balance"] + req.amount
        conn.execute(
            "UPDATE users SET balance = ? WHERE user_id = ?",
            (new_balance, req.user_id)
        )

    return {"ok": True, "balance": new_balance}


@app.post("/api/open_case")
def api_open_case(req: UserReq):
    case_price = 10000

    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)", (req.user_id,)
        )
        row = conn.execute(
            "SELECT balance, inventory FROM users WHERE user_id = ?",
            (req.user_id,)
        ).fetchone()

        if row["balance"] < case_price:
            return {
                "ok": False,
                "error": "Нужно 10 000 ⭐ для открытия кейса"
            }

        inventory = row["inventory"].split(",") if row["inventory"] else []
        keys = list(NFT_CATALOG.keys())
        weights = [NFT_CATALOG[key]["weight"] for key in keys]
        won_key = random.choices(keys, weights=weights, k=1)[0]
        inventory.append(won_key)
        new_balance = row["balance"] - case_price

        conn.execute(
            "UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?",
            (new_balance, ",".join(inventory), req.user_id)
        )

    return {
        "ok": True, "won_key": won_key,
        "balance": new_balance, "inventory": inventory
    }


@app.post("/api/sell_nft")
def api_sell_nft(req: SellReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT balance, inventory FROM users WHERE user_id = ?",
            (req.user_id,)
        ).fetchone()

        if not row:
            return {"ok": False, "error": "Пользователь не найден"}

        inventory = row["inventory"].split(",") if row["inventory"] else []
        if req.index >= len(inventory):
            return {"ok": False, "error": "Предмет не найден"}

        nft_key = inventory.pop(req.index)
        price = NFT_CATALOG.get(nft_key, {}).get("price", 1000)
        new_balance = row["balance"] + price

        conn.execute(
            "UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?",
            (new_balance, ",".join(inventory), req.user_id)
        )

    return {"ok": True, "balance": new_balance, "inventory": inventory}
import hashlib
import hmac
import json
import secrets
from typing import Optional
from urllib.parse import parse_qsl


class UpgradeIn(BaseModel):
    user_id: int
    init_data: str = ""
    index: Optional[int] = None
    stars: Optional[int] = None
    target: str


def check_telegram(init_data, user_id):
    if not BOT_TOKEN:
        return False
    try:
        data = dict(parse_qsl(init_data, keep_blank_values=True))
        received = data.pop("hash")
        text = "\n".join(f"{k}={data[k]}" for k in sorted(data))
        key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        good = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
        fresh = time.time() - int(data["auth_date"]) < 86400
        same = json.loads(data["user"])["id"] == user_id
        return hmac.compare_digest(good, received) and fresh and same
    except Exception:
        return False


import hashlib
import hmac
import json
import secrets
from typing import Optional
from urllib.parse import parse_qsl


class UpgradeIn(BaseModel):
    user_id: int
    init_data: str = ""
    index: Optional[int] = None
    stars: Optional[int] = None
    target: str


def check_telegram(init_data, user_id):
    if not BOT_TOKEN:
        return False
    try:
        data = dict(parse_qsl(init_data, keep_blank_values=True))
        received = data.pop("hash")
        text = "\n".join(f"{k}={data[k]}" for k in sorted(data))
        key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        good = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
        fresh = time.time() - int(data["auth_date"]) < 86400
        same = json.loads(data["user"])["id"] == user_id
        return hmac.compare_digest(good, received) and fresh and same
    except Exception:
        return False


import hashlib
import hmac
import json
import secrets
from typing import Optional
from urllib.parse import parse_qsl


class UpgradeIn(BaseModel):
    user_id: int
    init_data: str = ""
    index: Optional[int] = None
    stars: Optional[int] = None
    target: str


def check_telegram(init_data, user_id):
    if not BOT_TOKEN:
        return False
    try:
        data = dict(parse_qsl(init_data, keep_blank_values=True))
        received = data.pop("hash")
        text = "\n".join(f"{k}={data[k]}" for k in sorted(data))
        key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        good = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
        fresh = time.time() - int(data["auth_date"]) < 86400
        same = json.loads(data["user"])["id"] == user_id
        return hmac.compare_digest(good, received) and fresh and same
    except Exception:
        return False


@app.post("/api/upgrade")
def api_upgrade(req: UpgradeIn):
    if not check_telegram(req.init_data, req.user_id):
        return {"ok": False, "error": "Откройте игру заново через бота"}
    if req.target not in NFT_CATALOG:
        return {"ok": False, "error": "Нет такого подарка"}

    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT balance, inventory FROM users WHERE user_id = ?",
            (req.user_id,)
        ).fetchone()
        if not row:
            return {"ok": False, "error": "Пользователь не найден"}

        balance = row["balance"]
        inventory = row["inventory"].split(",") if row["inventory"] else []

        if req.index is not None:
            if not 0 <= req.index < len(inventory):
                return {"ok": False, "error": "Предмет не найден"}
            stake = NFT_CATALOG.get(inventory[req.index], {}).get("price", 0)
        else:
            stake = req.stars or 0
            if not 100 <= stake <= balance:
                return {"ok": False, "error": "Недостаточно звёзд (минимум 100)"}

        price = NFT_CATALOG[req.target]["price"]
        if stake <= 0 or price <= stake:
            return {"ok": False, "error": "Цель должна быть дороже ставки"}

        chance = min(0.75, 0.95 * stake / price)
        roll = secrets.randbelow(1_000_000) / 1_000_000
        win = roll < chance

        if req.index is not None:
            inventory.pop(req.index)
        else:
            balance -= stake
        if win:
            inventory.append(req.target)

        conn.execute(
            "UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?",
            (balance, ",".join(inventory), req.user_id)
        )

    return {"ok": True, "win": win, "roll": roll,
            "balance": balance, "inventory": inventory}
