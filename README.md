# Marketplace Report Bot

Telegram bot that sends daily sales reports and alerts for Ozon and Wildberries shops.

## Features
- Daily 9am report for each shop + united report
- Low stock alerts (under 10 units) — checks every 6 hours
- Sales spike/drop alerts (±50% vs 30-day avg) — bundled into daily report
- Bad review alerts (1-2 stars) — checks every 2 hours

---

## Setup

### 1. Create your bot
1. Open Telegram, message @BotFather
2. Send `/newbot` and follow the steps
3. Copy the token you receive

### 2. Get your group chat ID
1. Add your bot to the group chat
2. Make it an admin
3. Message @getidsbot in the group to get the chat ID (starts with -100)

### 3. Get Ozon API keys
1. Go to seller.ozon.ru → Settings → API keys
2. Create keys for each shop separately
3. Copy the Client-Id and Api-Key for each

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and fill in all your values
```

### 5. Install dependencies
```bash
pip install -r requirements.txt
```

### 6. Run locally
```bash
python main.py
```

---

## Deploy to Railway

1. Push this folder to a GitHub repo
2. Go to railway.app → New Project → Deploy from GitHub
3. Add all environment variables from your .env file
4. Deploy — Railway will keep the bot running 24/7

---

## Adding Wildberries later

1. Get your WB API keys from seller.wildberries.ru → Settings → API
2. Uncomment the WB_SHOPS section in `config.py`
3. Add WB_C_API_KEY and WB_D_API_KEY to your .env
4. Implement `get_sales`, `get_stock_levels`, `get_reviews` in `shops/wildberries.py`

---

## Project structure

```
main.py              — entry point
config.py            — all settings and shop credentials
bot/
  handlers.py        — /start, /report, /status commands + inline keyboards
shops/
  ozon.py            — Ozon API client
  wildberries.py     — WB API client (stubbed, ready to fill in)
reports/
  builder.py         — formats report messages
alerts/
  checks.py          — low stock + bad review logic
scheduler/
  jobs.py            — all scheduled jobs (daily reports, stock, reviews)
db/
  database.py        — SQLite setup and connection helper
```
