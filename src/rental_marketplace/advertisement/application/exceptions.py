class AdvertisementImageError(ValueError):
    pass


class UnsupportedAdvertisementImage(AdvertisementImageError):
    pass


class AdvertisementImageTooLarge(AdvertisementImageError):
    pass


class AdvertisementImageNotFound(AdvertisementImageError):
    pass


class AdvertisementImageFileNotFound(AdvertisementImageError):
    pass


class AdvertisementOwnershipRequired(PermissionError):
    pass
