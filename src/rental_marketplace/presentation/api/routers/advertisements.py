from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from rental_marketplace.advertisement.application.use_cases.browse_advertisements import (
    BrowseAdvertisements,
)
from rental_marketplace.advertisement.application.use_cases.create_advertisement import (
    CreateAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement import (
    GetAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.set_advertisement_availability import (
    SetAdvertisementAvailability,
)
from rental_marketplace.advertisement.application.use_cases.update_advertisement import (
    UpdateAdvertisement,
)
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import (
    get_advertisement,
    get_browse_advertisements,
    get_create_advertisement,
    get_current_user,
    get_set_advertisement_availability,
    get_update_advertisement,
)
from rental_marketplace.presentation.api.schemas.advertisement import (
    AdvertisementAvailabilityRequest,
    AdvertisementCreateRequest,
    AdvertisementResponse,
    AdvertisementUpdateRequest,
)
from rental_marketplace.shared.domain.value_objects.money import Money

router = APIRouter(prefix="/api/v1/advertisements", tags=["advertisements"])


@router.get("", response_model=list[AdvertisementResponse])
def browse_advertisements(
    use_case: Annotated[BrowseAdvertisements, Depends(get_browse_advertisements)],
    title: str | None = None,
) -> list[AdvertisementResponse]:
    return use_case.execute(title)


@router.get("/{advertisement_id}", response_model=AdvertisementResponse)
def retrieve_advertisement(
    advertisement_id: UUID,
    use_case: Annotated[GetAdvertisement, Depends(get_advertisement)],
) -> AdvertisementResponse:
    try:
        return use_case.execute(advertisement_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found.",
        ) from error


@router.post("", response_model=AdvertisementResponse, status_code=status.HTTP_201_CREATED)
def create_advertisement(
    payload: AdvertisementCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[CreateAdvertisement, Depends(get_create_advertisement)],
) -> AdvertisementResponse:
    try:
        return use_case.execute(
            current_user.id,
            payload.title,
            payload.description,
            Money(payload.daily_price_amount, payload.daily_price_currency),
            payload.max_rental_days,
        )
    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error


@router.patch("/{advertisement_id}", response_model=AdvertisementResponse)
def update_advertisement(
    advertisement_id: UUID,
    payload: AdvertisementUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    get_use_case: Annotated[GetAdvertisement, Depends(get_advertisement)],
    update_use_case: Annotated[UpdateAdvertisement, Depends(get_update_advertisement)],
) -> AdvertisementResponse:
    try:
        current = get_use_case.execute(advertisement_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found.",
        ) from error

    try:
        return update_use_case.execute(
            advertisement_id,
            current_user.id,
            payload.title if payload.title is not None else current.title,
            payload.description
            if payload.description is not None
            else current.description,
            Money(
                payload.daily_price_amount
                if payload.daily_price_amount is not None
                else current.daily_price.amount,
                payload.daily_price_currency or current.daily_price.currency,
            ),
            payload.max_rental_days
            if payload.max_rental_days is not None
            else current.max_rental_days,
        )
    except (TypeError, ValueError) as error:
        if current.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the owner can update this advertisement.",
            ) from error
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found.",
        ) from error


@router.patch(
    "/{advertisement_id}/availability", response_model=AdvertisementResponse
)
def set_advertisement_availability(
    advertisement_id: UUID,
    payload: AdvertisementAvailabilityRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    get_use_case: Annotated[GetAdvertisement, Depends(get_advertisement)],
    use_case: Annotated[
        SetAdvertisementAvailability, Depends(get_set_advertisement_availability)
    ],
) -> AdvertisementResponse:
    try:
        current = get_use_case.execute(advertisement_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found.",
        ) from error

    try:
        return use_case.execute(advertisement_id, current_user.id, payload.available)
    except ValueError as error:
        if current.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the owner can update this advertisement.",
            ) from error
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
