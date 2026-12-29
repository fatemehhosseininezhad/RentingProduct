from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import (
    get_current_user,
    get_request_rental,
)
from rental_marketplace.presentation.api.schemas.rental import RentalRequest, RentalResponse
from rental_marketplace.rental.application.dto.request_rental_dto import RequestRentalDTO
from rental_marketplace.rental.application.exceptions import (
    AdvertisementNotFound,
    AdvertisementUnavailable,
    RentalPeriodExceedsMaximum,
    ReservationConflict,
)
from rental_marketplace.rental.application.use_cases.request_rental import RequestRental
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod

router = APIRouter(prefix="/api/v1/rentals", tags=["rentals"])


@router.post("", response_model=RentalResponse, status_code=status.HTTP_201_CREATED)
def request_rental(
    payload: RentalRequest,
    current_user: Annotated[User, Depends(get_current_user)],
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
