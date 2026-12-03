from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from models import UserRole


class UserCreate(BaseModel):
    username: str = Field(max_length=50)
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    
class UserProfile(BaseModel):
    username: str
    created_at: datetime
    photos_count: int
    
class UserUpdate(BaseModel):
    username: str | None = Field(default=None, max_length=50)
    email: EmailStr | None = None

class PhotoBase(BaseModel):
    description: str
    image_url: str


class PhotoCreate(PhotoBase):
    tags: list[str] = []


class PhotoUpdate(BaseModel):
    description: str | None = None
    tags: list[str] | None = None


class TagResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class PhotoResponse(PhotoBase):
    id: int
    description: str | None = None
    image_url: str
    user_id: int
    created_at: datetime
    tags: List[TagResponse] = []

    model_config = ConfigDict(from_attributes=True)


class PhotoTransformRequest(BaseModel):
    width: int | None = None
    height: int | None = None
    crop: str = "fill"
    effect: str | None = None


class CommentCreate(BaseModel):
    text: str


class CommentUpdate(BaseModel):
    text: str


class CommentResponse(BaseModel):
    id: int
    text: str
    photo_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
