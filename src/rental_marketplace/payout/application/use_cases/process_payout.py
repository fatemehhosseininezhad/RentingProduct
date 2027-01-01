from uuid import UUID

from rental_marketplace.payout.application.ports.bank_transfer import BankTransfer
from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository
from rental_marketplace.payout.domain.aggregates.payout import Payout
from rental_marketplace.payout.application.dto.transfer_result import TransferStatus


class ProcessPayout:
    def __init__(self, repository: PayoutRepository, bank_transfer: BankTransfer):
        self.repository = repository
        self.bank_transfer = bank_transfer

    def execute(self, payout_id: UUID) -> Payout:
        if not isinstance(payout_id, UUID):
            raise TypeError("Payout ID must be a UUID.")
        payout = self.repository.claim_for_processing(payout_id)
        if payout is None:
            existing = self.repository.get_by_id(payout_id)
            if existing is None:
                raise ValueError("Payout not found.")
            return existing
        self.repository.commit()
        try:
            result = self.bank_transfer.transfer(
                payout.id, payout.recipient_iban, payout.amount
            )
            if result.status is TransferStatus.SUCCEEDED and result.transaction_id:
                payout.mark_as_completed(result.transaction_id)
            elif result.status is TransferStatus.FAILED:
                payout.mark_as_failed()
            else:
                payout.mark_unknown()
        except Exception:
            payout.mark_unknown()
            self.repository.update(payout)
            self.repository.commit()
            return payout
        self.repository.update(payout)
        self.repository.commit()
        return payout
