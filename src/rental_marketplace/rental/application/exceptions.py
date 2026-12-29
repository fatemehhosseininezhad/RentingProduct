class AdvertisementNotFound(ValueError):
    pass


class AdvertisementUnavailable(ValueError):
    pass


class RentalPeriodExceedsMaximum(ValueError):
    pass


class ReservationConflict(ValueError):
    pass
