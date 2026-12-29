class RentalNotFound(ValueError):
    pass


class PaymentNotAuthorized(ValueError):
    pass


class RentalNotPayable(ValueError):
    pass


class PaymentAlreadyExists(ValueError):
    pass


class PaymentNotFound(LookupError):
    pass


class PaymentOwnershipRequired(PermissionError):
    pass
