import asyncio
import logging
from datetime import date, datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import OZON_SHOPS, WB_SHOPS, GROUP_CHAT_ID
from shops.ozon import build_ozon_clients
from shops.wildberries import build_wb_clients
from reports.builder import build_shop_report, build_united_report

logger = logging.getLogger(__name__)

ALL_SHOP_CONFIGS = {**OZON_SHOPS, **WB_SHOPS}


# ── /start ─────────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Marketplace Report Bot*\n\n"
        "Commands:\n"
        "  /report — generate a report on demand\n"
        "  /status — check all shops are reachable\n\n"
        "Daily reports are sent automatically at 9:00 AM.",
        parse_mode="Markdown",
    )


# ── /status ────────────────────────────────────────────────────────────────────

async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ozon_clients = build_ozon_clients(OZON_SHOPS)
    lines = ["🔍 *Shop status check*\n"]
    for shop_id, client in ozon_clients.items():
        stock = await client.get_stock_levels()
        status = "✅ OK" if stock is not None else "❌ Unreachable"
        lines.append(f"{status} — {client.shop_name}")

    # WB shops (stubbed)
    for shop_id, cfg in WB_SHOPS.items():
        lines.append(f"⏳ WB not configured — {cfg['name']}")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# ── /report ────────────────────────────────────────────────────────────────────

