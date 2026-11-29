from fastapi import APIRouter, Depends

from app.middleware.auth import get_current_user
from app.wardrobe.routers import items as item_routes
from app.wardrobe.routers import outfits as outfit_routes

router = APIRouter(prefix="/wardrobe", tags=["Wardrobe"], dependencies=[Depends(get_current_user)])
router.include_router(item_routes.router)
router.include_router(outfit_routes.router)
