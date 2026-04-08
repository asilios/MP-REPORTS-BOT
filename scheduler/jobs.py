import logging
from datetime import date, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from config import (
    OZON_SHOPS, WB_SHOPS, GROUP_CHAT_ID,
    DAILY_REPORT_HOUR, DAILY_REPORT_MINUTE, TIMEZONE,
    REVIEW_CHECK_HOURS, STOCK_CHECK_HOURS,
)
from shops.ozon import build_ozon_clients
from shops.wildberries import build_wb_clients
from reports.builder import build_shop_report, build_united_report
from alerts.checks import check_low_stock, check_bad_reviews
from db.database import get_conn

logger = logging.getLogger(__name__)


async def save_daily_sales(clients: dict):
    """Fetch and store yesterday's sales for all shops."""
    yesterday = date.today() - timedelta(days=1)
    for shop_id, client in clients.items():
        sales = await client.get_sales(yesterday, yesterday)
        with get_conn() as conn:
            for item in sales:
                conn.execute("""
                    INSERT OR REPLACE INTO sales_history
                        (shop_id, date, sku_id, sku_name, units_sold, revenue, returns)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    shop_id, yesterday.isoformat(),
                    item["sku_id"], item["sku_name"],
                    item["units_sold"], item["revenue"], item["returns"],
                ))
        logger.info(f"[{shop_id}] Saved {len(sales)} sales records for {yesterday}")


async def send_daily_reports(bot):
    """
    Main daily job — runs at 9am.
    1. Fetch + save yesterday's sales
    2. Send per-shop reports
    3. Send united report
    """
    all_clients = {
        **build_ozon_clients(OZON_SHOPS),
        **build_wb_clients(WB_SHOPS),
    }
    shop_names = {
        sid: cfg["name"]
        for sid, cfg in {**OZON_SHOPS, **WB_SHOPS}.items()
    }
    yesterday = date.today() - timedelta(days=1)

    await save_daily_sales(all_clients)

    # Send individual shop reports
    for shop_id, client in all_clients.items():
        msg = build_shop_report(shop_id, client.shop_name, yesterday)
        await bot.send_message(chat_id=GROUP_CHAT_ID, text=msg, parse_mode="Markdown")

    # Send united report last (acts as summary)
    united_msg = build_united_report(shop_names, yesterday)
    await bot.send_message(chat_id=GROUP_CHAT_ID, text=united_msg, parse_mode="Markdown")

    logger.info("Daily reports sent.")


async def run_stock_check(bot):
    all_clients = {
        **build_ozon_clients(OZON_SHOPS),
        **build_wb_clients(WB_SHOPS),
    }
    await check_low_stock(all_clients, bot, GROUP_CHAT_ID)


async def run_review_check(bot):
    all_clients = {
        **build_ozon_clients(OZON_SHOPS),
        **build_wb_clients(WB_SHOPS),
    }
    await check_bad_reviews(all_clients, bot, GROUP_CHAT_ID)


def setup_scheduler(app):
    """Register all scheduled jobs. Called once at startup."""
    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    bot = app.bot

    # Daily report at 9:00 AM
    scheduler.add_job(
        lambda: app.create_task(send_daily_reports(bot)),
        CronTrigger(hour=DAILY_REPORT_HOUR, minute=DAILY_REPORT_MINUTE, timezone=TIMEZONE),
        id="daily_reports",
        name="Daily sales reports",
        replace_existing=True,
    )

    # Stock check every 6 hours
    scheduler.add_job(
        lambda: app.create_task(run_stock_check(bot)),
        IntervalTrigger(hours=STOCK_CHECK_HOURS),
        id="stock_check",
        name="Low stock check",
        replace_existing=True,
    )

    # Review check every 2 hours
    scheduler.add_job(
        lambda: app.create_task(run_review_check(bot)),
        IntervalTrigger(hours=REVIEW_CHECK_HOURS),
        id="review_check",
        name="Bad review check",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler started with 3 jobs.")
