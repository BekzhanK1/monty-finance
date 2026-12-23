from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_db, settings
from app.finance.models import User
from app.finance.schemas import PendingStatementResponse, StatementBank, StatementImportRequest, StatementImportResponse, StatementParseResponse
from app.finance.services import bank_statement, statement_import, telegram_statements
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/statements", tags=["Statements"])

MAX_PDF_BYTES = telegram_statements.MAX_PDF_BYTES


@router.post("/parse", response_model=StatementParseResponse)
def parse_statement(
    file: Optional[UploadFile] = File(None),
    bank: Optional[StatementBank] = Form(None),
    telegram_file_id: Optional[str] = Form(None, max_length=255),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """PDF (uploaded, or shared to the bot) → operations to review, confirmed via /statements/import.

    Neither the file nor the operations are saved.
    """
    if file is not None:
        content = file.file.read(MAX_PDF_BYTES + 1)
        if len(content) > MAX_PDF_BYTES:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Файл слишком большой. Выберите период короче.")
    elif telegram_file_id:
        content = telegram_statements.download(telegram_file_id)
    else:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Нужен файл выписки.")
    statement = bank_statement.parse_pdf(bank, content)
    items, already_imported = statement_import.review(db, current_user, statement)
    return StatementParseResponse(
        bank=statement.bank,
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


@router.get("/pending", response_model=list[PendingStatementResponse])
def pending_statements(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Files this person shared to the bot and has not recorded yet; the app opens them by itself."""
    return statement_import.pending(db, current_user)


@router.delete("/pending", status_code=status.HTTP_204_NO_CONTENT)
def forget_pending_statement(
    telegram_file_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """The way out for a file that can no longer be read."""
    statement_import.forget_pending(db, current_user, telegram_file_id)
