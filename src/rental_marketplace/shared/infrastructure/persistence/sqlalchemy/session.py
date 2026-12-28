from sqlalchemy.orm import Session, sessionmaker

from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.database import engine


SessionFactory = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def create_session() -> Session:
    return SessionFactory()
