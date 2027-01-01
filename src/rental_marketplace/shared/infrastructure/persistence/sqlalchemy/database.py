import os
from importlib import import_module

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./renting_product.db")
url = make_url(DATABASE_URL)
connect_args = {"timeout": 30} if url.get_backend_name() == "sqlite" else {}

engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args=connect_args,
)


def configure_sqlite_transactions(target_engine) -> None:
    if target_engine.dialect.name != "sqlite":
        return

    @event.listens_for(target_engine, "connect")
    def disable_driver_transaction_control(dbapi_connection, connection_record):
        dbapi_connection.isolation_level = None

    @event.listens_for(target_engine, "begin")
    def begin_transaction(connection):
        begin_mode = connection.get_execution_options().get(
            "sqlite_begin_mode", "DEFERRED"
        )
        if begin_mode == "IMMEDIATE":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        else:
            connection.exec_driver_sql("BEGIN")



configure_sqlite_transactions(engine)


def initialize_database() -> None:
    from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.base import Base

    for module_name in (
        "rental_marketplace.advertisement.infrastructure.persistence.sqlalchemy.models",
        "rental_marketplace.identity.infrastructure.persistence.sqlalchemy.models",
        "rental_marketplace.payment.infrastructure.persistence.sqlalchemy.models",
        "rental_marketplace.refund.infrastructure.persistence.sqlalchemy.models",
        "rental_marketplace.payout.infrastructure.persistence.sqlalchemy.models",
        "rental_marketplace.rental.infrastructure.persistence.sqlalchemy.models",
        "rental_marketplace.shared.infrastructure.persistence.sqlalchemy.outbox_model",
    ):
        import_module(module_name)

    Base.metadata.create_all(bind=engine)
