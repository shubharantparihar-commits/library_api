from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, books, loans, members
from app.settings import settings

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Library API")


@app.get("/health")
def health():
    return {"status": "ok", "database": settings.database_url}


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(books.router, prefix="/books", tags=["books"])
app.include_router(members.router, prefix="/members", tags=["members"])
app.include_router(loans.router, prefix="/loans", tags=["loans"])
