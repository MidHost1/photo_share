from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr
from models import UserRole
from typing import List


class UserCreate(BaseModel): # Schema for creating a new user
    username: str
    email: EmailStr
    password: str
    

class UserResponse(BaseModel): # Schema for returning user data in responses (Without password)
    id: int
    username: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    
    
class Config: # Allows Pydantic to read data directly from SQLAlchemy models
    from_attributes = (
        True
    )
    
    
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
    user_id: int
    created_at: datetime
    tags: List[TagResponse] = []

    model_config = ConfigDict(from_attributes=True)
    


