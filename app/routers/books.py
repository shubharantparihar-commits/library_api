from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.database import DbSession
from app.models import Member
from app.schemas.book import BookCreate, BookOut
from app.services import books as book_service
from app.services.auth import require_librarian

router = APIRouter()

Librarian = Annotated[Member, Depends(require_librarian)]


@router.post("", status_code=201, response_model=BookOut)
def create_book(data: BookCreate, db: DbSession, librarian: Librarian):
    return book_service.create_book(db, data)


@router.get("", response_model=list[BookOut])
def list_books(
    db: DbSession,
    q: str | None = None,
    available: bool | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
):
    return book_service.get_books(db, q=q, available=available, skip=skip, limit=limit)


@router.get("/{book_id}", response_model=BookOut)
def read_book(book_id: int, db: DbSession):
    return book_service.get_book(db, book_id)


@router.put("/{book_id}", response_model=BookOut)
def replace_book(book_id: int, data: BookCreate, db: DbSession, librarian: Librarian):
    return book_service.replace_book(db, book_id, data)


@router.delete("/{book_id}", status_code=204)
def delete_book(book_id: int, db: DbSession, librarian: Librarian):
    book_service.delete_book(db, book_id)
