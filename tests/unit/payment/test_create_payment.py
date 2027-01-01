from uuid import uuid4

import pytest

from rental_marketplace.payment.application.dto.rental_data import RentalData
from rental_marketplace.payment.application.use_cases.create_payment import CreatePayment
from rental_marketplace.payment.domain.aggregates.payment import Payment
from rental_marketplace.payment.domain.enums.payment_status import PaymentStatus
from rental_marketplace.shared.domain.value_objects.money import Money


class RentalReaderFake:
    def __init__(self, rental):
        self.rental = rental
        self.requested_id = None

    def get_by_id(self, rental_id):
        self.requested_id = rental_id
        return self.rental


class PaymentRepositoryFake:
    def __init__(self, existing=None):
        self.existing = existing
        self.added = []
        self.requested_rental_id = None

    def get_by_rental_id(self, rental_id):
        self.requested_rental_id = rental_id
        return self.existing

    def add(self, payment):
        self.added.append(payment)


def make_rental(*, renter_id=None, payable=True):
    return RentalData(
        id=uuid4(),
        renter_id=renter_id or uuid4(),
        total_price=Money(600, "IRT"),
        is_payable=payable,
    )


def make_use_case(rental, existing=None):
    reader = RentalReaderFake(rental)
    repository = PaymentRepositoryFake(existing)
    return CreatePayment(reader, repository), reader, repository


def test_create_payment_stores_payment_for_renter():
    rental = make_rental()
    use_case, reader, repository = make_use_case(rental)

    payment = use_case.execute(rental.id, rental.renter_id)

    assert payment.rental_id == rental.id
    assert payment.payer_id == rental.renter_id
    assert payment.amount == rental.total_price
    assert payment.status is PaymentStatus.PENDING
    assert reader.requested_id == rental.id
    assert repository.requested_rental_id == rental.id
    assert repository.added == [payment]


@pytest.mark.parametrize("rental,payer_id,message", [
    (None, uuid4(), "Rental not found"),
    (make_rental(payable=False), None, "not payable"),
])
def test_create_payment_rejects_missing_or_unpayable_rental(rental, payer_id, message):
    if rental is not None and payer_id is None:
        payer_id = rental.renter_id
    rental_id = uuid4() if rental is None else rental.id
    use_case, _, repository = make_use_case(rental)

    with pytest.raises(ValueError, match=message):
        use_case.execute(rental_id, payer_id)
    assert repository.added == []


def test_only_renter_can_pay():
    rental = make_rental()
    use_case, _, repository = make_use_case(rental)

    with pytest.raises(ValueError, match="Only the renter"):
        use_case.execute(rental.id, uuid4())
    assert repository.added == []


@pytest.mark.parametrize("status,message", [
    (PaymentStatus.SUCCEEDED, "already been paid"),
    (PaymentStatus.PENDING, "pending payment already exists"),
])
def test_create_payment_rejects_paid_or_pending_duplicate(status, message):
    rental = make_rental()
    existing = Payment(rental.id, rental.renter_id, rental.total_price)
    if status is PaymentStatus.SUCCEEDED:
        existing.mark_processing("fake", "authority")
        existing.mark_succeeded("tx")
    use_case, _, repository = make_use_case(rental, existing)

    with pytest.raises(ValueError, match=message):
        use_case.execute(rental.id, rental.renter_id)
    assert repository.added == []


def test_failed_payment_allows_retry():
    rental = make_rental()
    existing = Payment(rental.id, rental.renter_id, rental.total_price)
    existing.mark_failed()
    use_case, _, repository = make_use_case(rental, existing)

    payment = use_case.execute(rental.id, rental.renter_id)

    assert payment.status is PaymentStatus.PENDING
    assert repository.added == [payment]


@pytest.mark.parametrize("rental_id,payer_id", [("bad", uuid4()), (uuid4(), "bad")])
def test_create_payment_validates_ids(rental_id, payer_id):
    use_case, _, repository = make_use_case(None)
    with pytest.raises(TypeError):
        use_case.execute(rental_id, payer_id)
    assert repository.added == []
