from app.core.config import get_db
from app.middleware.auth import get_current_user
from app.finance.models import Category, User
from app.finance.services.budget_limits import current_budgets, set_category_limit
from app.finance.services.expense_parser import local_today
from app.finance.services.salary_schedule import change_salary_day, current_salary_day
from app.finance.services.settings_service import SettingsService
from app.finance.services import notification_settings
from app.finance.services.notification_settings import NOTIFICATIONS, is_valid_time
from app.finance.services.scheduler import SENDERS, apply_notification_schedule, send_food_tomorrow_reminder
from app.core.config import settings as app_settings
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

router = APIRouter(prefix="/settings", tags=["Settings"], dependencies=[Depends(get_current_user)])


class SettingUpdate(BaseModel):
    key: str
    value: str


class SettingsResponse(BaseModel):
    target_amount: str
    target_date: str
    salary_day: str
    total_budget: str


class BudgetConfig(BaseModel):
    category_id: int
    limit_amount: int


class BudgetConfigResponse(BaseModel):
    category_id: int
    category_name: str
    category_icon: str
    group: str
    type: str
    limit_amount: int


@router.get("", response_model=SettingsResponse)
def get_settings(db: Session = Depends(get_db)):
    return {**SettingsService.get_all_settings(db), "salary_day": str(current_salary_day(db))}


def _parse_salary_day(value: str) -> int:
    day = int(value) if value.isdigit() else 0
    if not 1 <= day <= 31:
        raise HTTPException(status_code=422, detail="salary_day must be a day of month, 1-31")
    return day


@router.post("")
def update_setting(setting: SettingUpdate, db: Session = Depends(get_db)):
    if setting.key == "salary_day":
        # Kept as history: the new day starts at the next payday, past periods stay as they were.
        change_salary_day(db, salary_day=_parse_salary_day(setting.value), today=local_today())
        db.commit()
        return {"success": True, "key": setting.key, "value": setting.value}

    if setting.key not in SettingsService.SETTINGS_KEYS:
        return {"error": f"Key must be one of: {[*SettingsService.SETTINGS_KEYS, 'salary_day']}"}

    SettingsService.set_setting(db, setting.key, setting.value)

    return {"success": True, "key": setting.key, "value": setting.value}


def require_notifications_enabled() -> None:
    if not app_settings.NOTIFICATIONS_ENABLED:
        raise HTTPException(status_code=404, detail="Уведомления выключены")


class NotificationItem(BaseModel):
    id: str
    enabled: bool
    time: str


class NotificationSettings(BaseModel):
    items: list[NotificationItem]
    evening_ai: bool


@router.get("/notifications", response_model=NotificationSettings, dependencies=[Depends(require_notifications_enabled)])
def get_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return notification_settings.get_notification_settings(db)


@router.put("/notifications", response_model=NotificationSettings, dependencies=[Depends(require_notifications_enabled)])
def update_notifications(
    body: NotificationSettings,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for item in body.items:
        if item.id not in NOTIFICATIONS:
            raise HTTPException(status_code=422, detail=f"Unknown notification: {item.id}")
        if not is_valid_time(item.time):
            raise HTTPException(status_code=422, detail=f"Time must be HH:MM, got {item.time!r}")
    for item in body.items:
        notification_settings.set_notification(db, item.id, enabled=item.enabled, time=item.time)
    notification_settings.set_evening_ai(db, body.evening_ai)
    apply_notification_schedule(db)
    return notification_settings.get_notification_settings(db)


@router.post("/notifications/{notification_id}/test", dependencies=[Depends(require_notifications_enabled)])
def send_test_notification(
    notification_id: str,
    current_user: User = Depends(get_current_user),
):
    if notification_id not in NOTIFICATIONS:
        raise HTTPException(status_code=404, detail="Unknown notification")
    if notification_id == "food":
        sent = send_food_tomorrow_reminder(force=True)
    else:
        sent = SENDERS[notification_id][0]()
    if not sent:
        raise HTTPException(status_code=502, detail="Не удалось отправить сообщение в Telegram")
    return {"success": True}


@router.get("/budgets", response_model=list[BudgetConfigResponse])
def get_budget_config(db: Session = Depends(get_db)):
    return [
        BudgetConfigResponse(
            category_id=budget.category_id,
            category_name=budget.category.name,
            category_icon=budget.category.icon,
            group=budget.category.group.value,
            type=budget.category.type.value,
            limit_amount=budget.limit_amount,
        )
        for budget in current_budgets(db)
    ]


@router.post("/budgets")
def update_budget_config(config: BudgetConfig, db: Session = Depends(get_db)):
    # Applies from the current period on; earlier periods keep their limits.
    set_category_limit(db, category_id=config.category_id, limit_amount=config.limit_amount)
    db.commit()
    return {"success": True}


@router.get("/categories", response_model=list)
def get_all_categories(db: Session = Depends(get_db)):
    categories = db.query(Category).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "icon": c.icon,
            "group": c.group.value,
            "type": c.type.value,
        }
        for c in categories
    ]
