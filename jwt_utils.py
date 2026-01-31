from datetime import datetime, timedelta
from jose import jwt

SECRET_KEY = "PLEASE_CHANGE_THIS_TO_RANDOM_STRING"
ALGORITHM = "HS256"
EXPIRE_MINUTES = 60 * 24

def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(minutes=EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
