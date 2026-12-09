from typing import Annotated

from fastapi import APIRouter, Depends

from app.database import DbSession
from app.models import Loan, Member
from app.schemas.loan import LoanCreate, LoanOut, OverdueLoanOut
from app.services import loans as loan_service
from app.services.auth import get_current_member

CurrentMember = Annotated[Member, Depends(get_current_member)]
router = APIRouter()


@router.post("/borrow", status_code=201, response_model=LoanOut)
def borrow_book(data: LoanCreate, db: DbSession, current_member: CurrentMember) -> Loan:
    return loan_service.borrow_book(db, data.book_id, current_member.id)


@router.post("/return/{loan_id}", status_code=200, response_model=LoanOut)
def return_book(loan_id: int, db: DbSession, current_member: CurrentMember) -> Loan:
    return loan_service.return_book(db, loan_id, current_member)


@router.get("", response_model=list[LoanOut])
def list_loans(db: DbSession, current_member: CurrentMember):
    return loan_service.list_loans(db, current_member)


@router.get("/overdue", response_model=list[OverdueLoanOut])
def get_overdue_loans(db: DbSession, current_member: CurrentMember):
    return loan_service.get_overdue_loans(db, current_member)
