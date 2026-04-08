from __future__ import annotations
import aiohttp
import logging
from datetime import date, timedelta

logger = logging.getLogger(__name__)

OZON_BASE = "https://api-seller.ozon.ru"


class OzonClient:
    """Async client for the Ozon Seller API."""

    def __init__(self, shop_id: str, client_id: str, api_key: str, shop_name: str):
        self.shop_id = shop_id
        self.shop_name = shop_name
        self._headers = {
            "Client-Id": client_id,
            "Api-Key": api_key,
            "Content-Type": "application/json",
        }

    async def _post(self, endpoint: str, payload: dict) -> dict | None:
        url = f"{OZON_BASE}{endpoint}"
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, json=payload, headers=self._headers) as resp:
                    if resp.status != 200:
                        logger.error(f"[{self.shop_id}] {endpoint} returned {resp.status}")
                        return None
                    return await resp.json()
            except Exception as e:
                logger.error(f"[{self.shop_id}] Request failed: {e}")
                return None

    async def get_sales(self, date_from: date, date_to: date) -> list[dict]:
        """
        Fetch sales analytics for a date range.
        Returns list of dicts: {sku_id, sku_name, units_sold, revenue, returns}
        """
        data = await self._post("/v1/analytics/data", {
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "dimension": ["sku"],
            "metrics": ["ordered_units", "revenue", "returns"],
            "limit": 1000,
        })
        if not data:
            return []

        results = []
        for row in data.get("result", {}).get("data", []):
            sku_id = None
            sku_name = None
            for dim in row.get("dimensions", []):
                raw_id = dim.get("id")
                dim_id = str(raw_id).lower() if raw_id is not None else ""
                dim_name = dim.get("name", "Unknown item")

                if dim_id.isdigit():
                    sku_id = dim_id
                    sku_name = sku_name or dim_name
                elif dim_id in {"sku", "sku_id", "offer_id", "product_id"}:
                    sku_id = dim_name
                    sku_name = sku_name or dim_name
                elif dim_id in {"sku_name", "name", "product_name"}:
                    sku_name = dim_name
                elif sku_id is None and sku_name is None:
                    sku_name = dim_name

            sku_id = sku_id or sku_name or "unknown"
            sku_name = sku_name or sku_id or "Unknown item"
            metrics = row.get("metrics") or []
            results.append({
                "sku_id": str(sku_id),
                "sku_name": sku_name,
                "units_sold": int(metrics[0]) if len(metrics) > 0 else 0,
                "revenue": float(metrics[1]) if len(metrics) > 1 else 0.0,
                "returns": int(metrics[2]) if len(metrics) > 2 else 0,
            })
        return results

    async def get_stock_levels(self) -> list[dict]:
        """
        Fetch current warehouse stock for all SKUs.
        Returns list of dicts: {sku_id, sku_name, stock}
        """
        data = await self._post("/v3/product/info/stocks", {
            "filter": {"visibility": "ALL"},
            "limit": 1000,
        })
        if not data:
            return []

        results = []
        for item in data.get("result", {}).get("items", []):
            total_stock = sum(
                s.get("present", 0)
                for s in item.get("stocks", [])
            )
            results.append({
                "sku_id": str(item.get("product_id")),
                "sku_name": item.get("name", "Unknown"),
                "stock": total_stock,
            })
        return results

    async def get_reviews(self, limit: int = 50) -> list[dict]:
        """
        Fetch most recent reviews.
        Returns list of dicts: {review_id, rating, text, sku_name, created_at}
        """
        data = await self._post("/v1/review/list", {
            "sort_dir": "DESC",
            "limit": limit,
        })
        if not data:
            return []

        results = []
        for r in data.get("reviews", []):
            results.append({
                "review_id": str(r.get("id")),
                "rating": r.get("rating", 0),
                "text": r.get("text", ""),
                "sku_name": r.get("product_name", "Unknown item"),
                "created_at": r.get("created_at", ""),
            })
        return results


def build_ozon_clients(ozon_shops: dict) -> dict[str, OzonClient]:
    """Build a dict of OzonClient instances from config."""
    return {
        shop_id: OzonClient(
            shop_id=shop_id,
            client_id=cfg["client_id"],
            api_key=cfg["api_key"],
            shop_name=cfg["name"],
        )
        for shop_id, cfg in ozon_shops.items()
        if cfg.get("client_id") and cfg.get("api_key")
    }
