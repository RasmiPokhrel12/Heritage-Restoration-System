from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import AdminUser
from ..security import decode_access_token

oauth2 = OAuth2PasswordBearer(tokenUrl=f"{get_settings().api_prefix}/auth/login")


def current_admin(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> AdminUser:
    username = decode_access_token(token)
    user = db.scalar(select(AdminUser).where(AdminUser.username == username)) if username else None
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session. Sign in again.",
                            headers={"WWW-Authenticate": "Bearer"})
    return user
