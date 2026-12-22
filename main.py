import os
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBAPP_URL = "https://onrender.com"  # замени на свою ссылку с Render

bot = telebot.TeleBot(BOT_TOKEN)

@bot.message_handler(commands=['start'])
def start(message):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎮 Играть в StarPlay", web_app=WebAppInfo(url=WEBAPP_URL)))
    bot.send_message(
        message.chat.id,
        "Добро пожаловать в StarPlay! Забирай 10 000 ⭐ каждые 5 минут и выбивай NFT:",
        reply_markup=markup
    )

bot.infinity_polling()


BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
APP_URL = "https://onrender.com"
TG_API = "https://" + "api.telegram.org/bot"
NFT_IMG = "https://" + "https://fragment.com"

app = FastAPI(title="StarPlay")
DB_NAME = "game.db"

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

def db():
    conn = sqlite3.connect(DB_NAME, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 20000")
    return conn

def init_db():
    with db() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 10000, last_claim INTEGER DEFAULT 0, completed_tasks TEXT DEFAULT '', inventory TEXT DEFAULT '')")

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

class UpgradeReq(BaseModel):
    user_id: int
    from_index: int
    target_key: str

def get_user(user_id: int):
    with db() as conn:
        conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return {
        "balance": row["balance"],
        "last_claim": row["last_claim"],
        "tasks": row["completed_tasks"].split(",") if row["completed_tasks"] else list(),
        "inventory": row["inventory"].split(",") if row["inventory"] else list()
    }
def bot_polling():
    if not BOT_TOKEN:
        return
    offset = 0
    while True:
        try:
            res = requests.get(f"{TG_API}{BOT_TOKEN}/getUpdates", params={"offset": offset, "timeout": 25}, timeout=30).json()
            for item in res.get("result", list()):
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                chat_id = msg.get("chat", {}).get("id")
                if chat_id:
                    requests.post(f"{TG_API}{BOT_TOKEN}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": "👋 Добро пожаловать в StarPlay!\nЗабирай 10 000 ⭐ каждые 5 минут, крути рулетку и выбивай 3D NFT!",
                        "reply_markup": {"inline_keyboard": [[{"text": "🎮 Играть", "web_app": {"url": APP_URL}}]]}
                    }, timeout=10)
        except Exception:
            time.sleep(3)

if BOT_TOKEN:
    threading.Thread(target=bot_polling, daemon=True).start()

@app.get("/", response_class=HTMLResponse)
def index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/state")
def api_state(req: UserReq):
    user = get_user(req.user_id)
    wait = max(0, 300 - (int(time.time()) - user["last_claim"]))
    return {"balance": user["balance"], "wait_seconds": wait, "tasks": user["tasks"], "inventory": user["inventory"], "catalog": NFT_CATALOG}

@app.post("/api/claim")
def api_claim(req: UserReq):
    now = int(time.time())
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (req.user_id,))
        row = conn.execute("SELECT balance, last_claim FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        remaining = 300 - (now - row["last_claim"])
        if remaining > 0:
            return {"ok": False, "wait_seconds": remaining, "error": "Бонус пока недоступен"}
        new_balance = row["balance"] + 10000
        conn.execute("UPDATE users SET balance = ?, last_claim = ? WHERE user_id = ?", (new_balance, now, req.user_id))
    return {"ok": True, "balance": new_balance, "wait_seconds": 300}

@app.post("/api/task")
def api_task(req: TaskReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (req.user_id,))
        row = conn.execute("SELECT balance, completed_tasks FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        tasks = row["completed_tasks"].split(",") if row["completed_tasks"] else list()
        if req.task_id in tasks:
            return {"ok": False, "error": "Задание уже выполнено"}
        tasks.append(req.task_id)
        new_balance = row["balance"] + 5000
        conn.execute("UPDATE users SET balance = ?, completed_tasks = ? WHERE user_id = ?", (new_balance, ",".join(tasks), req.user_id))
    return {"ok": True, "balance": new_balance, "tasks": tasks}

@app.post("/api/spin")
def api_spin(req: SpinReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        if not row or req.bet <= 0 or req.bet > row["balance"]:
            return {"ok": False, "error": "Недостаточно звёзд"}
        roll = random.randint(0, 14)
        win_color = "green" if roll == 0 else ("red" if roll <= 7 else "black")
        multiplier = 14 if (win_color == "green" and req.color == "green") else (2 if win_color == req.color else 0)
        win_amount = req.bet * multiplier
        new_balance = row["balance"] - req.bet + win_amount
        conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, req.user_id))
    return {"ok": True, "roll": roll, "win_color": win_color, "win_amount": win_amount, "balance": new_balance}

@app.post("/api/bet")
def api_bet(req: BetReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        if not row or req.bet <= 0 or req.bet > row["balance"]:
            return {"ok": False, "error": "Недостаточно звёзд"}
        new_balance = row["balance"] - req.bet
        conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, req.user_id))
    return {"ok": True, "balance": new_balance}