async def cmd_report(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show platform selection keyboard."""
    keyboard = []

    if OZON_SHOPS:
        keyboard.append([InlineKeyboardButton("🛒 Ozon", callback_data="platform:ozon")])
    if WB_SHOPS:
        keyboard.append([InlineKeyboardButton("🟣 Wildberries", callback_data="platform:wb")])
    if len(ALL_SHOP_CONFIGS) > 1:
        keyboard.append([InlineKeyboardButton("📊 United report", callback_data="platform:united")])

    await update.message.reply_text(
        "Choose a platform:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ── Callback handler ───────────────────────────────────────────────────────────

async def handle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    # ── Platform selected → show shop picker ──
    if data.startswith("platform:"):
        platform = data.split(":")[1]

        if platform == "united":
            await _send_period_keyboard(query, "united:all")
            return

        shops = OZON_SHOPS if platform == "ozon" else WB_SHOPS
        if not shops:
            await query.edit_message_text("No shops configured for this platform yet.")
            return

        keyboard = [
            [InlineKeyboardButton(cfg["name"], callback_data=f"shop:{shop_id}")]
            for shop_id, cfg in shops.items()
        ]
        keyboard.append([InlineKeyboardButton("Both shops", callback_data=f"shop:both_{platform}")])
        await query.edit_message_text(
            "Choose a shop:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    # ── Shop selected → show period picker ──
    elif data.startswith("shop:"):
        shop_key = data.split(":", 1)[1]
        await _send_period_keyboard(query, shop_key)

    # ── Period selected → generate and send report ──
    elif data.startswith("period:"):
        parts = data.split(":")
        period = parts[-1]
        shop_key = ":".join(parts[1:-1])
        report_date = _resolve_date(period)
        await query.edit_message_text("⏳ Generating report...")
        try:
            await _deliver_report(query, shop_key, report_date)
        except Exception:
            logger.exception("Report generation failed")
            await query.edit_message_text(
                "❌ Failed to generate report. Please try again later."
            )


async def _send_period_keyboard(query, shop_key: str):
    keyboard = [
        [InlineKeyboardButton("Today", callback_data=f"period:{shop_key}:today")],
        [InlineKeyboardButton("Yesterday", callback_data=f"period:{shop_key}:yesterday")],
        [InlineKeyboardButton("This week", callback_data=f"period:{shop_key}:week")],
        [InlineKeyboardButton("This month", callback_data=f"period:{shop_key}:month")],
    ]
    await query.edit_message_text(
        "Choose a period:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


def _resolve_date(period: str) -> date:
    today = date.today()
    if period == "today":
        return today
    if period == "yesterday":
        return today - timedelta(days=1)
    if period == "week":
        return today - timedelta(days=today.weekday())
    if period == "month":
        return today.replace(day=1)
    return today - timedelta(days=1)


async def _deliver_report(query, shop_key: str, report_date: date):
    shop_names = {sid: cfg["name"] for sid, cfg in ALL_SHOP_CONFIGS.items()}
    bot = query.get_bot()
    chat_id = query.message.chat_id

    if shop_key == "united:all":
        msg = await asyncio.to_thread(build_united_report, shop_names, report_date)
        await bot.send_message(chat_id=chat_id, text=msg, parse_mode="Markdown")

    elif shop_key.startswith("both_"):
        platform = shop_key.split("_", 1)[1]
        shops = OZON_SHOPS if platform == "ozon" else WB_SHOPS
        for shop_id, cfg in shops.items():
            msg = await asyncio.to_thread(build_shop_report, shop_id, cfg["name"], report_date)
            await bot.send_message(chat_id=chat_id, text=msg, parse_mode="Markdown")

    else:
        cfg = ALL_SHOP_CONFIGS.get(shop_key)
        if not cfg:
            await bot.send_message(chat_id=chat_id, text="Shop not found.")
            return
        msg = await asyncio.to_thread(build_shop_report, shop_key, cfg["name"], report_date)
        await bot.send_message(chat_id=chat_id, text=msg, parse_mode="Markdown")


def _parse_fetch_args(text: str) -> tuple[date, date]:
    parts = text.strip().split()
    if len(parts) == 1:
        yesterday = date.today() - timedelta(days=1)
        return yesterday, yesterday

    if len(parts) == 2:
        from_date = datetime.strptime(parts[1], "%Y-%m-%d").date()
        return from_date, date.today() - timedelta(days=1)

    if len(parts) == 3:
        from_date = datetime.strptime(parts[1], "%Y-%m-%d").date()
        to_date = datetime.strptime(parts[2], "%Y-%m-%d").date()
        return from_date, to_date

    raise ValueError("Usage: /fetch [YYYY-MM-DD] [YYYY-MM-DD]")


async def cmd_fetch(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    from shops.ozon import build_ozon_clients
    from config import OZON_SHOPS
    from db.database import get_conn

    try:
        from_date, to_date = _parse_fetch_args(update.message.text or "")
    except ValueError as exc:
        await update.message.reply_text(str(exc))
        return

    latest_date = date.today() - timedelta(days=1)
    if to_date > latest_date:
        await update.message.reply_text(
            f"❌ You can only fetch data through {latest_date.isoformat()}."
        )
        return

    if from_date > to_date:
        await update.message.reply_text("❌ Start date must be on or before the end date.")
        return

    await update.message.reply_text(
        f"⏳ Fetching sales data from Ozon from {from_date.isoformat()} to {to_date.isoformat()}..."
    )

    clients = build_ozon_clients(OZON_SHOPS)
    total = 0
    current_date = from_date

    while current_date <= to_date:
        for shop_id, client in clients.items():
            try:
                sales = await client.get_sales(current_date, current_date)
                with get_conn() as conn:
                    for item in sales:
                        conn.execute("""
                            INSERT OR REPLACE INTO sales_history
                                (shop_id, date, sku_id, sku_name, units_sold, revenue, returns)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (
                            shop_id, current_date.isoformat(),
                            item["sku_id"], item["sku_name"],
                            item["units_sold"], item["revenue"], item["returns"],
                        ))
                await update.message.reply_text(
                    f"✅ {client.shop_name} {current_date.isoformat()}: {len(sales)} items saved"
                )
                total += len(sales)
            except Exception as e:
                await update.message.reply_text(
                    f"❌ {client.shop_name} {current_date.isoformat()} failed: {e}"
                )
        current_date += timedelta(days=1)

    if from_date == to_date:
        await update.message.reply_text(
            f"Done! {total} records saved for {from_date.isoformat()}. Try /report now."
        )
    else:
        await update.message.reply_text(
            f"Done! {total} records saved from {from_date.isoformat()} to {to_date.isoformat()}. Try /report now."
        )