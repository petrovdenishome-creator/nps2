from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Product
from app.schemas import ProductOut
from app.services.nps_calculator import get_current_nps, get_total_review_count

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("", response_model=list[ProductOut])
async def list_products(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Product).order_by(Product.name))
    products = result.scalars().all()

    out = []
    for product in products:
        nps_data = await get_current_nps(session, product.id)
        total = await get_total_review_count(session, product.id)
        out.append(
            ProductOut(
                id=product.id,
                ozon_product_id=product.ozon_product_id,
                name=product.name,
                image_url=product.image_url,
                current_nps=nps_data["score"],
                total_reviews=total,
            )
        )
    return out
