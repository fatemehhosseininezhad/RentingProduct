from rental_marketplace.payment.application.dto.gateway_result import PaymentRequestStatus
from rental_marketplace.payment.application.use_cases.verify_payment import VerifyPayment
from rental_marketplace.payment.application.ports.payment_repository import PaymentRepository


class ReconcilePayments:
    def __init__(self, repository: PaymentRepository, verification: VerifyPayment):
        self.repository = repository
        self.verification = verification

    def execute(self, limit: int = 100) -> int:
        count = 0
        payments = self.repository.get_unknown(limit)
        self.repository.commit()
        for payment in payments:
            if payment.gateway_authority is None:
                request = self.verification.gateway.get_request_status(payment.idempotency_key)
                if request.status is PaymentRequestStatus.ACCEPTED and request.authority:
                    payment.mark_processing(self.verification.gateway.name, request.authority)
                    self.repository.update(payment)
                    self.repository.commit()
                    count += 1
                    continue
                else:
                    continue
            if payment is None:
                continue
            previous_status = payment.status
            result = self.verification.reconcile_one(payment)
            if result.status is not previous_status and result.status.value != "unknown":
                count += 1
        return count
