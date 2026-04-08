import logging
from datetime import date, datetime
from config import LOW_STOCK_THRESHOLD
from db.database import get_conn

logger = logging.getLogger(__name__)


# ── Low stock ──────────────────────────────────────────────────────────────────

async def check_low_stock(clients: dict, bot, chat_id: str):
    """
    Poll stock levels for all shops.
    Only alerts once per item — won't repeat until restocked above threshold.
    """
    for shop_id, client in clients.items():
        stock_items = await client.get_stock_levels()

        # Update snapshot in DB
        now = datetime.utcnow().isoformat()
        with get_conn() as conn:
            for item in stock_items:
                conn.execute("""
                    INSERT INTO stock_levels (shop_id, sku_id, sku_name, stock, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(shop_id, sku_id) DO UPDATE SET
                        stock = excluded.stock,
                        sku_name = excluded.sku_name,
                        updated_at = excluded.updated_at
                """, (shop_id, item["sku_id"], item["sku_name"], item["stock"], now))

        # Find items below threshold
        low_items = [i for i in stock_items if i["stock"] < LOW_STOCK_THRESHOLD]
        if not low_items:
            # Clear notified flags for fully restocked items
            with get_conn() as conn:
                conn.execute("DELETE FROM low_stock_notified WHERE shop_id = ?", (shop_id,))
            continue

        # Filter out items already notified
        with get_conn() as conn:
            already = {
                row["sku_id"]
                for row in conn.execute(
                    "SELECT sku_id FROM low_stock_notified WHERE shop_id = ?", (shop_id,)
                ).fetchall()
            }

        new_low = [i for i in low_items if i["sku_id"] not in already]
        if not new_low:
            continue

        # Build alert message
        lines = [f"⚠️ *Low stock — {client.shop_name}*", ""]
        for item in new_low:
            lines.append(f"  • {item['sku_name']} — *{item['stock']}* units left")
        lines += ["", "_Restock soon to avoid lost sales_"]

        await bot.send_message(chat_id=chat_id, text="\n".join(lines), parse_mode="Markdown")

        # Mark as notified
        with get_conn() as conn:
            for item in new_low:
                conn.execute("""
                    INSERT OR REPLACE INTO low_stock_notified (shop_id, sku_id, notified_at)
                    VALUES (?, ?, ?)
                """, (shop_id, item["sku_id"], now))

        logger.info(f"[{shop_id}] Low stock alert sent for {len(new_low)} items")


# ── Bad reviews ────────────────────────────────────────────────────────────────

async def check_bad_reviews(clients: dict, bot, chat_id: str):
    """
    Fetch recent reviews for all shops.
    Only alerts on reviews not seen before (tracked by review_id in DB).
    """
    for shop_id, client in clients.items():
        reviews = await client.get_reviews(limit=50)
        bad_reviews = [r for r in reviews if r["rating"] <= 2]

        if not bad_reviews:
            continue

        with get_conn() as conn:
            seen = {
                row["review_id"]
                for row in conn.execute(
                    "SELECT review_id FROM seen_reviews WHERE shop_id = ?", (shop_id,)
                ).fetchall()
            }

        new_bad = [r for r in bad_reviews if r["review_id"] not in seen]
        if not new_bad:
            continue

        for review in new_bad:
            stars = "⭐️" * review["rating"]
            text = review["text"][:200] + "..." if len(review["text"]) > 200 else review["text"]
            msg = (
                f"{'⭐️' * review['rating']} *New {review['rating']}-star review — {client.shop_name}*\n"
                f"📦 Item: {review['sku_name']}\n\n"
                f"_{text}_"
            )
            await bot.send_message(chat_id=chat_id, text=msg, parse_mode="Markdown")

        # Mark all as seen
        with get_conn() as conn:
            for review in new_bad:
                conn.execute("""
                    INSERT OR IGNORE INTO seen_reviews (shop_id, review_id)
                    VALUES (?, ?)
                """, (shop_id, review["review_id"]))

        logger.info(f"[{shop_id}] Bad review alert sent for {len(new_bad)} reviews")
