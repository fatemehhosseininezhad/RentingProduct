from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from rental_marketplace.identity.application.exceptions import InvalidCredentials
from rental_marketplace.identity.application.use_cases.login_user import LoginUser
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import get_current_user, get_login_user
from rental_marketplace.presentation.api.schemas.auth import LoginRequest, LoginResponse
from rental_marketplace.presentation.api.schemas.user import UserResponse
from rental_marketplace.shared.domain.value_objects.email import Email

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    return UserResponse(
        id=current_user.id,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        email=current_user.email.value,
        phone_number=current_user.phone_number.value,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
    )


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    use_case: Annotated[LoginUser, Depends(get_login_user)],
) -> LoginResponse:
    try:
        access_token = use_case.execute(Email(payload.email), payload.password)
    except InvalidCredentials as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    return LoginResponse(access_token=access_token)
