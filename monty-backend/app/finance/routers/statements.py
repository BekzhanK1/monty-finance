from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_db, settings
from app.finance.models import User
from app.finance.schemas import StatementBank, StatementImportRequest, StatementImportResponse, StatementParseResponse
from app.finance.services import bank_statement, statement_import
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/statements", tags=["Statements"])

MAX_PDF_BYTES = 5 * 1024 * 1024


@router.post("/parse", response_model=StatementParseResponse)
def parse_statement(
    file: UploadFile = File(...),
    bank: StatementBank = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PDF → operations to review. Nothing is saved, the file included; the client confirms via /statements/import."""
    content = file.file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Файл слишком большой. Выберите период короче.")
    statement = bank_statement.parse_pdf(bank, content)
    items, already_imported = statement_import.review(db, bank, statement.account, statement.rows)
    return StatementParseResponse(
        bank=bank,
        account=statement.account,
        since=settings.STATEMENT_IMPORT_SINCE,
        covered_until=statement.covered_until,
        already_imported=already_imported,
        items=items,
    )


@router.post("/import", response_model=StatementImportResponse, status_code=status.HTTP_201_CREATED)
def import_statement(
    body: StatementImportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return statement_import.save(db, current_user, body)
