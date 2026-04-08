from datetime import date, timedelta
from db.database import get_conn


def format_money(amount: float) -> str:
    """Format as ₽1,234,567"""
    return f"₽{amount:,.0f}"


def get_30day_avgs(shop_id: str, sku_ids: list[str]) -> dict[str, float]:
    """Calculate average daily units sold over the last 30 days for listed SKUs."""
    if not sku_ids:
        return {}

    date_from = (date.today() - timedelta(days=31)).isoformat()
    date_to = (date.today() - timedelta(days=1)).isoformat()
    placeholders = ",".join("?" for _ in sku_ids)
    query = f"""
        SELECT sku_id, AVG(units_sold) as avg_units
        FROM sales_history
        WHERE shop_id = ?
          AND date BETWEEN ? AND ?
          AND sku_id IN ({placeholders})
        GROUP BY sku_id
    """
    params = [shop_id, date_from, date_to] + sku_ids
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return {row["sku_id"]: row["avg_units"] or 0.0 for row in rows}


def build_shop_report(shop_id: str, shop_name: str, report_date: date) -> str:
    """Build a single-shop daily report message."""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT sku_id, sku_name, units_sold, revenue, returns
            FROM sales_history
            WHERE shop_id = ? AND date = ?
            ORDER BY units_sold DESC
        """, (shop_id, report_date.isoformat())).fetchall()

    if not rows:
        return f"🏪 *{shop_name}*\n_No sales data for {report_date}_"

    total_units = sum(r["units_sold"] for r in rows)
    total_revenue = sum(r["revenue"] for r in rows)
    total_returns = sum(r["returns"] for r in rows)

    lines = [
        f"🏪 *{shop_name}*",
        f"📅 {report_date.strftime('%d %b %Y')}",
        "",
        f"💰 Revenue: *{format_money(total_revenue)}*",
        f"📦 Orders: *{total_units}* units",
        f"↩️ Returns: *{total_returns}*",
        "",
        "🏆 *Top items:*",
    ]

    for r in rows[:5]:
        lines.append(f"  • {r['sku_name']} — {r['units_sold']} pcs, {format_money(r['revenue'])}")

    # Spike / drop detection
    sku_ids = [r["sku_id"] for r in rows]
    averages = get_30day_avgs(shop_id, sku_ids)
    alerts = []
    for r in rows:
        avg = averages.get(r["sku_id"], 0.0)
        if avg > 0:
            change = (r["units_sold"] - avg) / avg
            if change >= 0.5:
                alerts.append(f"  📈 {r['sku_name']} +{change:.0%} vs 30d avg")
            elif change <= -0.5:
                alerts.append(f"  📉 {r['sku_name']} {change:.0%} vs 30d avg")

    if alerts:
        lines += ["", "⚡️ *Unusual activity:*"] + alerts

    return "\n".join(lines)


def build_united_report(shop_names: dict, report_date: date) -> str:
    """Build the combined report across all shops."""
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT shop_id, SUM(units_sold) as units, SUM(revenue) as revenue,
                   SUM(returns) as returns
            FROM sales_history
            WHERE date = ?
            GROUP BY shop_id
        """, (report_date.isoformat(),)).fetchall()

    if not rows:
        return f"📊 *United Report*\n_No data for {report_date}_"

    grand_units = sum(r["units"] for r in rows)
    grand_revenue = sum(r["revenue"] for r in rows)
    grand_returns = sum(r["returns"] for r in rows)

    lines = [
        "📊 *United Report — All Shops*",
        f"📅 {report_date.strftime('%d %b %Y')}",
        "",
        f"💰 Total revenue: *{format_money(grand_revenue)}*",
        f"📦 Total orders: *{grand_units}* units",
        f"↩️ Total returns: *{grand_returns}*",
        "",
        "─────────────────",
    ]

    for r in rows:
        name = shop_names.get(r["shop_id"], r["shop_id"])
        lines.append(f"🏪 *{name}*: {format_money(r['revenue'])} | {r['units']} orders")

    # Best seller across all shops
    with get_conn() as conn:
        best = conn.execute("""
            SELECT sku_name, SUM(units_sold) as total
            FROM sales_history
            WHERE date = ?
            GROUP BY sku_name
            ORDER BY total DESC
            LIMIT 1
        """, (report_date.isoformat(),)).fetchone()

    if best:
        lines += ["", f"🏆 Best seller: *{best['sku_name']}* ({best['total']} units)"]

    return "\n".join(lines)
