from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Book, Loan, Member


def borrow_book(db: Session, book_id: int, member_id: int) -> Loan:
    existing_book = db.get(Book, book_id)
    if existing_book is None:
        raise HTTPException(status_code=404, detail="Book not found.")
    if existing_book.available_count <= 0:
        raise HTTPException(status_code=409, detail="No copies available.")
    stmt = (
        select(func.count())
        .select_from(Loan)
        .where(Loan.member_id == member_id, Loan.return_date.is_(None))
    )
    count = db.scalar(stmt)
    if count >= 3:
        raise HTTPException(status_code=409, detail="Borrow limit reached.")
    now = datetime.now(UTC)
    due = now + timedelta(days=14)
    loan = Loan(
        book_id=existing_book.id, member_id=member_id, borrow_date=now, due_date=due
    )
    existing_book.available_count = existing_book.available_count - 1
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan


def return_book(db: Session, loan_id: int, caller: Member) -> Loan:
    loan = db.get(Loan, loan_id)
    if loan is None or (caller.role != "librarian" and loan.member_id != caller.id):
        raise HTTPException(status_code=404, detail="Loan not found.")
    if loan.return_date is not None:
        raise HTTPException(status_code=409, detail="Loan already returned.")
    loan.return_date = datetime.now(UTC)
    book = db.get(Book, loan.book_id)
    book.available_count = book.available_count + 1
    db.commit()
    db.refresh(loan)
    return loan


def list_loans(db: Session, caller: Member) -> list[Loan]:
    statement = select(Loan)
    if caller.role != "librarian":
        statement = statement.where(Loan.member_id == caller.id)
    statement = statement.order_by(Loan.id)
    loans = db.scalars(statement).all()
    return list(loans)


def get_overdue_loans(db: Session, caller: Member) -> list[dict]:
    today = datetime.now(UTC).date()
    statement = select(Loan).where(Loan.return_date.is_(None))
    if caller.role != "librarian":
        statement = statement.where(Loan.member_id == caller.id)
    statement = statement.order_by(Loan.id)

    overdue = []
    for loan in db.scalars(statement):
        day_count = (today - loan.due_date.date()).days
        if day_count > 0:
            fine = round(day_count * (loan.book.price / 10), 2)
            overdue.append(
                {
                    "loan_id": loan.id,
                    "book_id": loan.book_id,
                    "member_id": loan.member_id,
                    "due_date": loan.due_date,
                    "day_count": day_count,
                    "fine": fine,
                }
            )
    return overdue
