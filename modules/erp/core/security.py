"""
Security Core
=============
هنا كل منطق الأمان: تشفير كلمات السر، وتوليد/فك تشفير JWT tokens.

مهم جدًا: SECRET_KEY دي *لازم* تتغيّر في أي بيئة إنتاج حقيقية،
وتتخزن كـ environment variable مش مكتوبة في الكود. هنا سايبينها
كقيمة ثابتة بس للتعلم/التجربة المحلية.
"""
import os
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
from jose import jwt, JWTError

# ----- إعدادات -----
# في بيئة حقيقية: SECRET_KEY = os.environ["JWT_SECRET_KEY"] (تتفشل لو مش موجودة)
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-only-secret-change-in-production-3f8a9b2c")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # يوم كامل - مناسب للتعلم، تقصر في الإنتاج

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: int, company_id: int, role: str) -> str:
    """
    بتولّد JWT موقّع. الـ payload (البيانات جوه التوكن) بيحتوي على
    company_id - وده أهم حاجة: بعد كده، company_id مش هياخده النظام
    من حاجة المستخدم بيبعتها بنفسه (زي الـ header القديم)، لكن من
    جوه توكن موقّع ميقدرش يتلاعب بيه من غير ما يبقى معاه الـ SECRET_KEY.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "company_id": company_id,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


class InvalidTokenError(Exception):
    pass


def decode_access_token(token: str) -> dict:
    """
    بتفك تشفير التوكن وتتأكد من توقيعه. لو حد حاول يعدّل التوكن
    يدويًا (مثلاً يغيّر company_id جواه)، التوقيع هيبقى غير متطابق
    والمكتبة هترفع JWTError تلقائيًا - من غير ما نكتب أي تحقق يدوي.
    """
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise InvalidTokenError("التوكن غير صالح أو منتهي الصلاحية")
