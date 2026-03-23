from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

# Users
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    class Config:
        orm_mode = True

# Auth
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[int] = None

# Servers
class ServerCreate(BaseModel):
    name: str
    description: Optional[str] = None

class ServerOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    stored_status: Optional[str] = None
    current_status: Optional[str] = None
    next_slot: Optional[datetime] = None

    class Config:
        orm_mode = True
        
# Bookings
class BookingCreate(BaseModel):
    user_id: int
    server_id: int
    start_time: datetime
    end_time: datetime

class BookingOut(BaseModel):
    id: int
    user_id: int
    server_id: int
    start_time: datetime
    end_time: datetime 
    created_at: datetime    
    class Config:
        orm_mode = True
