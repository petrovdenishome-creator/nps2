from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import DailySummary, Product
from app.schemas import DailySummaryOut
from app.services.daily_analyzer import run_daily_analysis
from app.tasks.scheduler import sync_ozon_data
from app.schemas import SyncResult

router = APIRouter(prefix="/api", tags=["summaries"])


@router.get("/summaries", response_model=list[DailySummaryOut])
async def get_summaries(
    date: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    if date:
        target_date = datetime.strptime(date, "%Y-%m-%d")
    else:
        # Latest available date
        latest = await session.execute(
            select(DailySummary.date).order_by(DailySummary.date.desc()).limit(1)
        )
        row = latest.scalar_one_or_none()
        target_date = row if row else datetime.utcnow() - timedelta(days=1)

    day_start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(days=1)

    result = await session.execute(
        select(DailySummary, Product.name)
        .join(Product, DailySummary.product_id == Product.id)
        .where(DailySummary.date >= day_start, DailySummary.date < day_end)
        .order_by(DailySummary.is_anomaly.desc(), DailySummary.nps_score.asc())
    )
    rows = result.all()

    out = []
    for summary, product_name in rows:
        out.append(
            DailySummaryOut(
                id=summary.id,
                product_id=summary.product_id,
                product_name=product_name,
                date=summary.date,
                total_reviews=summary.total_reviews,
                avg_rating=summary.avg_rating,
                nps_score=summary.nps_score,
                promoters_count=summary.promoters_count,
                passives_count=summary.passives_count,
                detractors_count=summary.detractors_count,
                is_anomaly=summary.is_anomaly,
                anomaly_reason=summary.anomaly_reason,
                summary_text=summary.summary_text,
            )
        )
    return out


@router.post("/sync", response_model=SyncResult)
async def trigger_sync():
    """Manually trigger Ozon data sync."""
    await sync_ozon_data()
    return SyncResult(products_synced=0, reviews_synced=0, message="Sync completed")


@router.post("/analyze", response_model=dict)
async def trigger_analysis(date: str | None = None):
    """Manually trigger daily analysis."""
    target = datetime.strptime(date, "%Y-%m-%d") if date else None
    await run_daily_analysis(target)
    return {"message": "Analysis completed"}


@router.post("/mock-data", response_model=dict)
async def create_mock_data(session: AsyncSession = Depends(get_session)):
    """Create sample data for testing without real Ozon API keys."""
    import random
    from app.models import Product, Review

    products_data = [
        {"ozon_product_id": "mock-001", "name": "Drinksome Яблочный сок 1л", "image_url": None},
        {"ozon_product_id": "mock-002", "name": "Drinksome Апельсиновый сок 1л", "image_url": None},
        {"ozon_product_id": "mock-003", "name": "Drinksome Смузи Тропик 0.5л", "image_url": None},
        {"ozon_product_id": "mock-004", "name": "Drinksome Детокс-коктейль 0.33л", "image_url": None},
    ]

    created_products = []
    for p_data in products_data:
        existing = await session.execute(
            select(Product).where(Product.ozon_product_id == p_data["ozon_product_id"])
        )
        product = existing.scalar_one_or_none()
        if product is None:
            product = Product(**p_data)
            session.add(product)
            await session.flush()
        created_products.append(product)

    reviews_count = 0
    for product in created_products:
        for days_ago in range(365):
            day = datetime.utcnow() - timedelta(days=days_ago)
            # Random number of reviews per day (0-5)
            n = random.choices([0, 1, 2, 3, 4, 5], weights=[30, 25, 20, 15, 7, 3])[0]
            for i in range(n):
                # Weighted ratings: mostly positive
                rating = random.choices([1, 2, 3, 4, 5], weights=[5, 5, 10, 25, 55])[0]
                ozon_id = f"mock-{product.ozon_product_id}-{days_ago}-{i}"
                existing_r = await session.execute(
                    select(Review).where(Review.ozon_review_id == ozon_id)
                )
                if existing_r.scalar_one_or_none() is None:
                    session.add(Review(
                        ozon_review_id=ozon_id,
                        product_id=product.id,
                        rating=rating,
                        text=f"Отзыв с оценкой {rating} звезды",
                        author="Тестовый покупатель",
                        created_at=day.replace(
                            hour=random.randint(8, 22),
                            minute=random.randint(0, 59),
                            second=0,
                        ),
                    ))
                    reviews_count += 1

    await session.commit()
    return {"message": f"Created {len(created_products)} products and {reviews_count} reviews"}
