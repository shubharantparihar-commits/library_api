# Library API

## Overview

A library member uses this API to borrow and return books. A loan is one member taking one available copy until they bring it back.

- Register creates a member with role `member`.
- A librarian is a member with role `librarian`. A librarian creates and deletes books and members, and updates books.
- A member may update only their own name and email.
- A logged-in member borrows only for themselves. Returns are for their own loans, or any loan for a librarian.
- An overdue loan has a fine: `day_count * (book.price / 10)`.

## Requirements

- Python 3.13
- Windows PowerShell commands below

## Setup

```powershell
cd Day13\library-api
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Environment variables

Copy the example file, then replace the placeholder secret with your own long random string.

```powershell
copy .env.example .env
```

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `SECRET_KEY` | yes | none | Signs the login tokens. Keep it private. |
| `DATABASE_URL` | no | `sqlite:///library_api.db` | Database file the server uses. |

`.env` and `.venv` are never committed. `.env.example` shows the names only.

## Run the server

```powershell
.\.venv\Scripts\fastapi.exe dev .\app\main.py
```

Or:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to try every endpoint.

## Create the first librarian

Register always creates a member, so the first librarian must be promoted once in the database:

1. In `/docs`, call `POST /auth/register` with `librarian@example.com` and a password of at least 8 characters.
2. Run this command from `Day13\library-api`:

```powershell
.\.venv\Scripts\python.exe -c "from sqlalchemy import select; from app.database import Session, engine; from app.models import Member; db = Session(engine); member = db.scalars(select(Member).where(Member.email == 'librarian@example.com')).one(); member.role = 'librarian'; db.commit(); db.close(); print(member.role)"
```

It prints `librarian`. After that, no public route can create a librarian.

## Example requests

Replace `<token>` with the `access_token` from the login response.

Register:

```powershell
curl.exe -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d "{\"name\": \"Asha\", \"email\": \"asha@example.com\", \"password\": \"secret123\"}"
```

Log in (form data, the email goes in `username`):

```powershell
curl.exe -X POST http://127.0.0.1:8000/auth/token -d "username=asha@example.com&password=secret123"
```

Borrow a book (the member comes from the token):

```powershell
curl.exe -X POST http://127.0.0.1:8000/loans/borrow -H "Authorization: Bearer <token>" -H "Content-Type: application/json" -d "{\"book_id\": 1}"
```

Return a loan:

```powershell
curl.exe -X POST http://127.0.0.1:8000/loans/return/1 -H "Authorization: Bearer <token>"
```

Overdue report with fines:

```powershell
curl.exe http://127.0.0.1:8000/loans/overdue -H "Authorization: Bearer <token>"
```

Search books by title or author, only books with copies left, page 2:

```powershell
curl.exe "http://127.0.0.1:8000/books?q=roy&available=true&skip=10&limit=10"
```

## Endpoints

| Method | URL | Who | Success |
|---|---|---|---|
| POST | `/auth/register` | public | 201 |
| POST | `/auth/token` | public | 200 |
| GET | `/auth/me` | logged-in | 200 |
| POST | `/books` | librarian | 201 |
| GET | `/books` | public | 200 |
| GET | `/books/{book_id}` | public | 200 |
| PUT | `/books/{book_id}` | librarian | 200 |
| DELETE | `/books/{book_id}` | librarian | 204 |
| POST | `/members` | librarian | 201 |
| GET | `/members/{member_id}` | own id or librarian | 200 |
| PUT | `/members/{member_id}` | own id or librarian | 200 |
| DELETE | `/members/{member_id}` | librarian | 204 |
| POST | `/loans/borrow` | logged-in | 201 |
| POST | `/loans/return/{loan_id}` | own loan or librarian | 200 |
| GET | `/loans` | logged-in | 200 |
| GET | `/loans/overdue` | logged-in | 200 |

## Errors

| Situation | Status | Detail |
|---|---|---|
| Duplicate book title | 409 | `Title already exists.` |
| Duplicate member email | 409 | `Email already registered.` |
| Book, member, or loan missing | 404 | `Book not found.` / `Member not found.` / `Loan not found.` |
| Body fails validation | 422 | FastAPI validation error |
| Missing or bad token | 401 | `Not authenticated` |
| Member calls a librarian route | 403 | `Not allowed.` |
| No copies left | 409 | `No copies available.` |
| Member has 3 open loans | 409 | `Borrow limit reached.` |
| Loan already returned | 409 | `Loan already returned.` |
| Book has loans, cannot delete | 409 | `Book has loan records.` |
| Member has loans, cannot delete | 409 | `Member has loan records.` |

## Run the tests and Ruff

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
```

The tests use `test_library.db`, so they never change `library_api.db`.

## Project layout

- `app/main.py`: creates the app and includes the routers.
- `app/settings.py`: reads `.env`.
- `app/database.py`: engine, session, and `get_db`.
- `app/models.py`: `Book`, `Member`, and `Loan` tables.
- `app/schemas/`: request and response models.
- `app/services/`: business rules, the database work, and the fine calculation.
- `app/routers/`: the URL paths, status codes, and who may call each one.
- `tests/test_library.py`: 12 pytest tests.
