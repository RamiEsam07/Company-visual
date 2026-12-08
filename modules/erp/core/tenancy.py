"""
Tenancy Context (بعد إضافة Authentication حقيقي)
==================================================
دلوقتي company_id بييجي من JWT token موقّع، مش من header
المستخدم بيتحكم فيه بنفسه. الفرق الجوهري:

- قبل: X-Company-ID header -> أي حد يقدر يغيّره ويدّعي إنه شركة تانية
- دلوقتي: التوكن موقّع بمفتاح النظام السري. تعديل company_id جوه
  التوكن بيكسر التوقيع فورًا، فالنظام بيرفضه تلقائيًا (جرّبنا ده
  فعليًا في اختبار التلاعب بالتوكن).

التوكن بييجي في الـ header القياسي: Authorization: Bearer <token>
"""
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from modules.erp.core.security import decode_access_token, InvalidTokenError

# tokenUrl هنا مجرد توثيق لـ /docs - بيوضح للمستخدم منين ياخد التوكن
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


class CurrentUser:
    """تمثيل بسيط للمستخدم الحالي، مستخرج من التوكن."""
    def __init__(self, user_id: int, company_id: int, role: str):
        self.user_id = user_id
        self.company_id = company_id
        self.role = role


def get_current_user(token: str = Depends(oauth2_scheme)) -> CurrentUser:
    """
    Dependency بتفك التوكن وتتحقق منه. أي Router يحتاج معرفة هوية
    المستخدم الحالي (ومنه company_id) هيستخدم الدالة دي.
    """
    try:
        payload = decode_access_token(token)
    except InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=str(e), headers={"WWW-Authenticate": "Bearer"})

    user_id = payload.get("sub")
    company_id = payload.get("company_id")
    role = payload.get("role")

    if user_id is None or company_id is None:
        raise HTTPException(status_code=401, detail="توكن غير مكتمل البيانات")

    return CurrentUser(user_id=int(user_id), company_id=company_id, role=role)


def get_current_company_id(current_user: CurrentUser = Depends(get_current_user)) -> int:
    """
    نفس الاسم القديم عشان كل الـ Routers الموجودة تفضل شغالة من
    غير تعديل - بس دلوقتي بتاخد القيمة من توكن موقّع بدل الـ header.
    """
    return current_user.company_id


def require_roles(*allowed_roles: str):
    """
    Factory بترجع Dependency بيتأكد إن دور المستخدم الحالي ضمن
    الأدوار المسموحة. الاستخدام في أي Router:

        @router.post("/", dependencies=[Depends(require_roles("admin", "accountant"))])

    لو دور المستخدم مش في القائمة، بترفض الطلب فورًا بـ 403 (ممنوع)
    قبل ما توصل لأي منطق تاني في الـ endpoint.
    """
    def checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"صلاحيتك ('{current_user.role}') لا تسمح بهذا الإجراء. "
                       f"مطلوب: {list(allowed_roles)}",
            )
        return current_user
    return checker