@app.post("/api/win")
def api_win(req: WinReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        new_balance = row["balance"] + max(0, req.amount)
        conn.execute("UPDATE users SET balance = ? WHERE user_id = ?", (new_balance, req.user_id))
    return {"ok": True, "balance": new_balance}

@app.post("/api/open_case")
def api_open_case(req: UserReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT balance, inventory FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        if not row or row["balance"] < 10000:
            return {"ok": False, "error": "Нужно 10 000 ⭐ для открытия кейса"}
        inv = row["inventory"].split(",") if row["inventory"] else list()
        keys = list(NFT_CATALOG.keys())
        weights = [NFT_CATALOG[k]["weight"] for k in keys]
        won_key = random.choices(keys, weights=weights, k=1)[0]
        inv.append(won_key)
        new_balance = row["balance"] - 10000
        conn.execute("UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?", (new_balance, ",".join(inv), req.user_id))
    return {"ok": True, "won_key": won_key, "balance": new_balance, "inventory": inv}

@app.post("/api/sell_nft")
def api_sell_nft(req: SellReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT balance, inventory FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        inv = row["inventory"].split(",") if row["inventory"] else list()
        if req.index < 0 or req.index >= len(inv):
            return {"ok": False, "error": "Предмет не найден"}
        nft_key = inv.pop(req.index)
        price = NFT_CATALOG.get(nft_key, {}).get("price", 1000)
        new_balance = row["balance"] + price
        conn.execute("UPDATE users SET balance = ?, inventory = ? WHERE user_id = ?", (new_balance, ",".join(inv), req.user_id))
    return {"ok": True, "balance": new_balance, "inventory": inv}

@app.post("/api/upgrade_nft")
def api_upgrade_nft(req: UpgradeReq):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT inventory FROM users WHERE user_id = ?", (req.user_id,)).fetchone()
        inv = row["inventory"].split(",") if row["inventory"] else list()
        if req.from_index < 0 or req.from_index >= len(inv) or req.target_key not in NFT_CATALOG:
            return {"ok": False, "error": "Выбери свой NFT и цель"}
        from_price = NFT_CATALOG[inv[req.from_index]]["price"]
        target_price = NFT_CATALOG[req.target_key]["price"]
        if target_price <= from_price:
            return {"ok": False, "error": "Цель должна быть дороже твоего NFT"}
        chance = min(85.0, round((from_price / target_price) * 85.0, 1))
        roll = round(random.uniform(0, 100), 2)
        success = roll <= chance
        inv.pop(req.from_index)
        if success:
            inv.append(req.target_key)
        conn.execute("UPDATE users SET inventory = ? WHERE user_id = ?", (",".join(inv), req.user_id))
    return {"ok": True, "success": success, "chance": chance, "roll": roll, "inventory": inv}
