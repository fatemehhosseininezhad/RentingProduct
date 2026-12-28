from rental_marketplace.identity.application.exceptions import InvalidCredentials
from rental_marketplace.identity.application.ports.access_token_service import AccessTokenService
from rental_marketplace.identity.application.ports.password_hasher import PasswordHasher
from rental_marketplace.identity.application.ports.user_repository import UserRepository
from rental_marketplace.shared.domain.value_objects.email import Email


class LoginUser:
    def __init__(
        self,
        user_repository: UserRepository,
        password_hasher: PasswordHasher,
        access_tokens: AccessTokenService,
    ):
        self.user_repository = user_repository
        self.password_hasher = password_hasher
        self.access_tokens = access_tokens

    def execute(self, email: Email, password: str) -> str:
        credentials = self.user_repository.get_credentials_by_email(email)
        if credentials is None:
            self.password_hasher.verify(password, None)
            raise InvalidCredentials("Invalid email or password.")

        valid_password = self.password_hasher.verify(
            password, credentials.password_hash
        )
        if not valid_password or not credentials.user.is_active:
            raise InvalidCredentials("Invalid email or password.")

        return self.access_tokens.issue(credentials.user.id)
