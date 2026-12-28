from typing import Protocol
from uuid import UUID


class AccessTokenService(Protocol):
    def issue(self, user_id: UUID) -> str:
        ...

    def get_user_id(self, token: str) -> UUID:
        ...
