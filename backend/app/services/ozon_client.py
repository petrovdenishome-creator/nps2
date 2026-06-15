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
        """Fetch all seller products."""
        products = []
        last_id = ""
        while True:
            data = await self._post(
                "/v2/product/list",
                {"filter": {"visibility": "ALL"}, "last_id": last_id, "limit": 1000},
            )
            items = data.get("result", {}).get("items", [])
            if not items:
                break
            products.extend(items)
            last_id = data.get("result", {}).get("last_id", "")
            if not last_id:
                break
            await asyncio.sleep(0.5)

        # Fetch product details for names and images
        if not products:
            return []

        product_ids = [str(p["product_id"]) for p in products]
        details_data = await self._post(
            "/v2/product/info/list",
            {"product_id": product_ids},
        )
        details = {
            str(d["id"]): d
            for d in details_data.get("result", {}).get("items", [])
        }

        result = []
        for p in products:
            pid = str(p["product_id"])
            detail = details.get(pid, {})
            result.append(
                {
                    "ozon_product_id": pid,
                    "name": detail.get("name", f"Product {pid}"),
                    "image_url": (detail.get("images", [None]) or [None])[0],
                }
            )
        return result

    async def fetch_reviews(
        self,
        product_id: str | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> list[dict]:
        """Fetch all reviews with optional filters."""
        reviews = []
        page = 1
        while True:
            body: dict = {"page": page, "page_size": 100, "sort_dir": "DESC", "sort_field": "CREATED_AT", "limit": 100}
            if product_id:
                body["product_id"] = int(product_id)
            if from_date:
                body["date_from"] = from_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            if to_date:
                body["date_to"] = to_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")

            try:
                data = await self._post("/v1/review/list", body)
            except httpx.HTTPError as e:
                logger.error(f"Ozon API error fetching reviews: {e}")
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
