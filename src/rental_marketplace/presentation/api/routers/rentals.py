from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import (
    get_current_user,
    get_confirm_receipt,
    get_confirm_return,
    get_rental,
    get_mark_delivery_failed,
    get_request_return as get_request_return_use_case,
    get_request_rental,
    get_user_rentals, get_current_user_for_rental,
)
from rental_marketplace.presentation.api.schemas.rental import RentalRequest, RentalResponse
from rental_marketplace.rental.application.dto.request_rental_dto import RequestRentalDTO
from rental_marketplace.rental.application.exceptions import (
    AdvertisementNotFound,
    AdvertisementUnavailable,
    RentalPeriodExceedsMaximum,
    ReservationConflict,
)
from rental_marketplace.rental.application.use_cases.get_rental import GetRental
from rental_marketplace.rental.application.use_cases.get_user_rentals import GetUserRentals
from rental_marketplace.rental.application.use_cases.confirm_receipt import ConfirmReceipt
from rental_marketplace.rental.application.use_cases.mark_delivery_failed import MarkDeliveryFailed
from rental_marketplace.rental.application.use_cases.request_return import RequestReturn
from rental_marketplace.rental.application.use_cases.confirm_return import ConfirmReturn
from rental_marketplace.rental.application.use_cases.request_rental import RequestRental
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod

router = APIRouter(prefix="/api/v1/rentals", tags=["rentals"])


@router.post("", response_model=RentalResponse, status_code=status.HTTP_201_CREATED)
def request_rental(
    payload: RentalRequest,
    current_user: Annotated[User, Depends(get_current_user_for_rental)],
    use_case: Annotated[RequestRental, Depends(get_request_rental)],
) -> RentalResponse:
    try:
        rental = use_case.execute(
            RequestRentalDTO(
                advertisement_id=payload.advertisement_id,
                renter_id=current_user.id,
                period=RentalPeriod(payload.start_date, payload.end_date),
                pickup_address=Address(**payload.pickup_address.model_dump()),
                return_address=Address(**payload.return_address.model_dump()),
            )
        )
    except AdvertisementNotFound as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except (AdvertisementUnavailable, ReservationConflict) as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except RentalPeriodExceedsMaximum as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error
    except (TypeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    return RentalResponse.from_rental(rental)


@router.get("/me", response_model=list[RentalResponse])
def get_my_rentals(
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetUserRentals, Depends(get_user_rentals)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[RentalResponse]:
    return [
        RentalResponse.from_rental(rental)
        for rental in use_case.execute(current_user.id, limit, offset)
    ]


def _get_authorized_rental(
    rental_id: UUID, current_user: User, use_case: GetRental
):
    try:
        rental = use_case.execute(rental_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="Rental not found.") from error
    if current_user.id not in (rental.renter_id, rental.owner_id):
        raise HTTPException(status_code=403, detail="Rental access is not allowed.")
    return rental


@router.get("/{rental_id}", response_model=RentalResponse)
def retrieve_rental(
    rental_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetRental, Depends(get_rental)],
) -> RentalResponse:
    return RentalResponse.from_rental(
        _get_authorized_rental(rental_id, current_user, use_case)
    )


@router.post("/{rental_id}/confirm-receipt", response_model=RentalResponse)
def confirm_receipt(
    rental_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    get_use_case: Annotated[GetRental, Depends(get_rental)],
    use_case: Annotated[ConfirmReceipt, Depends(get_confirm_receipt)],
) -> RentalResponse:
    rental = _get_authorized_rental(rental_id, current_user, get_use_case)
    if current_user.id != rental.renter_id:
        raise HTTPException(status_code=403, detail="Only the renter can confirm receipt.")
    try:
        result = use_case.execute(rental_id, current_user.id)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return RentalResponse.from_rental(result)


@router.post("/{rental_id}/delivery-failed", response_model=RentalResponse)
def mark_delivery_failed(
    rental_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    get_use_case: Annotated[GetRental, Depends(get_rental)],
    use_case: Annotated[MarkDeliveryFailed, Depends(get_mark_delivery_failed)],
) -> RentalResponse:
    rental = _get_authorized_rental(rental_id, current_user, get_use_case)
    if current_user.id != rental.renter_id:
        raise HTTPException(status_code=403, detail="Only the renter can report delivery failure.")
    try:
        result = use_case.execute(rental_id, current_user.id)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return RentalResponse.from_rental(result)


@router.post("/{rental_id}/request-return", response_model=RentalResponse)
def request_return(
    rental_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    get_use_case: Annotated[GetRental, Depends(get_rental)],
    use_case: Annotated[RequestReturn, Depends(get_request_return_use_case)],
) -> RentalResponse:
    rental = _get_authorized_rental(rental_id, current_user, get_use_case)
    if current_user.id != rental.renter_id:
        raise HTTPException(status_code=403, detail="Only the renter can request return.")
    try:
        result = use_case.execute(rental_id, current_user.id)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return RentalResponse.from_rental(result)


@router.post("/{rental_id}/confirm-return", response_model=RentalResponse)
def confirm_return(
    rental_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    get_use_case: Annotated[GetRental, Depends(get_rental)],
    use_case: Annotated[ConfirmReturn, Depends(get_confirm_return)],
) -> RentalResponse:
    rental = _get_authorized_rental(rental_id, current_user, get_use_case)
    if current_user.id != rental.owner_id:
        raise HTTPException(status_code=403, detail="Only the owner can confirm return.")
    try:
        result = use_case.execute(rental_id, current_user.id)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return RentalResponse.from_rental(result)
