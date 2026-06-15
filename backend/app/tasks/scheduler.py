import logging
from datetime import datetime, timedelta

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.database import async_session_maker
from app.models import Product, Review
from app.services.daily_analyzer import run_daily_analysis
from app.services.ozon_client import OzonClient

logger = logging.getLogger(__name__)
MSK = pytz.timezone("Europe/Moscow")


async def sync_ozon_data():
    """Sync products and reviews from Ozon API."""
    from sqlalchemy import select

    client = OzonClient()
    logger.info("Starting Ozon sync...")

    async with async_session_maker() as session:
        # Sync products
        try:
            ozon_products = await client.fetch_products()
        except Exception as e:
            logger.error(f"Failed to fetch products from Ozon: {e}")
            return

        products_synced = 0
        for p_data in ozon_products:
            existing = await session.execute(
                select(Product).where(Product.ozon_product_id == p_data["ozon_product_id"])
            )
            product = existing.scalar_one_or_none()
            if product is None:
                product = Product(**p_data)
                session.add(product)
                products_synced += 1
            else:
                product.name = p_data["name"]
                product.image_url = p_data.get("image_url")
        await session.commit()

        # Sync reviews for each product (last 400 days)
        products = (await session.execute(select(Product))).scalars().all()
        reviews_synced = 0
        from_date = datetime.utcnow() - timedelta(days=400)

        for product in products:
            try:
                ozon_reviews = await client.fetch_reviews(
                    product_id=product.ozon_product_id, from_date=from_date
                )
                for r_data in ozon_reviews:
                    ozon_id = str(r_data.get("uuid") or r_data.get("id", ""))
                    if not ozon_id:
                        continue
                    existing_r = await session.execute(
                        select(Review).where(Review.ozon_review_id == ozon_id)
                    )
                    if existing_r.scalar_one_or_none() is not None:
                        continue

                    created_raw = r_data.get("created_at") or r_data.get("publish_timestamp", "")
                    try:
                        created_at = datetime.fromisoformat(created_raw.replace("Z", "+00:00")).replace(tzinfo=None)
                    except Exception:
                        created_at = datetime.utcnow()

                    review = Review(
                        ozon_review_id=ozon_id,
                        product_id=product.id,
                        rating=int(r_data.get("rating", 5)),
                        text=r_data.get("text") or r_data.get("comment", {}).get("positive"),
                        author=r_data.get("author_name") or r_data.get("author", {}).get("first_name"),
                        created_at=created_at,
                    )
                    session.add(review)
                    reviews_synced += 1

                await session.commit()
            except Exception as e:
                logger.error(f"Error syncing reviews for {product.name}: {e}")
                await session.rollback()

    logger.info(f"Ozon sync complete: {products_synced} products, {reviews_synced} new reviews")


def create_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=MSK)

    # Sync every 6 hours
    scheduler.add_job(sync_ozon_data, "interval", hours=6, id="ozon_sync")

    # Daily analysis at 9:00 MSK
    scheduler.add_job(
        run_daily_analysis,
        CronTrigger(hour=9, minute=0, timezone=MSK),
        id="daily_analysis",
    )

    return scheduler
