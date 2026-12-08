from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.ratelimit import limiter, rate_limit
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)  # max stops giant-input abuse


@router.post("/register", status_code=201, dependencies=[Depends(rate_limit("register", 10, 3600))])
def register(body: Credentials, session: Session = Depends(get_session)):
    if not settings.allow_registration:
        raise HTTPException(403, "Registration is closed.")
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "That email is already registered.")
    return {"id": user.id, "email": user.email}


@router.post("/login", dependencies=[Depends(rate_limit("login", 10, 300))])
def login(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    """Swagger's Authorize button posts here; 'username' is the email."""
    email = form.username.lower()
    if not limiter.allow(f"login-email:{email}", 10, 900):
        raise HTTPException(
            429, "Too many attempts for this account. Try again later.", headers={"Retry-After": "900"}
        )
    user = session.scalar(select(User).where(User.email == email))
    password_ok = verify_password(form.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not password_ok or not user.is_active:
        raise HTTPException(
            401, "Wrong email or password.", headers={"WWW-Authenticate": "Bearer"}
        )
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email}