"""Shared SQLAlchemy database for ERP and Virtual Office bounded contexts."""
from __future__ import annotations

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Production sets DATABASE_URL to PostgreSQL. SQLite is an explicit local/test fallback.
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./zeroone_shared.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependency بتستخدمها كل route محتاج يتعامل مع قاعدة البيانات.
    بتفتح session، تديها للـ route، وبعدين تقفلها تلقائي حتى لو حصل error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
