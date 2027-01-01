import pytest

from rental_marketplace.payment.application.dto.gateway_result import (
    GatewayResultStatus,
    GatewayTimeout,
    PaymentRequestStatus,
)
from rental_marketplace.payment.infrastructure.gateways.fake_gateway import FakeGateway


def test_fake_gateway_request_is_idempotent():
    gateway = FakeGateway()
    first = gateway.request_payment("p1", 100, "IRT", "key-1", "http://callback")
    second = gateway.request_payment("p1", 100, "IRT", "key-1", "http://callback")

    assert first == second
    assert first.status is PaymentRequestStatus.ACCEPTED


def test_request_timeout_can_be_reconciled_by_idempotency_key():
    gateway = FakeGateway()
    gateway.request_timeout = True
    with pytest.raises(GatewayTimeout):
        gateway.request_payment("p2", 100, "IRT", "key-2", "http://callback")

    gateway.request_timeout = False
    result = gateway.get_request_status("key-2")
    assert result.status is PaymentRequestStatus.ACCEPTED
    assert result.authority == "fake-p2"


def test_fake_gateway_verification_results_are_controlled_by_test():
    gateway = FakeGateway()
    gateway.set_result("authority", GatewayResultStatus.SUCCEEDED, 100, "tx-1")

    result = gateway.verify_payment("authority", 100, "IRT")

    assert result.status is GatewayResultStatus.SUCCEEDED
    assert result.transaction_id == "tx-1"
