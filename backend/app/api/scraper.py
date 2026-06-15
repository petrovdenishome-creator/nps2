"""Endpoint for receiving scraped reviews from the local Playwright scraper."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Product, Review

router = APIRouter(prefix="/api/scraper", tags=["scraper"])


class ScrapedReview(BaseModel):
    rating: int
    text: str | None = None
    author: str | None = None
    date: str | None = None  # ISO date string or human-readable


class IngestRequest(BaseModel):
    ozon_product_id: str
    product_name: str
    reviews: list[ScrapedReview]


def parse_date(date_str: str | None) -> datetime:
    if not date_str:
        return datetime.utcnow()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d.%m.%Y", "%d %B %Y"):
        try:
            return datetime.strptime(date_str[:19], fmt)
        except ValueError:
            continue
    return datetime.utcnow()


@router.post("/ingest")
async def ingest_scraped_reviews(
    payload: IngestRequest,
    session: AsyncSession = Depends(get_session),
):
    # Upsert product
    result = await session.execute(
        select(Product).where(Product.ozon_product_id == payload.ozon_product_id)
    )
    product = result.scalar_one_or_none()
    if product is None:
        product = Product(
            ozon_product_id=payload.ozon_product_id,
            name=payload.product_name,
        )
        session.add(product)
        await session.flush()
    elif product.name != payload.product_name and payload.product_name:
        product.name = payload.product_name

    # Ingest reviews
    new_count = 0
    for i, rev in enumerate(payload.reviews):
        if not (1 <= rev.rating <= 5):
            continue

        # Generate stable ID from product + index + date
        ozon_id = f"scraped-{payload.ozon_product_id}-{rev.date or 'nodate'}-{i}"

        existing = await session.execute(
            select(Review).where(Review.ozon_review_id == ozon_id)
        )
        if existing.scalar_one_or_none() is not None:
            continue

        session.add(Review(
            ozon_review_id=ozon_id,
            product_id=product.id,
            rating=rev.rating,
            text=rev.text,
            author=rev.author,
            created_at=parse_date(rev.date),
        ))
        new_count += 1

    await session.commit()
    return {
        "product_id": product.id,
        "product_name": product.name,
        "reviews_added": new_count,
        "reviews_total": len(payload.reviews),
    }
