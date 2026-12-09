from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import DbSession
from app.models import Member
from app.schemas.auth import MemberRegister
from app.settings import settings

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(member_id: int) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(member_id), "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def register_member(db: Session, data: MemberRegister) -> Member:
    existing = db.scalars(select(Member).where(Member.email == data.email)).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Email already registered.")
    member = Member(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role="member",
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def authenticate_member(db: Session, email: str, password: str) -> Member | None:
    member = db.scalars(select(Member).where(Member.email == email)).first()
    if member is None or not verify_password(password, member.hashed_password):
        return None
    return member


def get_current_member(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> Member:
    credentials_error = HTTPException(
        status_code=401,
        detail="Not Authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        member_id = payload.get("sub")
        if member_id is None:
            raise credentials_error
        member = db.get(Member, int(member_id))
    except (InvalidTokenError, ValueError):
        raise credentials_error
    if member is None or not member.is_active:
        raise credentials_error
    return member


def require_librarian(
    current_member: Annotated[Member, Depends(get_current_member)],
) -> Member:
    if current_member.role != "librarian":
        raise HTTPException(status_code=403, detail="Not allowed.")
    return current_member
