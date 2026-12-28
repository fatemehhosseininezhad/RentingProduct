from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends

from rental_marketplace.composition_root import Application, application_scope
from rental_marketplace.identity.application.use_cases.register_user import RegisterUser


def get_application() -> Iterator[Application]:
    with application_scope() as application:
        yield application


def get_register_user(
    application: Annotated[Application, Depends(get_application)],
) -> RegisterUser:
    return application.register_user
