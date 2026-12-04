from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.db.database import get_session
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.auth import get_current_user
from app.security import create_access_token, verify_login_password


def auth_router() -> APIRouter:
    router = APIRouter(prefix="/auth", tags=["auth"])

    @router.post("/login", response_model=TokenResponse)
    def login(payload: LoginRequest, session: Session = Depends(get_session)) -> TokenResponse:
        user = session.scalar(select(UserRow).where(UserRow.username == payload.username))
        valid = verify_login_password(
            payload.password,
            user.hashed_password if user is not None else None,
        )
        if user is None or not user.is_active or not valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return TokenResponse(
            access_token=create_access_token(user.username, user.role),
            token_type="bearer",
        )

    @router.get("/me", response_model=UserResponse)
    def me(user: UserRow = Depends(get_current_user)) -> UserResponse:
        return UserResponse(
            id=user.id,
            username=user.username,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    return router
