from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LoanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    book_id: int


class LoanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    book_id: int
    member_id: int
    borrow_date: datetime
    due_date: datetime
    return_date: datetime | None


class OverdueLoanOut(BaseModel):
    loan_id: int
    book_id: int
    member_id: int
    due_date: datetime
    day_count: int
    fine: float
