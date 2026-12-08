from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from modules.erp.core.database import get_db
from modules.erp.core.tenancy import get_current_company_id, get_current_user, require_roles, CurrentUser
from modules.erp.schemas.auth import UserRegister, UserLogin, UserResponse, TokenResponse, RoleChangeRequest
from modules.erp.services import auth_service

router = APIRouter(prefix="/auth", tags=["الدخول والتسجيل"])


@router.post("/register", response_model=UserResponse)
def register(data: UserRegister, db: Session = Depends(get_db)):
    try:
        return auth_service.register_user(db, data)
    except auth_service.CompanyNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except auth_service.EmailAlreadyExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    try:
        token = auth_service.authenticate_user(db, data)
        return TokenResponse(access_token=token)
    except auth_service.InvalidCredentialsError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/users", response_model=list[UserResponse], dependencies=[Depends(require_roles("admin"))])
def list_users(
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
):
    """عرض كل مستخدمي الشركة - للأدمن فقط."""
    return auth_service.list_company_users(db, company_id)


@router.post(
    "/users/{user_id}/role",
    response_model=UserResponse,
    dependencies=[Depends(require_roles("admin"))],
)
def change_user_role(
    user_id: int,
    data: RoleChangeRequest,
    db: Session = Depends(get_db),
    company_id: int = Depends(get_current_company_id),
    current_user: CurrentUser = Depends(get_current_user),
):
    """تغيير دور مستخدم تاني في نفس الشركة - للأدمن فقط."""
    try:
        return auth_service.change_user_role(
            db, user_id, data.new_role, company_id, current_user.user_id
        )
    except auth_service.UserNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except auth_service.CannotChangeOwnRoleError as e:
        raise HTTPException(status_code=400, detail=str(e))
