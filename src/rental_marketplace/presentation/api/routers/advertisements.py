from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from rental_marketplace.advertisement.application.use_cases.browse_advertisements import (
    BrowseAdvertisements,
)
from rental_marketplace.advertisement.application.use_cases.create_advertisement import (
    CreateAdvertisement,
)
from rental_marketplace.advertisement.application.dto.advertisement_image_data import ImageUpload
from rental_marketplace.advertisement.application.exceptions import (
    AdvertisementImageLimitExceeded,
    AdvertisementImageNotFound,
    AdvertisementImageTooLarge,
    AdvertisementOwnershipRequired,
    UnsupportedAdvertisementImage,
)
from rental_marketplace.advertisement.application.use_cases.delete_advertisement_image import (
    DeleteAdvertisementImage,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement import (
    GetAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement_images import (
    GetAdvertisementImages,
)
from rental_marketplace.advertisement.application.use_cases.set_advertisement_availability import (
    SetAdvertisementAvailability,
)
from rental_marketplace.advertisement.application.use_cases.update_advertisement import (
    UpdateAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.upload_advertisement_images import (
    MAX_IMAGE_FILE_SIZE_BYTES,
    UploadAdvertisementImages,
)
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import (
    get_advertisement,
    get_advertisement_images,
    get_browse_advertisements,
    get_create_advertisement,
    get_current_user,
    get_delete_advertisement_image,
    get_set_advertisement_availability,
    get_upload_advertisement_images,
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
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
    title: str | None = None,
) -> list[AdvertisementResponse]:
    advertisements = use_case.execute(title)
    images = images_use_case.execute([advertisement.id for advertisement in advertisements])
    return [
        AdvertisementResponse.from_advertisement(advertisement, images.get(advertisement.id))
        for advertisement in advertisements
    ]


@router.get("/{advertisement_id}", response_model=AdvertisementResponse)
def retrieve_advertisement(
    advertisement_id: UUID,
    use_case: Annotated[GetAdvertisement, Depends(get_advertisement)],
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
) -> AdvertisementResponse:
    try:
        advertisement = use_case.execute(advertisement_id)
        images = images_use_case.execute([advertisement_id]).get(advertisement_id)
        return AdvertisementResponse.from_advertisement(advertisement, images)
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
        advertisement = use_case.execute(
            current_user.id,
            payload.title,
            payload.description,
            Money(payload.daily_price_amount, payload.daily_price_currency),
            payload.max_rental_days,
        )
        return AdvertisementResponse.from_advertisement(advertisement)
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
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
) -> AdvertisementResponse:
    try:
        current = get_use_case.execute(advertisement_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found.",
        ) from error

    try:
        advertisement = update_use_case.execute(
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
        images = images_use_case.execute([advertisement_id]).get(advertisement_id)
        return AdvertisementResponse.from_advertisement(advertisement, images)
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
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
) -> AdvertisementResponse:
    try:
        current = get_use_case.execute(advertisement_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found.",
        ) from error

    try:
        advertisement = use_case.execute(advertisement_id, current_user.id, payload.available)
        images = images_use_case.execute([advertisement_id]).get(advertisement_id)
        return AdvertisementResponse.from_advertisement(advertisement, images)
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


@router.post(
    "/{advertisement_id}/images", response_model=AdvertisementResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_advertisement_images(
    advertisement_id: UUID,
    files: Annotated[list[UploadFile], File()],
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[UploadAdvertisementImages, Depends(get_upload_advertisement_images)],
    get_use_case: Annotated[GetAdvertisement, Depends(get_advertisement)],
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
) -> AdvertisementResponse:
    uploads = [
        ImageUpload(await file.read(MAX_IMAGE_FILE_SIZE_BYTES + 1), file.content_type or "")
        for file in files
    ]
    try:
        use_case.execute(advertisement_id, current_user.id, uploads)
        advertisement = get_use_case.execute(advertisement_id)
        images = images_use_case.execute([advertisement_id]).get(advertisement_id)
        return AdvertisementResponse.from_advertisement(advertisement, images)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="Advertisement not found.") from error
    except AdvertisementOwnershipRequired as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except AdvertisementImageTooLarge as error:
        raise HTTPException(status_code=413, detail=str(error)) from error
    except UnsupportedAdvertisementImage as error:
        raise HTTPException(status_code=415, detail=str(error)) from error
    except (AdvertisementImageLimitExceeded, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.delete(
    "/{advertisement_id}/images/{image_id}", response_model=AdvertisementResponse
)
def delete_advertisement_image(
    advertisement_id: UUID,
    image_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[DeleteAdvertisementImage, Depends(get_delete_advertisement_image)],
    get_use_case: Annotated[GetAdvertisement, Depends(get_advertisement)],
    images_use_case: Annotated[GetAdvertisementImages, Depends(get_advertisement_images)],
) -> AdvertisementResponse:
    try:
        use_case.execute(advertisement_id, current_user.id, image_id)
        advertisement = get_use_case.execute(advertisement_id)
        images = images_use_case.execute([advertisement_id]).get(advertisement_id)
        return AdvertisementResponse.from_advertisement(advertisement, images)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="Advertisement not found.") from error
    except AdvertisementImageNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except AdvertisementOwnershipRequired as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
