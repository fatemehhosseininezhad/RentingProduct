from uuid import UUID

from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.identity.domain.aggregates.user import User


class GetUser:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    def execute(self, user_id: UUID) -> User:
        if not isinstance(user_id, UUID):
            raise TypeError("User ID must be a UUID.")
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise ValueError("User not found.")
        return user
