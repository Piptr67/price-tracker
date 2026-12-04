from fastapi import APIRouter

from price_tracker.api.routes.products import router as products_router

api_router = APIRouter()
api_router.include_router(products_router)
