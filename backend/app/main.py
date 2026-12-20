import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routes import analytics, candidates, jobs, scoring, upload
from app.services.ai_engine import get_backend

logging.basicConfig(level=logging.INFO)

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    yield


app = FastAPI(
    title="ScreenRight – AI Resume Screener",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(upload.router)
app.include_router(candidates.router)
app.include_router(analytics.router)
app.include_router(scoring.router)


@app.get("/", tags=["health"])
def home():
    return {"message": "AI Resume Screener Backend Running"}


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "similarity_backend": get_backend().name}
