from sqlalchemy.orm import sessionmaker

from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.database import engine


SessionFactory = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)