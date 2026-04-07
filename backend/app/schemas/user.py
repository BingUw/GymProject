from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from app.models.user import UserLevel


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    nickname: Optional[str] = ""


class UserLogin(BaseModel):
    username: str
    password: str


class UserUpdate(BaseModel):
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    level: Optional[UserLevel] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    age: Optional[int] = None


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    nickname: str
    avatar: str
    level: UserLevel
    height: Optional[float]
    weight: Optional[float]
    age: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: int
