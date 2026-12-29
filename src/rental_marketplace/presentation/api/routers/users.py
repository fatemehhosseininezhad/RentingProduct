from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from rental_marketplace.identity.application.exceptions import (
    EmailAlreadyRegistered,
    NationalCodeAlreadyRegistered,
    PhoneNumberAlreadyRegistered,
)
from rental_marketplace.identity.application.use_cases.register_user import RegisterUser
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.advertisement.application.use_cases.get_user_advertisements import (
    GetUserAdvertisements,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement_images import (
    GetAdvertisementImages,
)
from rental_marketplace.presentation.api.dependencies import (
    get_current_user,
    get_advertisement_images,
    get_register_user,
    get_user_advertisements,
)
from rental_marketplace.presentation.api.schemas.advertisement import AdvertisementResponse
from rental_marketplace.presentation.api.schemas.user import (
    RegisterUserRequest,
    UserResponse,
)
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.email import Email
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.national_code import NationalCode
from rental_marketplace.shared.domain.value_objects.phone_number import PhoneNumber

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me/advertisements", response_model=list[AdvertisementResponse])
def get_my_advertisements(
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[
        GetUserAdvertisements, Depends(get_user_advertisements)
    ],
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
) -> list[AdvertisementResponse]:
    advertisements = use_case.execute(current_user.id)
    images = images_use_case.execute([advertisement.id for advertisement in advertisements])
    return [
        AdvertisementResponse.from_advertisement(advertisement, images.get(advertisement.id))
        for advertisement in advertisements
    ]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: RegisterUserRequest,
    use_case: Annotated[RegisterUser, Depends(get_register_user)],
) -> UserResponse:
    try:
        user = use_case.execute(
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=Email(payload.email),
            phone_number=PhoneNumber(payload.phone_number),
            national_code=NationalCode(payload.national_code),
            address=Address(
                payload.address.country,
                payload.address.city,
                payload.address.street,
                payload.address.postal_code,
            ),
            iban=IBAN(payload.iban),
            password=payload.password,

        )
    except PhoneNumberAlreadyRegistered as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except NationalCodeAlreadyRegistered as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except EmailAlreadyRegistered as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    return UserResponse(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email.value,
        phone_number=user.phone_number.value,
        is_active=user.is_active,
        created_at=user.created_at,
    )
