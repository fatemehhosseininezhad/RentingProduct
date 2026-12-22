
from datetime import timedelta
from uuid import uuid4

from rental_marketplace.rental.application.dto.advertisement_data import AdvertisementData
from rental_marketplace.rental.domain.enums.rental_status import RentalStatus
from rental_marketplace.shared.domain.value_objects.money import Money
from tests.unit.rental.test_request_rental import request, setup


def test_request_rental_creates_and_stores_rental():
    # 1. Owner creates an advertisement
    advertisement_id = uuid4()
    owner_id = uuid4()

    advertisement = AdvertisementData(
        id=advertisement_id,
        owner_id=owner_id,
        daily_price=Money(200_000, "IRT"),
        max_rental_days=5,
        is_available=True,
    )

    # 2. Prepare application dependencies
    use_case, reader, repository = setup(advertisement)

    # 3. Renter requests a 3-day rental
    rental_request = request(
        ad_id=advertisement_id,
        days=3,
    )

    # 4. Execute the use case
    rental = use_case.execute(rental_request)

    # 5. Check advertisement lookup
    assert reader.requested_id == advertisement_id

    # 6. Check rental information
    assert rental.advertisement_id == advertisement_id
    assert rental.owner_id == owner_id
    assert rental.renter_id == rental_request.renter_id

    # 7. Check rental period
    assert rental.period == rental_request.period
    assert rental.period.duration_days == 3

    # 8. Check price snapshot and total price
    assert rental.daily_price == Money(200_000, "IRT")
    assert rental.total_price == Money(600_000, "IRT")

    # 9. Check payment status and expiration
    assert rental.status is RentalStatus.PENDING_PAYMENT
    assert rental.expires_at - rental.created_at == timedelta(minutes=10)

    # 10. Check repository interaction
    assert len(repository.checked) == 1
    assert repository.checked[0]["advertisement_id"] == advertisement_id

    assert len(repository.added) == 1
    assert repository.added[0] is rental
