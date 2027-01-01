from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from rental_marketplace.identity.domain.aggregates.user import User
from rental_marketplace.payment.application.dto.gateway_result import GatewayResultStatus
from rental_marketplace.payment.application.exceptions import (
    PaymentAlreadyExists,
    PaymentNotAuthorized,
    PaymentNotFound,
    PaymentOwnershipRequired,
    RentalNotFound,
    RentalNotPayable,
)
from rental_marketplace.payment.application.use_cases.verify_payment import PaymentVerificationMismatch
from rental_marketplace.payment.infrastructure.gateways.fake_gateway import FakeGateway
from rental_marketplace.payout.application.dto.transfer_result import TransferStatus
from rental_marketplace.payout.infrastructure.bank_transfer.fake_bank_transfer import FakeBankTransfer
from rental_marketplace.presentation.api.dependencies import (
    get_application,
    get_current_user,
    get_payment,
    get_payout,
    get_refund,
)
from rental_marketplace.presentation.api.schemas.demo import (
    DemoOutcomeRequest,
    DemoPaymentRequest,
    DemoTransferOutcomeRequest,
)
from rental_marketplace.presentation.api.schemas.payment import PaymentResponse
from rental_marketplace.presentation.api.schemas.payout import PayoutResponse
from rental_marketplace.presentation.api.schemas.refund import RefundResponse
from rental_marketplace.composition_root import Application
from rental_marketplace.payment.application.use_cases.get_payment import GetPayment
from rental_marketplace.payout.application.use_cases.get_payout import GetPayout
from rental_marketplace.refund.application.use_cases.get_refund import GetRefund

router = APIRouter(prefix="/api/v1/demo", tags=["demo only"])


@router.post("/payments/request-timeout", response_model=PaymentResponse)
def simulate_payment_request_timeout(
    payload: DemoPaymentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    application: Annotated[Application, Depends(get_application)],
) -> PaymentResponse:
    gateway = application.payment_gateway
    if not isinstance(gateway, FakeGateway):
        raise HTTPException(status_code=404, detail="Demo gateway is disabled.")
    gateway.request_timeout = True
    try:
        initiation = application.initiate_payment.execute(
            payload.rental_id, current_user.id
        )
    except RentalNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PaymentNotAuthorized as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except (PaymentAlreadyExists, RentalNotPayable) as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    finally:
        gateway.request_timeout = False
    return PaymentResponse.from_payment(initiation.payment, initiation.redirect_url)


@router.post("/payments/{payment_id}/simulate", response_model=PaymentResponse)
def simulate_payment_callback(
    payment_id: UUID,
    payload: DemoOutcomeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    application: Annotated[Application, Depends(get_application)],
    get_payment_use_case: Annotated[GetPayment, Depends(get_payment)],
) -> PaymentResponse:
    gateway = application.payment_gateway
    if not isinstance(gateway, FakeGateway):
        raise HTTPException(status_code=404, detail="Demo gateway is disabled.")
    try:
        payment = get_payment_use_case.execute(payment_id, current_user.id)
    except PaymentNotFound as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PaymentOwnershipRequired as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    if payment.gateway_authority is None:
        raise HTTPException(status_code=409, detail="Payment has no gateway authority.")
    outcome = payload.outcome
    if outcome == "timeout":
        gateway.verification_timeout = True
        try:
            result = application.verify_payment.execute(payment.gateway_authority)
        finally:
            gateway.verification_timeout = False
        return PaymentResponse.from_payment(result)
    gateway.set_result(
        payment.gateway_authority,
        GatewayResultStatus.FAILED if outcome == "failure" else
        GatewayResultStatus.UNKNOWN if outcome == "unknown" else
        GatewayResultStatus.SUCCEEDED,
        payment.amount.amount + 1 if outcome == "wrong_amount" else payment.amount.amount,
        f"demo-transaction-{payment.id}",
    )
    try:
        result = application.verify_payment.execute(payment.gateway_authority)
        if outcome == "duplicate_callback":
            result = application.verify_payment.execute(payment.gateway_authority)
    except PaymentVerificationMismatch as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return PaymentResponse.from_payment(result)


@router.post("/refunds/{refund_id}/process", response_model=RefundResponse)
def process_demo_refund(
    refund_id: UUID,
    payload: DemoTransferOutcomeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    application: Annotated[Application, Depends(get_application)],
    use_case: Annotated[GetRefund, Depends(get_refund)],
) -> RefundResponse:
    try:
        refund = use_case.execute(refund_id, current_user.id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    gateway = application.refund_gateway
    if gateway is None or application.process_refund is None:
        raise HTTPException(status_code=503, detail="Automatic refunds are unavailable for configured gateway.")
    gateway.outcome = {
        "success": "succeeded", "failure": "failed", "timeout": "succeeded"
    }[payload.outcome]
    from rental_marketplace.refund.application.dto.refund_gateway_result import RefundGatewayStatus
    gateway.outcome = RefundGatewayStatus(gateway.outcome)
    gateway.timeout = payload.outcome == "timeout"
    try:
        result = application.process_refund.execute(refund.id)
    finally:
        gateway.timeout = False
    return RefundResponse.from_refund(result)


@router.post("/payouts/{payout_id}/process", response_model=PayoutResponse)
def process_demo_payout(
    payout_id: UUID,
    payload: DemoTransferOutcomeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    application: Annotated[Application, Depends(get_application)],
    use_case: Annotated[GetPayout, Depends(get_payout)],
) -> PayoutResponse:
    try:
        payout = use_case.execute(payout_id, current_user.id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    bank = application.process_payout.bank_transfer
    if not isinstance(bank, FakeBankTransfer):
        raise HTTPException(status_code=404, detail="Demo bank transfer is disabled.")
    bank.outcome = {
        "success": TransferStatus.SUCCEEDED,
        "failure": TransferStatus.FAILED,
        "timeout": TransferStatus.SUCCEEDED,
    }[payload.outcome]
    bank.timeout = payload.outcome == "timeout"
    try:
        result = application.process_payout.execute(payout.id)
    finally:
        bank.timeout = False
    return PayoutResponse.from_payout(result)


@router.post("/reconcile")
def reconcile_demo_financial_operations(
    application: Annotated[Application, Depends(get_application)],
) -> dict[str, int]:
    payments = application.reconcile_payments.execute()
    refunds = application.reconcile_refunds.execute() if application.reconcile_refunds else 0
    payouts = application.reconcile_payouts.execute()
    events = application.outbox_processor.process_pending()
    return {"payments": payments, "refunds": refunds, "payouts": payouts, "outbox_events": events}
