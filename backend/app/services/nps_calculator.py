from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Review


def calculate_nps(ratings: list[int]) -> dict:
    """Calculate NPS from a list of 1-5 star ratings."""
    if not ratings:
        return {"score": None, "promoters": 0, "passives": 0, "detractors": 0, "total": 0}

    promoters = sum(1 for r in ratings if r == 5)
    passives = sum(1 for r in ratings if r == 4)
    detractors = sum(1 for r in ratings if r <= 3)
    total = len(ratings)

    score = round(((promoters - detractors) / total) * 100, 1)
    return {
        "score": score,
        "promoters": promoters,
        "passives": passives,
        "detractors": detractors,
        "total": total,
        "promoters_pct": round(promoters / total * 100, 1),
        "passives_pct": round(passives / total * 100, 1),
        "detractors_pct": round(detractors / total * 100, 1),
    }


PERIOD_DAYS = {"1w": 7, "1m": 30, "6m": 180, "1y": 365}


async def get_nps_history(
    session: AsyncSession,
    product_id: int,
    period: str = "1m",
) -> list[dict]:
    """Return daily NPS scores for the given period."""
    days = PERIOD_DAYS.get(period, 30)
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)

    stmt = select(Review).where(
        Review.product_id == product_id,
        Review.created_at >= datetime.combine(start_date, datetime.min.time()),
        Review.created_at <= datetime.combine(end_date, datetime.max.time()),
    )
    result = await session.execute(stmt)
    reviews = result.scalars().all()

    # Group by day
    by_day: dict[date, list[int]] = {}
    for review in reviews:
        day = review.created_at.date()
        by_day.setdefault(day, []).append(review.rating)

    # Build continuous date range
    history = []
    current = start_date
    while current <= end_date:
        ratings = by_day.get(current, [])
        nps_data = calculate_nps(ratings)
        history.append(
            {
                "date": current.isoformat(),
                "nps": nps_data["score"],
                "total": nps_data["total"],
            }
        )
        current += timedelta(days=1)

    return history


async def get_current_nps(session: AsyncSession, product_id: int) -> dict:
    """Get overall NPS for a product (last 30 days)."""
    stmt = select(Review).where(
        Review.product_id == product_id,
        Review.created_at >= datetime.utcnow() - timedelta(days=30),
    )
    result = await session.execute(stmt)
    reviews = result.scalars().all()
    ratings = [r.rating for r in reviews]
    return calculate_nps(ratings)


async def get_total_review_count(session: AsyncSession, product_id: int) -> int:
    stmt = select(func.count()).select_from(Review).where(Review.product_id == product_id)
    result = await session.execute(stmt)
    return result.scalar_one()
