from pydantic import BaseModel, ConfigDict, EmailStr
from datetime import datetime

from modules.erp.models.user import UserRole


class UserRegister(BaseModel):
    """
    لاحظ: مفيش company_id هنا. المستخدم الأول لشركة معينة بيسجّل
    وبيحدد الشركة، لكن أي مستخدم بعد كده (محاسب مثلًا) المفروض
    يتضاف عن طريق الأدمن، مش يختار company_id بنفسه وقت التسجيل
    (ده كان هيبقى ثغرة: أي حد يقدر "ينضم" لأي شركة بمجرد معرفة رقمها).
    """
    email: EmailStr
    password: str
    full_name: str | None = None
    company_slug: str  # المستخدم بيكتب اسم الشركة (slug)، مش رقمها


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str | None
    role: UserRole
    company_id: int

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RoleChangeRequest(BaseModel):
    new_role: UserRole
