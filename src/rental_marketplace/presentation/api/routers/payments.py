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
from rental_marketplace.payment.application.use_cases.create_payment import CreatePayment
from rental_marketplace.payment.application.use_cases.get_payment import GetPayment
from rental_marketplace.payment.application.use_cases.get_user_payments import GetUserPayments
from rental_marketplace.presentation.api.dependencies import (
    get_create_payment,
    get_current_user,
    get_payment,
    get_user_payments,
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
    use_case: Annotated[CreatePayment, Depends(get_create_payment)],
) -> PaymentResponse:
    try:
        payment = use_case.execute(payload.rental_id, current_user.id)
    except RentalNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PaymentNotAuthorized as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except (PaymentAlreadyExists, RentalNotPayable, ValueError) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except TypeError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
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
