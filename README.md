# RentingProduct

## Local database

Set `DATABASE_URL` to select a SQLAlchemy database URL. SQLite is the default:
`sqlite:///./renting_product.db`.

Initialize tables explicitly with `rental_marketplace.shared.infrastructure.persistence.sqlalchemy.database.initialize_database()`.
Importing application or domain modules does not create tables. Initialization
uses SQLAlchemy `create_all`, so it creates missing tables but does not migrate
existing tables; schema changes to an existing local database require a reset
until a migration tool is adopted.

Application use cases and SQLAlchemy adapters are composed by
`rental_marketplace.composition_root.build_application`. For a managed session
and transaction, use `application_scope()`.
