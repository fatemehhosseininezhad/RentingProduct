class AdvertisementImageError(ValueError):
    pass


class AdvertisementImageLimitExceeded(AdvertisementImageError):
    pass


class UnsupportedAdvertisementImage(AdvertisementImageError):
    pass


class AdvertisementImageTooLarge(AdvertisementImageError):
    pass


class AdvertisementImageNotFound(AdvertisementImageError):
    pass


class AdvertisementOwnershipRequired(PermissionError):
    pass
