from rental_marketplace.identity.application.exceptions import InvalidAccessToken
from rental_marketplace.identity.application.ports.access_token_service import AccessTokenService
from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.identity.domain.aggregates.user import User


class AuthenticateUser:
    def __init__(self, user_repository: UserRepository, access_tokens: AccessTokenService):
        self.user_repository = user_repository
        self.access_tokens = access_tokens

    def execute(self, token: str) -> User:
        user_id = self.access_tokens.get_user_id(token)
        user = self.user_repository.get_by_id(user_id)
        if user is None or not user.is_active:
            raise InvalidAccessToken("Invalid access token.")
        return user
