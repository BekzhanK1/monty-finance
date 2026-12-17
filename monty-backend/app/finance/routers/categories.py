from typing import List

from app.core.config import get_db
from app.finance.models import INCLUDE_HIDDEN, Category, MonthlyBudget, Transaction
from app.finance.schemas import CategoryCreate, CategoryResponse, CategoryUpdate
from app.finance.services.budget_limits import set_category_limit
from app.finance.services.database import get_financial_period
from app.finance.services.settings_service import SettingsService
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    categories = db.query(Category).all()
    return categories


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(category_data: CategoryCreate, db: Session = Depends(get_db)):
    category = Category(**category_data.model_dump())
    db.add(category)
    db.flush()
    # A zero limit lists the new category in the current period's budgets.
    set_category_limit(db, category_id=category.id, limit_amount=0)
    db.commit()
    db.refresh(category)
    return category


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int, category_data: CategoryUpdate, db: Session = Depends(get_db)
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )

    update_data = category_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )
    # Remove related records first (foreign key constraints)
    db.query(MonthlyBudget).filter(MonthlyBudget.category_id == category_id).delete()
    db.query(Transaction).execution_options(**{INCLUDE_HIDDEN: True}).filter(
        Transaction.category_id == category_id
    ).delete()
    db.delete(category)
    db.commit()
    return None
