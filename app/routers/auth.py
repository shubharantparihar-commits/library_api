from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.database import DbSession
from app.models import Member
from app.schemas.auth import MemberOut, MemberRegister, Token
from app.services.auth import (
    authenticate_member,
    create_access_token,
    get_current_member,
    register_member,
)

router = APIRouter()
CurrentMember = Annotated[Member, Depends(get_current_member)]


@router.post("/register", status_code=201, response_model=MemberOut)
def register(data: MemberRegister, db: DbSession):
    return register_member(db, data)


@router.post("/token", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    member = authenticate_member(db, form.username, form.password)
    if member is None:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(member.id), token_type="bearer")


@router.get("/me", response_model=MemberOut)
def read_me(current_member: CurrentMember):
    return current_member
