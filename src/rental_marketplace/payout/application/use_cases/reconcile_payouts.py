from rental_marketplace.payout.application.dto.transfer_result import TransferStatus, TransferTimeout
from rental_marketplace.payout.application.ports.bank_transfer import BankTransfer
from rental_marketplace.payout.application.ports.payout_repository import PayoutRepository


class ReconcilePayouts:
    def __init__(self, repository: PayoutRepository, bank_transfer: BankTransfer):
        self.repository = repository
        self.bank_transfer = bank_transfer

    def execute(self, limit: int = 100) -> int:
        reconciled = 0
        unresolved = self.repository.get_unknown(limit)
        self.repository.commit()
        for payout in unresolved:
            try:
                result = self.bank_transfer.get_status(payout.id)
            except TransferTimeout:
                continue
            if result.status is TransferStatus.SUCCEEDED and result.transaction_id:
                payout.mark_as_completed(result.transaction_id)
            elif result.status is TransferStatus.FAILED:
                payout.mark_as_failed()
            else:
                continue
            self.repository.update(payout)
            reconciled += 1
        self.repository.commit()
        return reconciled
