import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.ratelimit import limiter, rate_limit
from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.db.models import User
from app.db.session import get_session
from app.services.google_auth import GoogleAuthError, verify_google_token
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


@router.get("/config")
def auth_config():
    """Public: which sign-in options the frontend should show."""
    return {"google_client_id": settings.google_client_id or None}


class GoogleCredential(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)  # the ID token from Google's button


@router.post("/google", dependencies=[Depends(rate_limit("google", 20, 300))])
def google_login(body: GoogleCredential, session: Session = Depends(get_session)):
    """Sign in with Google; creates the account on first use if Google sign-up is allowed."""
    try:
        email = verify_google_token(body.credential)
    except GoogleAuthError as exc:
        raise HTTPException(401, str(exc))

    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        if not settings.allow_google_signup:
            raise HTTPException(403, "No account exists for this Google address.")
        # no usable password: this account signs in with Google
        user = User(email=email, password_hash=hash_password(secrets.token_urlsafe(32)))
        session.add(user)
        try:
            session.commit()
        except IntegrityError:  # created by a parallel request a moment ago
            session.rollback()
            user = session.scalar(select(User).where(User.email == email))
    if not user.is_active:
        raise HTTPException(403, "This account is disabled.")
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "seen_samples": user.seen_samples_at is not None}


@router.post("/me/seen-samples", status_code=204)
def mark_samples_seen(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """Called when the user leaves the welcome samples page, so it is not shown again."""
    db_user = session.get(User, user.id)
    if db_user.seen_samples_at is None:
        db_user.seen_samples_at = datetime.now(timezone.utc)
        session.commit()