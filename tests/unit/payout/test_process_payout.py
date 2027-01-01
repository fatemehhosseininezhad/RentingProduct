from uuid import uuid4

import pytest

from rental_marketplace.payout.application.use_cases.process_payout import ProcessPayout
from rental_marketplace.payout.application.dto.transfer_result import TransferResult, TransferStatus
from rental_marketplace.payout.application.use_cases.reconcile_payouts import ReconcilePayouts
from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.domain.enums.payout_purpose import PayoutPurpose
from rental_marketplace.payout.domain.enums.payout_status import PayoutStatus
from rental_marketplace.payout.infrastructure.bank_transfer.in_memory_bank_transfer import InMemoryBankTransfer
from rental_marketplace.shared.domain.value_objects.iban import IBAN
from rental_marketplace.shared.domain.value_objects.money import Money


class PayoutRepositoryFake:
    def __init__(self, payout):
        self.payout = payout
        self.updates = []

    def claim_for_processing(self, payout_id):
        if payout_id != self.payout.id:
            return None
        try:
            self.payout.start_processing()
        except ValueError:
            return None
        return self.payout

    def get_by_id(self, payout_id):
        return self.payout if payout_id == self.payout.id else None

    def update(self, payout):
        self.updates.append(payout.status)

    def commit(self):
        pass

    def get_unknown(self, limit=100):
        return [self.payout] if self.payout.status is PayoutStatus.UNKNOWN else []


def make_payout():
    return Payout(
        uuid4(),
        uuid4(),
        IBAN("IR840629600000001003242000"),
        Money(600, "IRT"),
        PayoutPurpose.OWNER_SETTLEMENT,
    )


def test_process_payout_completes_and_records_transaction():
    payout = make_payout()
    repository = PayoutRepositoryFake(payout)
    process = ProcessPayout(repository, InMemoryBankTransfer())

    result = process.execute(payout.id)

    assert result.status is PayoutStatus.COMPLETED
    assert result.attempt_count == 1
    assert result.transaction_id is not None
    assert repository.updates == [PayoutStatus.COMPLETED]


def test_process_payout_marks_failure_and_allows_retry():
    payout = make_payout()
    repository = PayoutRepositoryFake(payout)

    class FailsOnce:
        def __init__(self):
            self.fail = True

        def transfer(self, idempotency_key, recipient_iban, amount):
            if self.fail:
                self.fail = False
                return TransferResult(TransferStatus.FAILED)
            return TransferResult(TransferStatus.SUCCEEDED, "transfer-2")

    bank = FailsOnce()
    process = ProcessPayout(repository, bank)

    failed = process.execute(payout.id)
    assert failed.status is PayoutStatus.FAILED
    assert payout.status is PayoutStatus.FAILED

    result = process.execute(payout.id)

    assert result.status is PayoutStatus.COMPLETED
    assert result.attempt_count == 2
    assert result.transaction_id == "transfer-2"


def test_in_memory_bank_transfer_is_idempotent():
    bank = InMemoryBankTransfer()
    payout_id = uuid4()
    iban = IBAN("IR840629600000001003242000")
    amount = Money(600, "IRT")

    first = bank.transfer(payout_id, iban, amount)
    second = bank.transfer(payout_id, iban, amount)

    assert second == first


def test_timed_out_payout_stays_unknown_until_reconciliation():
    payout = make_payout()
    repository = PayoutRepositoryFake(payout)
    bank = InMemoryBankTransfer()
    bank.timeout = True

    result = ProcessPayout(repository, bank).execute(payout.id)

    assert result.status is PayoutStatus.UNKNOWN
    bank.timeout = False
    assert ReconcilePayouts(repository, bank).execute() == 1
    assert payout.status is PayoutStatus.COMPLETED
