from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base, get_db
from app.main import app
from app.models import Loan, Member

test_engine = create_engine(
    "sqlite:///./test_library.db", connect_args={"check_same_thread": False}
)


def override_get_db():
    db = Session(test_engine)
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


def register_and_login(
    name: str, email: str, password: str = "secret123", make_librarian: bool = False
) -> dict[str, str]:
    res = client.post(
        "/auth/register", json={"name": name, "email": email, "password": password}
    )
    assert res.status_code == 201, res.text
    if make_librarian:
        with Session(test_engine) as db:
            member = db.scalars(select(Member).where(Member.email == email)).one()
            member.role = "librarian"
            db.commit()
    token_res = client.post(
        "/auth/token",
        data={"username": email, "password": password},
    )
    assert token_res.status_code == 200, token_res.text
    token = token_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def librarian_headers():
    return register_and_login("Lib", "lib@example.com", make_librarian=True)


@pytest.fixture
def member_headers():
    return register_and_login("Asha", "asha@example.com")


def test_duplicate_email_returns_409(librarian_headers):
    response = client.post(
        "/members",
        headers=librarian_headers,
        json={
            "name": "Asha",
            "email": "asha@example.com",
            "password": "ashaSecret",
            "role": "member",
        },
    )
    assert response.status_code == 201, response.text
    response2 = client.post(
        "/members",
        headers=librarian_headers,
        json={
            "name": "Asha",
            "email": "asha@example.com",
            "password": "ashaSecret",
            "role": "member",
        },
    )
    assert response2.status_code == 409, response.text


def test_create_book_as_librarian(librarian_headers):
    response = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Test",
            "author": "TestAuthor",
            "price": 299,
            "total_count": 12,
        },
    )
    assert response.status_code == 201, response.text


def test_member_cannot_create_book(member_headers):
    response = client.post(
        "/books",
        headers=member_headers,
        json={
            "title": "Test",
            "author": "TestAuthor",
            "price": 299,
            "total_count": 12,
        },
    )
    assert response.status_code == 403, response.text


def test_create_duplicate_title_returns_409(librarian_headers):
    response = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Test",
            "author": "TestAuthor",
            "price": 299,
            "total_count": 12,
        },
    )
    assert response.status_code == 201, response.text
    response = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Test",
            "author": "TestAuthor",
            "price": 299,
            "total_count": 12,
        },
    )
    assert response.status_code == 409, response.text


def test_create_book_validation_422(librarian_headers):
    response = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "",
            "author": "TestAuthor",
            "price": 299,
            "total_count": 12,
        },
    )
    assert response.status_code == 422, response.text


def test_get_missing_book_returns_404():
    response = client.get("/books/999")
    assert response.status_code == 404, response.text


def test_borrow_requires_login(librarian_headers):
    responseBook = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Test",
            "author": "TestAuthor",
            "price": 299,
            "total_count": 12,
        },
    )
    assert responseBook.status_code == 201, responseBook.text
    response = client.post("/loans/borrow", json={"book_id": 1})
    assert response.status_code == 401, response.text


def test_overdue_report(librarian_headers, member_headers):
    book_res = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Overdue Book",
            "author": "Author A",
            "price": 350,
            "total_count": 5,
        },
    )
    assert book_res.status_code == 201, book_res.text
    book_id = book_res.json()["id"]

    borrow_res = client.post(
        "/loans/borrow",
        headers=member_headers,
        json={"book_id": book_id},
    )
    assert borrow_res.status_code == 201, borrow_res.text
    loan_id = borrow_res.json()["id"]
    with Session(test_engine) as db:
        loan = db.get(Loan, loan_id)
        loan.due_date = datetime.now(UTC) - timedelta(days=5)
        db.commit()

    overdue_res = client.get("/loans/overdue", headers=librarian_headers)
    assert overdue_res.status_code == 200, overdue_res.text
    overdue_ids = [item["loan_id"] for item in overdue_res.json()]
    assert loan_id in overdue_ids
    item = next(i for i in overdue_res.json() if i["loan_id"] == loan_id)
    assert item["day_count"] == 5
    assert item["fine"] == 175.0

def test_put_total_below_loans_returns_409(librarian_headers, member_headers):
    book_res = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Limited Stock Book",
            "author": "Author B",
            "price": 409,
            "total_count": 2,
        },
    )
    assert book_res.status_code == 201, book_res.text
    book_id = book_res.json()["id"]
    for _ in range(2):
        res = client.post(
            "/loans/borrow", headers=member_headers, json={"book_id": book_id}
        )
        assert res.status_code == 201, res.text
    update_res = client.put(
        f"/books/{book_id}",
        headers=librarian_headers,
        json={
            "title": "Limited Stock Book",
            "author": "Author B",
            "price": 400,
            "total_count": 1,
        },
    )
    assert update_res.status_code == 409, update_res.text


def test_delete_book_with_loan_returns_409(librarian_headers, member_headers):
    book_res = client.post(
        "/books",
        headers=librarian_headers,
        json={
            "title": "Active Loan Book",
            "author": "Author C",
            "price": 500,
            "total_count": 3,
        },
    )
    assert book_res.status_code == 201, book_res.text
    book_id = book_res.json()["id"]

    borrow_res = client.post(
        "/loans/borrow",
        headers=member_headers,
        json={"book_id": book_id},
    )
    assert borrow_res.status_code == 201, borrow_res.text

    delete_res = client.delete(
        f"/books/{book_id}",
        headers=librarian_headers,
    )
    assert delete_res.status_code == 409, delete_res.text

def test_register_member():
    response = client.post(
        "/auth/register",
        json={"name": "Asha", "email": "asha@example.com", "password": "ashaSecret"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["role"] == "member"
    assert "password" not in body and "hashed_password" not in body

def test_borrow_and_return_loan(librarian_headers, member_headers):
    book_res = client.post(
        "/books",
        headers=librarian_headers,
        json={"title": "Return Me", "author": "Author D", "price": 200, "total_count": 1},
    )
    assert book_res.status_code == 201, book_res.text
    book_id = book_res.json()["id"]

    borrow_res = client.post(
        "/loans/borrow", headers=member_headers, json={"book_id": book_id}
    )
    assert borrow_res.status_code == 201, borrow_res.text
    loan_id = borrow_res.json()["id"]
    assert client.get(f"/books/{book_id}").json()["available_count"] == 0

    return_res = client.post(f"/loans/return/{loan_id}", headers=member_headers)
    assert return_res.status_code == 200, return_res.text
    assert return_res.json()["return_date"] is not None
    assert client.get(f"/books/{book_id}").json()["available_count"] == 1