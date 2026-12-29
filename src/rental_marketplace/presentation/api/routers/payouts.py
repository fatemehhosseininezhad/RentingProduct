from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.payout.application.exceptions import (
    PayoutNotFound,
    PayoutOwnershipRequired,
)
from rental_marketplace.payout.application.use_cases.get_payout import GetPayout
from rental_marketplace.payout.application.use_cases.get_user_payouts import GetUserPayouts
from rental_marketplace.presentation.api.dependencies import (
    get_current_user,
    get_payout,
    get_user_payouts,
)
from rental_marketplace.presentation.api.schemas.payout import PayoutResponse

router = APIRouter(prefix="/api/v1/payouts", tags=["payouts"])


@router.get("/me", response_model=list[PayoutResponse])
def get_my_payouts(
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetUserPayouts, Depends(get_user_payouts)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[PayoutResponse]:
    return [
        PayoutResponse.from_payout(payout)
        for payout in use_case.execute(current_user.id, limit, offset)
    ]


@router.get("/{payout_id}", response_model=PayoutResponse)
def retrieve_payout(
    payout_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    use_case: Annotated[GetPayout, Depends(get_payout)],
) -> PayoutResponse:
    try:
        payout = use_case.execute(payout_id, current_user.id)
    except PayoutNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PayoutOwnershipRequired as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    return PayoutResponse.from_payout(payout)
