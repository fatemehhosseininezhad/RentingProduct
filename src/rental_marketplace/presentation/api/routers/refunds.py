from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.presentation.api.dependencies import (
    get_current_user,
    get_refund,
    get_user_refunds,
)
from rental_marketplace.presentation.api.schemas.refund import RefundResponse
from rental_marketplace.refund.application.use_cases.get_refund import GetRefund
from rental_marketplace.refund.application.use_cases.get_user_refunds import GetUserRefunds

router = APIRouter(prefix="/api/v1/refunds", tags=["refunds"])


@router.get("/me", response_model=list[RefundResponse])
def get_my_refunds(
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetUserRefunds, Depends(get_user_refunds)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[RefundResponse]:
    return [
        RefundResponse.from_refund(refund)
        for refund in use_case.execute(current_user.id, limit, offset)
    ]


@router.get("/{refund_id}", response_model=RefundResponse)
def retrieve_refund(
    refund_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetRefund, Depends(get_refund)],
) -> RefundResponse:
    try:
        refund = use_case.execute(refund_id, current_user.id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="Refund not found.") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="Refund access is not allowed.") from error
    return RefundResponse.from_refund(refund)
