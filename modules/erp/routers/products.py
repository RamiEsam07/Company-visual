from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from modules.erp.core.database import get_db
from modules.erp.core.tenancy import get_current_company_id, require_roles
from modules.erp.schemas.product import ProductCreate, ProductResponse
from modules.erp.services import product_service

router = APIRouter(prefix="/products", tags=["المنتجات"])


@router.post(
    "/",
    response_model=ProductResponse,
    dependencies=[Depends(require_roles("admin", "accountant"))],
)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    try:
        return product_service.create_product(db, data, company_id)
    except product_service.DuplicateProductNameError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/", response_model=list[ProductResponse])
def list_products(
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    return product_service.list_products(db, company_id)


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    product = product_service.get_product(db, product_id, company_id)
    if not product:
        raise HTTPException(status_code=404, detail="الصنف غير موجود")
    return product
