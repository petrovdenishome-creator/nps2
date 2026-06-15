from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.nps import router as nps_router
from app.api.products import router as products_router
from app.api.scraper import router as scraper_router
from app.api.summaries import router as summaries_router
from app.database import create_tables
from app.tasks.scheduler import create_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    scheduler = create_scheduler()
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="Drinksome NPS Analytics", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products_router)
app.include_router(nps_router)
app.include_router(summaries_router)
app.include_router(scraper_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
