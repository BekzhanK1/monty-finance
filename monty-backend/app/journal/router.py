from fastapi import APIRouter, Depends

from app.journal.deps import require_journal_enabled, require_journal_key
from app.middleware.auth import get_current_user
from app.journal.routers import entries as entries_routes
from app.journal.routers import overview as overview_routes
from app.journal.routers import settings as settings_routes

# Auth first, so an anonymous call is 401 whether or not the journal is on.
router = APIRouter(
    prefix="/journal",
    tags=["Journal"],
    dependencies=[Depends(get_current_user), Depends(require_journal_enabled), Depends(require_journal_key)],
)
router.include_router(overview_routes.router)
router.include_router(entries_routes.router)
router.include_router(settings_routes.router)
