from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from rental_marketplace.advertisement.application.use_cases.browse_advertisements import (
    BrowseAdvertisements,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement import (
    GetAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.create_advertisement import (
CreateAdvertisement,
)
from rental_marketplace.presentation.api.dependencies import (
    get_advertisement,
    get_browse_advertisements,
)
from rental_marketplace.presentation.api.schemas.advertisement import (
    AdvertisementResponse,
)

router = APIRouter(prefix="/api/v1/advertisements", tags=["advertisements"])


@router.get("", response_model=list[AdvertisementResponse])
def browse_advertisements(
    use_case: Annotated[BrowseAdvertisements, Depends(get_browse_advertisements)],
) -> list[AdvertisementResponse]:
    return use_case.execute()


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

