import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from z2.auth import create_access_token
from z2.config import settings
from z2.database import get_db_session
from z2.models.user import User
from z2.validation.schemas import TokenResponse, UserCreate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        201: {"description": "User registered successfully, JWT token returned"},
        409: {"description": "Username or email already registered"},
        422: {"description": "Validation error - check password strength and field formats"},
    },
    summary="Register a new user",
    description="Registers a new user account and returns a JWT access token. "
    "Password must be at least 8 characters with uppercase, lowercase, and a digit.",
)
def register(user_data: UserCreate, db: Session = Depends(get_db_session)):
    # Case-insensitive uniqueness checks
    existing = (
        db.query(User)
        .filter(
            (User.username.ilike(user_data.username)) | (User.email.ilike(user_data.email))
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email already registered")

    hashed = pwd_context.hash(user_data.password)
    new_user = User(username=user_data.username, email=user_data.email, hashed_password=hashed)
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except Exception:
        db.rollback()
        logger.exception("Failed to register user %s", user_data.username)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Registration failed")

    access_token = create_access_token(data={"sub": str(new_user.id), "username": new_user.username})
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        200: {"description": "Login successful, JWT token returned"},
        401: {"description": "Invalid username or password"},
        422: {"description": "Validation error"},
    },
    summary="Login and get a JWT token",
    description="Authenticates a user and returns a JWT access token. Use the token as a Bearer token "
    "in the Authorization header for protected endpoints.",
)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db_session)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if user is None or not pwd_context.verify(form_data.password, user.hashed_password):
        # Log failed login attempts for security monitoring
        logger.warning(
            "Failed login attempt",
            extra={"log_data": {"username": form_data.username, "path": "/auth/login"}},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")

    access_token = create_access_token(data={"sub": str(user.id), "username": user.username})
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )