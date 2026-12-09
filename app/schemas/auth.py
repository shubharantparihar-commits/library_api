from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MemberRegister(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    email: str = Field(min_length=5, max_length=100)
    password: str = Field(min_length=8, max_length=100)


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool
    joining_date: datetime


class Token(BaseModel):
    access_token: str
    token_type: str
