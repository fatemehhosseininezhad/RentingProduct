from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from rental_marketplace.composition_root import Application, application_scope
from rental_marketplace.advertisement.application.use_cases.browse_advertisements import (
    BrowseAdvertisements,
)
from rental_marketplace.advertisement.application.use_cases.delete_advertisement_image import (
    DeleteAdvertisementImage,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement import (
    GetAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.get_advertisement_image import (
    GetAdvertisementImage,
)
from rental_marketplace.advertisement.application.use_cases.create_advertisement import (
    CreateAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.update_advertisement import (
    UpdateAdvertisement,
)
from rental_marketplace.advertisement.application.use_cases.set_advertisement_availability import (
    SetAdvertisementAvailability,
)
from rental_marketplace.advertisement.application.use_cases.get_user_advertisements import (
    GetUserAdvertisements,
)
from rental_marketplace.advertisement.application.use_cases.upload_advertisement_images import (
    UploadAdvertisementImages,
)
from rental_marketplace.identity.application.use_cases.register_user import RegisterUser
from rental_marketplace.identity.application.use_cases.login_user import LoginUser
from rental_marketplace.identity.application.use_cases.authenticate_user import AuthenticateUser
from rental_marketplace.identity.application.exceptions import InvalidAccessToken
from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.rental.application.use_cases.request_rental import RequestRental
from rental_marketplace.rental.application.use_cases.get_rental import GetRental
from rental_marketplace.rental.application.use_cases.get_user_rentals import GetUserRentals
from rental_marketplace.rental.application.use_cases.confirm_receipt import ConfirmReceipt
from rental_marketplace.rental.application.use_cases.mark_delivery_failed import MarkDeliveryFailed
from rental_marketplace.rental.application.use_cases.request_return import RequestReturn
from rental_marketplace.rental.application.use_cases.confirm_return import ConfirmReturn
from rental_marketplace.payment.application.use_cases.get_payment import GetPayment
from rental_marketplace.payment.application.use_cases.get_user_payments import GetUserPayments
from rental_marketplace.payout.application.use_cases.get_payout import GetPayout
from rental_marketplace.payout.application.use_cases.get_user_payouts import GetUserPayouts
from rental_marketplace.payment.application.use_cases.initiate_payment import InitiatePayment
from rental_marketplace.payment.application.use_cases.verify_payment import VerifyPayment
from rental_marketplace.refund.application.use_cases.get_refund import GetRefund
from rental_marketplace.refund.application.use_cases.get_user_refunds import GetUserRefunds

bearer_scheme = HTTPBearer(auto_error=False)


def get_application() -> Iterator[Application]:
    with application_scope() as application:
        yield application

def get_rental_application() -> Iterator[Application]:
    with application_scope(sqlite_begin_mode="IMMEDIATE") as application:
        yield application

def get_authenticate_user_for_rental(
    application: Annotated[
        Application,
        Depends(get_rental_application),
    ],
) -> AuthenticateUser:
    return application.authenticate_user


def get_current_user_for_rental(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    use_case: Annotated[
        AuthenticateUser,
        Depends(get_authenticate_user_for_rental),
    ],
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return use_case.execute(credentials.credentials)
    except InvalidAccessToken as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

def get_register_user(
    application: Annotated[Application, Depends(get_application)],
) -> RegisterUser:
    return application.register_user


def get_browse_advertisements(
    application: Annotated[Application, Depends(get_application)],
) -> BrowseAdvertisements:
    return application.browse_advertisements


def get_advertisement(
    application: Annotated[Application, Depends(get_application)],
) -> GetAdvertisement:
    return application.get_advertisement


def get_advertisement_image(
    application: Annotated[Application, Depends(get_application)],
) -> GetAdvertisementImage:
    return application.get_advertisement_image


def get_upload_advertisement_images(
    application: Annotated[Application, Depends(get_application)],
) -> UploadAdvertisementImages:
    return application.upload_advertisement_images


def get_delete_advertisement_image(
    application: Annotated[Application, Depends(get_application)],
) -> DeleteAdvertisementImage:
    return application.delete_advertisement_image


def get_user_advertisements(
    application: Annotated[Application, Depends(get_application)],
) -> GetUserAdvertisements:
    return application.get_user_advertisements


def get_create_advertisement(
    application: Annotated[Application, Depends(get_application)],
) -> CreateAdvertisement:
    return application.create_advertisement


def get_update_advertisement(
    application: Annotated[Application, Depends(get_application)],
) -> UpdateAdvertisement:
    return application.update_advertisement


def get_set_advertisement_availability(
    application: Annotated[Application, Depends(get_application)],
) -> SetAdvertisementAvailability:
    return application.set_advertisement_availability


def get_request_rental(
    application: Annotated[Application, Depends(get_rental_application)],
) -> RequestRental:
    return application.request_rental


def get_rental(
    application: Annotated[Application, Depends(get_application)],
) -> GetRental:
    return application.get_rental


def get_user_rentals(
    application: Annotated[Application, Depends(get_application)],
) -> GetUserRentals:
    return application.get_user_rentals


def get_confirm_receipt(
    application: Annotated[Application, Depends(get_application)],
) -> ConfirmReceipt:
    return application.confirm_receipt


def get_mark_delivery_failed(
    application: Annotated[Application, Depends(get_application)],
) -> MarkDeliveryFailed:
    return application.mark_delivery_failed


def get_request_return(
    application: Annotated[Application, Depends(get_application)],
) -> RequestReturn:
    return application.request_return


def get_confirm_return(
    application: Annotated[Application, Depends(get_application)],
) -> ConfirmReturn:
    return application.confirm_return


def get_create_payment(
    application: Annotated[Application, Depends(get_application)],
) -> InitiatePayment:
    return application.initiate_payment


def get_payment(
    application: Annotated[Application, Depends(get_application)],
) -> GetPayment:
    return application.get_payment


def get_user_payments(
    application: Annotated[Application, Depends(get_application)],
) -> GetUserPayments:
    return application.get_user_payments


def get_payout(
    application: Annotated[Application, Depends(get_application)],
) -> GetPayout:
    return application.get_payout


def get_user_payouts(
    application: Annotated[Application, Depends(get_application)],
) -> GetUserPayouts:
    return application.get_user_payouts


def get_verify_payment(
    application: Annotated[Application, Depends(get_application)],
) -> VerifyPayment:
    return application.verify_payment


def get_refund(
    application: Annotated[Application, Depends(get_application)],
) -> GetRefund:
    return application.get_refund


def get_user_refunds(
    application: Annotated[Application, Depends(get_application)],
) -> GetUserRefunds:
    return application.get_user_refunds


def get_login_user(
    application: Annotated[Application, Depends(get_application)],
) -> LoginUser:
    return application.login_user


def get_authenticate_user(
    application: Annotated[Application, Depends(get_application)],
) -> AuthenticateUser:
    return application.authenticate_user


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    use_case: Annotated[AuthenticateUser, Depends(get_authenticate_user)],
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return use_case.execute(credentials.credentials)
    except InvalidAccessToken as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
