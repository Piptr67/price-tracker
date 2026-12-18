from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from price_tracker.api.router import api_router
from price_tracker.api.routes.health import router as health_router
from price_tracker.core.config import get_settings

settings = get_settings()

app = FastAPI(title="Price Tracker API", version="0.1.0")

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if settings.frontend_url:
    origins.append(settings.frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(health_router)
app.include_router(api_router)
