from datetime import date
from uuid import uuid4
import pytest
from rental_marketplace.rental.application.dto.advertisement_data import AdvertisementData
from rental_marketplace.rental.application.dto.request_rental_dto import RequestRentalDTO
from rental_marketplace.rental.application.use_cases.acquire_reservation_lock import AcquireReservationLock
from rental_marketplace.rental.application.use_cases.release_reservation_lock import ReleaseReservationLock
from rental_marketplace.rental.application.use_cases.request_rental import RequestRental
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.shared.domain.value_objects.address import Address
from rental_marketplace.shared.domain.value_objects.money import Money
from rental_marketplace.shared.domain.value_objects.rental_period import RentalPeriod


class AdvertisementReaderFake:
    def __init__(self, advertisement):
        self.advertisement = advertisement
        self.requested_id = None

    def get_by_id(self, advertisement_id):
        self.requested_id = advertisement_id
        return self.advertisement


class RentalRepositoryFake:
    def __init__(self, conflict=False):
        self.conflict = conflict
        self.added = []
        self.checked = []

    def has_conflicting_rental(self, **kwargs):
        self.checked.append(kwargs)
        return self.conflict

    def add(self, rental):
        self.added.append(rental)


class ReservationLockRepositoryFake:
    def __init__(self):
        self.locks = {}

    def try_acquire(self, lock):
        self.locks[lock.id] = lock
        return True

    def get_by_id(self, lock_id):
        return self.locks.get(lock_id)

    def save(self, lock):
        self.locks[lock.id] = lock


from datetime import date, timedelta


def request(ad_id=None, days=3):
    start_date = date(2026, 12, 22)
    end_date = start_date + timedelta(days=days)

    return RequestRentalDTO(
        advertisement_id=ad_id or uuid4(),
        renter_id=uuid4(),
        period=RentalPeriod(start_date, end_date),
        pickup_address=Address(
            "Iran", "Tehran", "Pickup", "123"
        ),
        return_address=Address(
            "Iran", "Tehran", "Return", "456"
        ),
    )

def setup(advertisement=None, conflict=False):
    reader = AdvertisementReaderFake(advertisement)
    repository = RentalRepositoryFake(conflict)
    reservation_lock_repository = ReservationLockRepositoryFake()
    use_case = RequestRental(
        reader,
        repository,
        AcquireReservationLock(reservation_lock_repository),
        ReleaseReservationLock(reservation_lock_repository),
    )
    return use_case, reader, repository


def test_request_rental_creates_and_stores_rental():
    ad_id, owner_id = uuid4(), uuid4()
    ad = AdvertisementData(ad_id, owner_id, Money(100, "IRT"), 5, True)
    use_case, reader, repository = setup(ad)
    result = use_case.execute(request(ad_id))
    assert result.advertisement_id == ad_id and result.owner_id == owner_id
    assert result.status is RentalStatus.PENDING_PAYMENT
    assert result.reservation_lock_id in (
        use_case.acquire_reservation_lock.reservation_lock_repository.locks
    )
    assert reader.requested_id == ad_id
    assert repository.added == [result] and repository.checked[0]["advertisement_id"] == ad_id


@pytest.mark.parametrize("ad,conflict,message", [
    (None, False, "Advertisement not found"),
    (AdvertisementData(uuid4(), uuid4(), Money(1, "IRT"), 5, False), False, "not available"),
    (AdvertisementData(uuid4(), uuid4(), Money(1, "IRT"), 2, True), False, "exceeds maximum"),
    (AdvertisementData(uuid4(), uuid4(), Money(1, "IRT"), 5, True), True, "already reserved"),
])
def test_request_rental_rejects_invalid_requests(ad, conflict, message):
    use_case, _, repository = setup(ad, conflict)
    with pytest.raises(ValueError, match=message):
        use_case.execute(request(ad.id if ad else None, days=3))
    assert repository.added == []


def test_owner_cannot_rent_own_advertisement():
    ad_id = uuid4()
    owner_id = uuid4()

    ad = AdvertisementData(
        ad_id,
        owner_id,
        Money(100, "IRT"),
        5,
        True,
    )

    use_case, _, repository = setup(ad)

    rental_request = RequestRentalDTO(
        advertisement_id=ad_id,
        renter_id=owner_id,
        period=RentalPeriod(
            date(2026, 12, 22),
            date(2026, 12, 25),
        ),
        pickup_address=Address(
            "Iran", "Tehran", "Pickup", "123"
        ),
        return_address=Address(
            "Iran", "Tehran", "Return", "456"
        ),
    )

    with pytest.raises(
        ValueError,
        match="Renter and owner cannot be the same user",
    ):
        use_case.execute(rental_request)

    assert repository.added == []
    lock_repository = use_case.release_reservation_lock.reservation_lock_repository
    assert len(lock_repository.locks) == 1
    assert all(not lock.is_active() for lock in lock_repository.locks.values())
