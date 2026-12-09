from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Loan, Member
from app.schemas.member import MemberCreate, MemberUpdate
from app.services.auth import hash_password


def ensure_email_free(db: Session, email: str, exclude_id: int | None = None) -> None:
    statement = select(Member).where(Member.email == email)
    if exclude_id is not None:
        statement = statement.where(Member.id != exclude_id)
    if db.scalars(statement).first() is not None:
        raise HTTPException(status_code=409, detail="Email already registered.")


def create_member(db: Session, data: MemberCreate) -> Member:
    ensure_email_free(db, data.email)
    member = Member(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=data.role,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def get_member_for_caller(db: Session, member_id: int, caller: Member) -> Member:
    if caller.role != "librarian" and caller.id != member_id:
        raise HTTPException(status_code=404, detail="Member not found.")
    member = db.get(Member, member_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    return member


def update_member(
    db: Session, member_id: int, data: MemberUpdate, caller: Member
) -> Member:
    member = get_member_for_caller(db, member_id, caller)
    privileged = data.model_fields_set & {"role", "is_active"}
    if privileged and caller.role != "librarian":
        raise HTTPException(status_code=403, detail="Not allowed.")
    ensure_email_free(db, data.email, exclude_id=member_id)
    member.name = data.name
    member.email = data.email
    if data.role is not None:
        member.role = data.role
    if data.is_active is not None:
        member.is_active = data.is_active
    db.commit()
    db.refresh(member)
    return member


def delete_member(db: Session, member_id: int) -> None:
    member = db.get(Member, member_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    has_loans = db.scalars(select(Loan.id).where(Loan.member_id == member_id)).first()
    if has_loans is not None:
        raise HTTPException(status_code=409, detail="Member has loan records.")
    db.delete(member)
    db.commit()
