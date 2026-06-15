import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker
from app.models import DailySummary, Product, Review
from app.services.nps_calculator import calculate_nps

logger = logging.getLogger(__name__)


async def analyze_product(session: AsyncSession, product: Product, analysis_date: datetime) -> DailySummary:
    day_start = analysis_date.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(days=1)

    # Yesterday's reviews
    stmt = select(Review).where(
        Review.product_id == product.id,
        Review.created_at >= day_start,
        Review.created_at < day_end,
    )
    result = await session.execute(stmt)
    day_reviews = result.scalars().all()

    ratings = [r.rating for r in day_reviews]
    nps_data = calculate_nps(ratings)

    avg_rating = sum(ratings) / len(ratings) if ratings else None

    # 7-day baseline NPS for anomaly comparison
    week_start = day_start - timedelta(days=7)
    stmt7 = select(Review).where(
        Review.product_id == product.id,
        Review.created_at >= week_start,
        Review.created_at < day_start,
    )
    result7 = await session.execute(stmt7)
    week_reviews = result7.scalars().all()
    week_nps = calculate_nps([r.rating for r in week_reviews])

    # Daily average over last 7 days (for volume spike detection)
    avg_daily_count = len(week_reviews) / 7 if week_reviews else 0

    # Anomaly detection
    anomalies = []
    if nps_data["total"] > 0:
        if week_nps["score"] is not None and nps_data["score"] is not None:
            nps_drop = week_nps["score"] - nps_data["score"]
            if nps_drop > 20:
                anomalies.append(f"NPS упал на {nps_drop:.0f} пунктов vs. 7-дневная средняя ({week_nps['score']:.0f})")

        one_star_count = sum(1 for r in ratings if r == 1)
        if one_star_count >= 3:
            anomalies.append(f"Получено {one_star_count} однозвёздочных отзывов за день")

        if avg_rating is not None and avg_rating < 3.0:
            anomalies.append(f"Средняя оценка за день: {avg_rating:.1f} (ниже 3.0)")

        if avg_daily_count > 0 and nps_data["total"] > avg_daily_count * 2:
            anomalies.append(
                f"Всплеск отзывов: {nps_data['total']} сегодня vs. {avg_daily_count:.1f} в среднем за 7 дней"
            )

    is_anomaly = len(anomalies) > 0
    anomaly_reason = "; ".join(anomalies) if anomalies else None

    # Build summary text
    if nps_data["total"] == 0:
        summary_text = f"За {analysis_date.strftime('%d.%m.%Y')} новых отзывов не поступало."
    else:
        summary_text = (
            f"За {analysis_date.strftime('%d.%m.%Y')} получено {nps_data['total']} отзывов. "
            f"NPS: {nps_data['score']:.0f}. "
            f"Средняя оценка: {avg_rating:.1f}. "
            f"Промоутеры: {nps_data['promoters']}, Пассивные: {nps_data['passives']}, Критики: {nps_data['detractors']}."
        )
        if is_anomaly:
            summary_text += f" ⚠️ Аномалии: {anomaly_reason}"

    # Upsert summary
    existing = await session.execute(
        select(DailySummary).where(
            DailySummary.product_id == product.id,
            DailySummary.date == day_start,
        )
    )
    summary = existing.scalar_one_or_none()

    if summary is None:
        summary = DailySummary(product_id=product.id, date=day_start)
        session.add(summary)

    summary.total_reviews = nps_data["total"]
    summary.avg_rating = avg_rating
    summary.nps_score = nps_data["score"]
    summary.promoters_count = nps_data["promoters"]
    summary.passives_count = nps_data["passives"]
    summary.detractors_count = nps_data["detractors"]
    summary.is_anomaly = is_anomaly
    summary.anomaly_reason = anomaly_reason
    summary.summary_text = summary_text

    return summary


async def run_daily_analysis(target_date: datetime | None = None):
    """Run analysis for all products. Called by scheduler."""
    if target_date is None:
        # Analyze yesterday
        target_date = (datetime.utcnow() - timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    logger.info(f"Running daily analysis for {target_date.date()}")
    async with async_session_maker() as session:
        products = (await session.execute(select(Product))).scalars().all()
        for product in products:
            try:
                summary = await analyze_product(session, product, target_date)
                await session.commit()
                logger.info(
                    f"Summary for {product.name}: NPS={summary.nps_score}, anomaly={summary.is_anomaly}"
                )
            except Exception as e:
                logger.error(f"Error analyzing product {product.name}: {e}")
                await session.rollback()
