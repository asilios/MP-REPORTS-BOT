import logging
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler
from scheduler.jobs import setup_scheduler
from bot.handlers import (
    cmd_start,
    cmd_report,
    cmd_status,
    cmd_fetch,
    handle_callback,
)
from config import BOT_TOKEN
from db.database import init_db

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("report", cmd_report))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("fetch", cmd_fetch))
    app.add_handler(CallbackQueryHandler(handle_callback))

    init_db()
    setup_scheduler(app)

    logger.info("Bot started.")
    app.run_polling()


if __name__ == "__main__":
    main()