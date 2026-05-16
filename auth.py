from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta

SECRET = "milaris_secret"
ALGO = "HS256"

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(p):
    return pwd.hash(p)


def verify_password(p, h):
    return pwd.verify(p, h)


def create_token(data: dict):
    data.update({"exp": datetime.utcnow() + timedelta(hours=12)})
    return jwt.encode(data, SECRET, algorithm=ALGO)