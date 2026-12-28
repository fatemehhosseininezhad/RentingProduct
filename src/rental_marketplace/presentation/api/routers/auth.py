from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from rental_marketplace.identity.application.exceptions import InvalidCredentials
from rental_marketplace.identity.application.use_cases.login_user import LoginUser
from rental_marketplace.presentation.api.dependencies import get_login_user
from rental_marketplace.presentation.api.schemas.auth import LoginRequest, LoginResponse
from rental_marketplace.shared.domain.value_objects.email import Email

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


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
