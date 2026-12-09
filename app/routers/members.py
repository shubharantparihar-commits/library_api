from typing import Annotated

from fastapi import APIRouter, Depends

from app.database import DbSession
from app.models import Member
from app.schemas.auth import MemberOut
from app.schemas.member import MemberCreate, MemberUpdate
from app.services import members as member_service
from app.services.auth import get_current_member, require_librarian

router = APIRouter()

CurrentMember = Annotated[Member, Depends(get_current_member)]
Librarian = Annotated[Member, Depends(require_librarian)]


@router.post("", status_code=201, response_model=MemberOut)
def create_member(data: MemberCreate, db: DbSession, librarian: Librarian):
    return member_service.create_member(db, data)


@router.get("/{member_id}", response_model=MemberOut)
def read_member(member_id: int, db: DbSession, current: CurrentMember):
    return member_service.get_member_for_caller(db, member_id, current)


@router.put("/{member_id}", response_model=MemberOut)
def update_member(
    member_id: int, data: MemberUpdate, db: DbSession, current: CurrentMember
):
    return member_service.update_member(db, member_id, data, current)


@router.delete("/{member_id}", status_code=204)
def delete_member(member_id: int, db: DbSession, librarian: Librarian):
    member_service.delete_member(db, member_id)
