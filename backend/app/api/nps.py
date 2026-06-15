from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Product
from app.schemas import NPSHistoryOut, NPSPoint, ReviewOut
from app.services.nps_calculator import PERIOD_DAYS, calculate_nps, get_current_nps, get_nps_history
from sqlalchemy import select
from app.models import Review

router = APIRouter(prefix="/api/nps", tags=["nps"])


@router.get("/{product_id}", response_model=NPSHistoryOut)
async def get_nps(
    product_id: int,
    period: str = "1m",
    session: AsyncSession = Depends(get_session),
):
    if period not in PERIOD_DAYS:
        raise HTTPException(status_code=400, detail=f"Invalid period. Use: {list(PERIOD_DAYS.keys())}")

    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    history = await get_nps_history(session, product_id, period)
    current = await get_current_nps(session, product_id)

    return NPSHistoryOut(
        product_id=product_id,
        period=period,
        nps_history=[NPSPoint(**h) for h in history],
        current_nps=current["score"],
        promoters_pct=current.get("promoters_pct"),
        passives_pct=current.get("passives_pct"),
        detractors_pct=current.get("detractors_pct"),
    )


@router.get("/{product_id}/reviews", response_model=list[ReviewOut])
async def get_reviews(
    product_id: int,
    limit: int = 20,
    session: AsyncSession = Depends(get_session),
):
    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    result = await session.execute(
        select(Review)
        .where(Review.product_id == product_id)
        .order_by(Review.created_at.desc())
        .limit(limit)
    )
    return result.scalars().all()
