import os
from dotenv import load_dotenv

load_dotenv()

# ── Telegram ──────────────────────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN")           # Your bot token from @BotFather
GROUP_CHAT_ID = os.getenv("GROUP_CHAT_ID")   # e.g. -1001234567890

# ── Ozon shops ────────────────────────────────────────
# Each shop needs its own Client-Id and Api-Key from seller.ozon.ru
OZON_SHOPS = {
    "ozon_a": {
        "name": "Ozon Shop A",           # Change to your real shop name
        "client_id": os.getenv("OZON_A_CLIENT_ID"),
        "api_key": os.getenv("OZON_A_API_KEY"),
    },
    "ozon_b": {
        "name": "Ozon Shop B",           # Change to your real shop name
        "client_id": os.getenv("OZON_B_CLIENT_ID"),
        "api_key": os.getenv("OZON_B_API_KEY"),
    },
}

# ── Wildberries shops ─────────────────────────────────
# Leave empty for now — fill in when you get WB API keys
WB_SHOPS = {
    # "wb_c": {
    #     "name": "WB Shop C",
    #     "api_key": os.getenv("WB_C_API_KEY"),
    # },
    # "wb_d": {
    #     "name": "WB Shop D",
    #     "api_key": os.getenv("WB_D_API_KEY"),
    # },
}

# All shops combined — used for united report
ALL_SHOPS = {**OZON_SHOPS, **WB_SHOPS}

# ── Alert settings ────────────────────────────────────
LOW_STOCK_THRESHOLD = 10       # Alert when stock drops below this
SPIKE_DROP_THRESHOLD = 0.50    # 50% deviation from 30-day average
REVIEW_CHECK_HOURS = 2         # Check for bad reviews every N hours
STOCK_CHECK_HOURS = 6          # Check stock levels every N hours

# ── Scheduler ─────────────────────────────────────────
DAILY_REPORT_HOUR = 9          # 9:00 AM
DAILY_REPORT_MINUTE = 0
TIMEZONE = "Asia/Tashkent"
