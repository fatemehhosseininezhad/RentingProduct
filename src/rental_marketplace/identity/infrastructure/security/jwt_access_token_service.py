import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from jwt import PyJWTError

from rental_marketplace.identity.application.exceptions import InvalidAccessToken

_DEVELOPMENT_SECRET = secrets.token_urlsafe(48)


class JWTAccessTokenService:
    def __init__(
        self,
        secret_key: str | None = None,
        expiration_minutes: int | None = None,
    ):
        self.secret_key = secret_key or os.getenv("JWT_SECRET_KEY") or _DEVELOPMENT_SECRET
        if len(self.secret_key) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters.")
        self.expiration_minutes = (
            expiration_minutes
            if expiration_minutes is not None
            else int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30"))
        )
        if self.expiration_minutes <= 0:
            raise ValueError("JWT access token lifetime must be positive.")

    def issue(self, user_id: UUID) -> str:
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "sub": str(user_id),
                "iat": now,
                "exp": now + timedelta(minutes=self.expiration_minutes),
            },
            self.secret_key,
            algorithm="HS256",
        )

    def get_user_id(self, token: str) -> UUID:
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=["HS256"],
                options={"require": ["sub", "iat", "exp"]},
            )
            return UUID(payload["sub"])
        except (PyJWTError, TypeError, ValueError, KeyError) as error:
            raise InvalidAccessToken("Invalid access token.") from error
