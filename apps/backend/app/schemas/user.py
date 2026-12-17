from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.user import UserRole


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    is_verified: bool
    onboarding_completed: bool = False
    created_at: datetime
    updated_at: datetime


class UserStatusUpdateRequest(BaseModel):
    is_active: bool
