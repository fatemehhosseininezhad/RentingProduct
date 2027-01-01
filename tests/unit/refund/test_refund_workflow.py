from uuid import uuid4

import pytest

from rental_marketplace.payment.application.dto.gateway_result import GatewayTimeout
from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.refund.application.dto.refund_gateway_result import RefundGatewayStatus
from rental_marketplace.refund.application.use_cases.create_refund import CreateRefund
from rental_marketplace.refund.application.use_cases.process_refund import ProcessRefund
from rental_marketplace.refund.application.use_cases.reconcile_refunds import ReconcileRefunds
from rental_marketplace.refund.domain.aggregates.refund import Refund
from rental_marketplace.refund.domain.enums.refund_status import RefundStatus
from rental_marketplace.refund.infrastructure.fake_refund_gateway import FakeRefundGateway
from rental_marketplace.shared.domain.value_objects.money import Money


class PaymentRepositoryFake:
    def __init__(self, payment):
        self.payment = payment

    def get_by_id(self, payment_id):
        return self.payment if payment_id == self.payment.id else None


class RefundRepositoryFake:
    def __init__(self):
        self.refunds = {}

    def add(self, refund):
        self.refunds[refund.payment_id] = refund
        return refund

    def get_by_payment_id(self, payment_id):
        return self.refunds.get(payment_id)

    def get_by_id(self, refund_id):
        return next((item for item in self.refunds.values() if item.id == refund_id), None)

    def get_unknown(self, limit=100):
        return [item for item in self.refunds.values() if item.status is RefundStatus.UNKNOWN][:limit]

    def update(self, refund):
        self.refunds[refund.payment_id] = refund

    def commit(self):
        pass


def successful_payment():
    payment = Payment(uuid4(), uuid4(), Money(500, "IRT"))
    payment.mark_processing("fake", f"authority-{payment.id}")
    payment.mark_succeeded(f"tx-{payment.id}")
    return payment


def test_refund_is_full_payment_and_duplicate_request_returns_same_refund():
    payment = successful_payment()
    payments = PaymentRepositoryFake(payment)
    refunds = RefundRepositoryFake()
    create = CreateRefund(payments, refunds)

    first = create.execute(payment.id, "delivery-failed")
    second = create.execute(payment.id, "delivery-failed")

    assert first is second
    assert first.amount == payment.amount


def test_refund_requires_successful_original_payment():
    payment = Payment(uuid4(), uuid4(), Money(500, "IRT"))
    with pytest.raises(ValueError, match="successful payment"):
        CreateRefund(PaymentRepositoryFake(payment), RefundRepositoryFake()).execute(
            payment.id, "delivery-failed"
        )


def test_refund_timeout_stays_unknown_then_reconciles_without_duplicate_request():
    payment = successful_payment()
    payments = PaymentRepositoryFake(payment)
    refunds = RefundRepositoryFake()
    refund = Refund(payment.id, payment.amount, "delivery-failed")
    refunds.add(refund)
    gateway = FakeRefundGateway()
    gateway.timeout = True
    process = ProcessRefund(refunds, payments, gateway)

    result = process.execute(refund.id)
    assert result.status is RefundStatus.UNKNOWN

    gateway.timeout = False
    reconciled = ReconcileRefunds(refunds, gateway).execute()
    assert reconciled == 1
    assert refunds.get_by_id(refund.id).status is RefundStatus.SUCCEEDED


def test_refund_failure_is_not_reported_as_success():
    payment = successful_payment()
    payments = PaymentRepositoryFake(payment)
    refunds = RefundRepositoryFake()
    refund = Refund(payment.id, payment.amount, "delivery-failed")
    refunds.add(refund)
    gateway = FakeRefundGateway()
    gateway.outcome = RefundGatewayStatus.FAILED

    result = ProcessRefund(refunds, payments, gateway).execute(refund.id)

    assert result.status is RefundStatus.FAILED
