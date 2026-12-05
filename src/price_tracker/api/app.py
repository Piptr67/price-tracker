from fastapi import Depends, FastAPI

from price_tracker.api.auth import require_api_key
from price_tracker.api.router import api_router
from price_tracker.api.routes.health import router as health_router

app = FastAPI(title="Price Tracker API", version="0.1.0")

app.include_router(health_router)
app.include_router(api_router, dependencies=[Depends(require_api_key)])
