from __future__ import annotations
import aiohttp
import logging
from datetime import date

logger = logging.getLogger(__name__)

WB_BASE = "https://statistics-api.wildberries.ru"


class WBClient:
    """
    Async client for the Wildberries Seller API.
    Currently stubbed — fill in endpoints when you have WB API keys.
    """

    def __init__(self, shop_id: str, api_key: str, shop_name: str):
        self.shop_id = shop_id
        self.shop_name = shop_name
        self._headers = {
            "Authorization": api_key,
            "Content-Type": "application/json",
        }

    async def _get(self, endpoint: str, params: dict = None) -> dict | None:
        url = f"{WB_BASE}{endpoint}"
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params, headers=self._headers) as resp:
                    if resp.status != 200:
                        logger.error(f"[{self.shop_id}] {endpoint} returned {resp.status}")
                        return None
                    return await resp.json()
            except Exception as e:
                logger.error(f"[{self.shop_id}] Request failed: {e}")
                return None

    async def get_sales(self, date_from: date, date_to: date) -> list[dict]:
        """
        TODO: implement when WB keys are ready.
        WB endpoint: GET /api/v1/supplier/sales?dateFrom=...
        """
        # data = await self._get("/api/v1/supplier/sales", {
        #     "dateFrom": date_from.isoformat(),
        # })
        # Parse and return list of {sku_id, sku_name, units_sold, revenue, returns}
        logger.warning(f"[{self.shop_id}] WB get_sales not implemented yet")
        return []

    async def get_stock_levels(self) -> list[dict]:
        """
        TODO: implement when WB keys are ready.
        WB endpoint: GET /api/v1/supplier/stocks?dateFrom=...
        """
        logger.warning(f"[{self.shop_id}] WB get_stock_levels not implemented yet")
        return []

    async def get_reviews(self, limit: int = 50) -> list[dict]:
        """
        TODO: implement when WB keys are ready.
        WB endpoint: GET /api/v1/feedbacks
        """
        logger.warning(f"[{self.shop_id}] WB get_reviews not implemented yet")
        return []


def build_wb_clients(wb_shops: dict) -> dict[str, WBClient]:
    """Build a dict of WBClient instances from config."""
    return {
        shop_id: WBClient(
            shop_id=shop_id,
            api_key=cfg["api_key"],
            shop_name=cfg["name"],
        )
        for shop_id, cfg in wb_shops.items()
        if cfg.get("api_key")
    }
