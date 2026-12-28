from dataclasses import dataclass

from rental_marketplace.identity.domain.aggregates.user import User


@dataclass(frozen=True)
class UserCredentials:
    user: User
    password_hash: str | None
