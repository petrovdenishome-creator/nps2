from datetime import datetime

from pydantic import BaseModel


class ProductOut(BaseModel):
    id: int
    ozon_product_id: str
    name: str
    image_url: str | None
    current_nps: float | None
    total_reviews: int

    class Config:
        from_attributes = True


class NPSPoint(BaseModel):
    date: str
    nps: float | None
    total: int


class NPSHistoryOut(BaseModel):
    product_id: int
    period: str
    nps_history: list[NPSPoint]
    current_nps: float | None
    promoters_pct: float | None
    passives_pct: float | None
    detractors_pct: float | None


class DailySummaryOut(BaseModel):
    id: int
    product_id: int
    product_name: str
    date: datetime
    total_reviews: int
    avg_rating: float | None
    nps_score: float | None
    promoters_count: int
    passives_count: int
    detractors_count: int
    is_anomaly: bool
    anomaly_reason: str | None
    summary_text: str | None

    class Config:
        from_attributes = True


class ReviewOut(BaseModel):
    id: int
    ozon_review_id: str
    rating: int
    text: str | None
    author: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class SyncResult(BaseModel):
    products_synced: int
    reviews_synced: int
    message: str
