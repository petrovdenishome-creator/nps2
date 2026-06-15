import asyncio
import logging
from datetime import datetime

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class OzonClient:
    def __init__(self):
        self.base_url = settings.ozon_api_base_url
        self.headers = {
            "Client-Id": settings.ozon_client_id,
            "Api-Key": settings.ozon_api_key,
            "Content-Type": "application/json",
        }

    async def _post(self, path: str, body: dict) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(f"{self.base_url}{path}", json=body, headers=self.headers)
            resp.raise_for_status()
            return resp.json()

    async def fetch_products(self) -> list[dict]:
        """Fetch all seller products via v3 API."""
        products = []
        last_id = ""
        while True:
            data = await self._post(
                "/v3/product/list",
                {"filter": {"visibility": "ALL"}, "last_id": last_id, "limit": 100},
            )
            items = data.get("result", {}).get("items", [])
            if not items:
                break
            products.extend(items)
            last_id = data.get("result", {}).get("last_id", "")
            if not last_id:
                break
            await asyncio.sleep(0.3)

        result = []
        for p in products:
            pid = str(p["product_id"])
            result.append({
                "ozon_product_id": pid,
                # Name will be updated by scraper; use offer_id as fallback
                "name": p.get("name") or p.get("offer_id") or f"Продукт {pid}",
                "image_url": None,
            })
        return result

    async def fetch_reviews(
        self,
        product_id: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> list[dict]:
        """
        Fetch reviews from Ozon Seller API.
        Requires 'Premium' subscription on Ozon.
        Returns empty list if not available — use scraper instead.
        """
        reviews = []
        page = 1
        while True:
            body: dict = {
                "page": page,
                "page_size": 100,
                "limit": 100,
                "sort_dir": "DESC",
                "sort_field": "CREATED_AT",
            }
            if product_id:
                body["product_id"] = int(product_id)
            if from_date:
                body["date_from"] = from_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            if to_date:
                body["date_to"] = to_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")

            try:
                data = await self._post("/v1/review/list", body)
            except httpx.HTTPStatusError as e:
                if e.response.status_code in (403, 402):
                    logger.warning("Review API not available (subscription required). Use scraper.")
                else:
                    logger.error(f"Ozon API error: {e}")
                break
            except httpx.HTTPError as e:
                logger.error(f"HTTP error: {e}")
                break

            items = data.get("reviews", [])
            if not items:
                break
            reviews.extend(items)

            if len(items) < 100:
                break
            page += 1
            await asyncio.sleep(0.5)

        return reviews
