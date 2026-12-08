"""
User Model (المستخدم)
========================
كل مستخدم تابع لشركة واحدة بالظبط (company_id). ده معناه إن نفس
الشخص لو عايز يشتغل على شركتين مختلفتين، لازم يبقى ليه حسابين
منفصلين - تصميم بسيط ومناسب للمرحلة دي.

كلمة السر بتتخزن مشفّرة (hash) أبدًا، مش نص صريح - لو حصل اختراق
لقاعدة البيانات، المخترق ميقدرش يشوف كلمات السر الحقيقية.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from datetime import datetime, timezone
import enum

from modules.erp.core.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"        # صاحب الشركة - كل الصلاحيات
    ACCOUNTANT = "accountant"  # محاسب - يقدر يدير الفواتير والمشتريات
    VIEWER = "viewer"       # مشاهدة بس


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)

    email = Column(String(200), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(200), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<User id={self.id} email={self.email!r} role={self.role.value}>"
