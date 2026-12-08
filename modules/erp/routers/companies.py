"""
Company Router
==============
ده الـ endpoint اللي أي عميل جديد هيسجّل بيه في النظام ("signup").
لاحظ: ده الـ Router الوحيد اللي معندوش company_id dependency،
لأن المنطق هنا هو "إنشاء" الشركة نفسها - مفيش company_id موجود لسه
قبل ما الشركة دي تتعمل.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from modules.erp.core.database import get_db
from modules.erp.models.company import Company
from modules.erp.schemas.company import CompanyCreate, CompanyResponse

router = APIRouter(prefix="/companies", tags=["الشركات"])


@router.post("/", response_model=CompanyResponse)
def create_company(data: CompanyCreate, db: Session = Depends(get_db)):
    existing = db.query(Company).filter(Company.slug == data.slug).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"الـ slug '{data.slug}' مستخدم بالفعل")

    company = Company(**data.model_dump())
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


@router.get("/", response_model=list[CompanyResponse])
def list_companies(db: Session = Depends(get_db)):
    return db.query(Company).all()
