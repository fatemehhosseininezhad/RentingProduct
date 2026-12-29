class PayoutNotFound(LookupError):
    pass


class PayoutOwnershipRequired(PermissionError):
    pass
