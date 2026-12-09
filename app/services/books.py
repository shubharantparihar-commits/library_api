from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Book, Loan
from app.schemas.book import BookCreate


def create_book(db: Session, data: BookCreate) -> Book:
    existing = db.scalars(
        select(Book).where(
            func.lower(func.trim(Book.title)) == data.title.strip().lower()
        )
    ).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Title already exists.")
    book = Book(
        title=data.title.strip(),
        author=data.author,
        price=data.price,
        total_count=data.total_count,
        available_count=data.total_count,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


def get_books(
    db: Session,
    q: str | None = None,
    available: bool | None = None,
    skip: int = 0,
    limit: int = 10,
) -> list[Book]:
    statement = select(Book)
    if q is not None and q.strip() != "":
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            or_(Book.title.ilike(pattern), Book.author.ilike(pattern))
        )
    if available is True:
        statement = statement.where(Book.available_count > 0)
    statement = statement.order_by(Book.id).offset(skip).limit(limit)
    return list(db.scalars(statement))


def get_book(db: Session, book_id: int) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found.")
    return book


def replace_book(db: Session, book_id: int, data: BookCreate) -> Book:
    book = get_book(db, book_id)
    existing = db.scalars(
        select(Book).where(
            func.lower(func.trim(Book.title)) == data.title.strip().lower(),
            Book.id != book.id,
        )
    ).first()
    on_loan = db.scalar(
        select(func.count())
        .select_from(Loan)
        .where(Loan.book_id == book_id, Loan.return_date.is_(None))
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Title already exists.")
    book.title = data.title.strip()
    book.author = data.author
    book.price = data.price
    if data.total_count < on_loan:
        raise HTTPException(
            status_code=409, detail="Total count cannot be lower than copies on loan."
        )
    book.total_count = data.total_count
    book.available_count = data.total_count - on_loan
    db.commit()
    db.refresh(book)
    return book


def delete_book(db: Session, book_id: int) -> None:
    has_loans = db.scalars(select(Loan.id).where(Loan.book_id == book_id)).first()
    if has_loans is not None:
        raise HTTPException(status_code=409, detail="Book has loan records.")
    book = get_book(db, book_id)
    db.delete(book)
    db.commit()
