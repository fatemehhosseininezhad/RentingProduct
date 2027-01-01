from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.payment.application.exceptions import (
    PaymentAlreadyExists,
    PaymentNotAuthorized,
    PaymentNotFound,
    PaymentOwnershipRequired,
    RentalNotFound,
    RentalNotPayable,
)
from rental_marketplace.payment.application.use_cases.initiate_payment import InitiatePayment
from rental_marketplace.payment.application.use_cases.get_payment import GetPayment
from rental_marketplace.payment.application.use_cases.get_user_payments import GetUserPayments
from rental_marketplace.payment.application.use_cases.verify_payment import (
    PaymentVerificationMismatch,
    VerifyPayment,
)
from rental_marketplace.presentation.api.dependencies import (
    get_create_payment,
    get_current_user,
    get_payment,
    get_user_payments,
    get_verify_payment,
)
from rental_marketplace.presentation.api.schemas.payment import (
    PaymentCreateRequest,
    PaymentResponse,
)

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])


@router.post("", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: PaymentCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[InitiatePayment, Depends(get_create_payment)],
) -> PaymentResponse:
    try:
        initiation = use_case.execute(payload.rental_id, current_user.id)
    except RentalNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PaymentNotAuthorized as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except (PaymentAlreadyExists, RentalNotPayable, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except TypeError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return PaymentResponse.from_payment(initiation.payment, initiation.redirect_url)


@router.get("/callback", response_model=PaymentResponse)
def payment_callback(
    use_case: Annotated[VerifyPayment, Depends(get_verify_payment)],
    authority: str | None = Query(default=None),
    zarinpal_authority: str | None = Query(default=None, alias="Authority"),
    status_value: str | None = Query(default=None, alias="Status"),
) -> PaymentResponse:
    authority = authority or zarinpal_authority
    if not authority:
        raise HTTPException(status_code=422, detail="Payment authority is required.")
    try:
        payment = use_case.execute(authority)
    except PaymentNotFound as error:
        raise HTTPException(status_code=404, detail="Payment not found.") from error
    except PaymentVerificationMismatch as error:
        raise HTTPException(status_code=409, detail="Gateway verification did not match payment.") from error
    return PaymentResponse.from_payment(payment)


@router.get("/me", response_model=list[PaymentResponse])
def get_my_payments(
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetUserPayments, Depends(get_user_payments)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[PaymentResponse]:
    return [
        PaymentResponse.from_payment(payment)
        for payment in use_case.execute(current_user.id, limit, offset)
    ]


@router.get("/{payment_id}", response_model=PaymentResponse)
def retrieve_payment(
    payment_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetPayment, Depends(get_payment)],
) -> PaymentResponse:
    try:
        payment = use_case.execute(payment_id, current_user.id)
    except PaymentNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PaymentOwnershipRequired as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    return PaymentResponse.from_payment(payment)
