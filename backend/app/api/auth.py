from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AdminUser
from ..schemas import Token
from ..security import create_access_token, verify_password
from .deps import current_admin

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(AdminUser).where(AdminUser.username == form.username))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect username or password.")
    return Token(access_token=create_access_token(user.username))


@router.get("/me")
def me(user: AdminUser = Depends(current_admin)):
    return {"username": user.username}
