"""
Auth Service
============
منطق التسجيل وتسجيل الدخول. أول مستخدم يسجّل لشركة معينة بيبقى
Admin تلقائيًا - أبسط قاعدة ممكنة، وكافية للمرحلة دي.
"""
from sqlalchemy.orm import Session

from modules.erp.models.user import User, UserRole
from modules.erp.models.company import Company
from modules.erp.schemas.auth import UserRegister, UserLogin
from modules.erp.core.security import hash_password, verify_password, create_access_token


class CompanyNotFoundError(Exception):
    pass


class EmailAlreadyExistsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class UserNotFoundError(Exception):
    pass


class CannotChangeOwnRoleError(Exception):
    """بترفع لو الأدمن حاول يغيّر دوره هو نفسه - ده بيمنع موقف إن آخر
    أدمن في الشركة يقلّل من صلاحيته بالغلط ويقفل نفسه بره الإدارة."""
    pass


def register_user(db: Session, data: UserRegister) -> User:
    company = db.query(Company).filter(Company.slug == data.company_slug).first()
    if not company:
        raise CompanyNotFoundError(f"لا توجد شركة بالاسم '{data.company_slug}'")

    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise EmailAlreadyExistsError(f"البريد '{data.email}' مستخدم بالفعل")

    # أول مستخدم في الشركة = Admin تلقائيًا، أي حد بعده = Viewer افتراضيًا
    # (الأدمن بعدين يقدر يغيّر الصلاحية - ده هنبنيه لاحقًا)
    is_first_user = db.query(User).filter(User.company_id == company.id).count() == 0
    role = UserRole.ADMIN if is_first_user else UserRole.VIEWER

    user = User(
        company_id=company.id,
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, data: UserLogin) -> str:
    """بترجع access_token جاهز لو البيانات صحيحة."""
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        # نفس رسالة الخطأ في الحالتين (مستخدم مش موجود / كلمة سر غلط) -
        # عشان نمنع حد يكتشف "إيه الإيميلات المسجلة" بتجربة إيميلات
        # وشوف هل الرسالة بتفرق
        raise InvalidCredentialsError("البريد الإلكتروني أو كلمة السر غير صحيحة")

    return create_access_token(user_id=user.id, company_id=user.company_id, role=user.role.value)


def list_company_users(db: Session, company_id: int) -> list[User]:
    return db.query(User).filter(User.company_id == company_id).order_by(User.id).all()


def change_user_role(
    db: Session, target_user_id: int, new_role: UserRole, company_id: int, acting_user_id: int
) -> User:
    """
    بيغيّر دور مستخدم - لازم يكون المستخدم المستهدف تابع لنفس شركة
    الأدمن اللي بيعمل التغيير (عزل الشركات نفسه بيتطبق هنا كمان).
    """
    if target_user_id == acting_user_id:
        raise CannotChangeOwnRoleError("لا يمكنك تغيير دورك الخاص")

    user = (
        db.query(User)
        .filter(User.id == target_user_id, User.company_id == company_id)
        .first()
    )
    if not user:
        raise UserNotFoundError(f"لا يوجد مستخدم بالرقم {target_user_id} في شركتك")

    user.role = new_role
    db.commit()
    db.refresh(user)
    return user
