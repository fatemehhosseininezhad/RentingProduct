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

## API

Install dependencies with `pip install -r requirements.txt` and run the API with
`uvicorn rental_marketplace.presentation.api.main:app --app-dir src`. Startup
initializes missing tables using `DATABASE_URL`.

Advertisement image files use local storage in `./advertisement_images` by
default. Set `ADVERTISEMENT_IMAGE_STORAGE_PATH` to choose another directory.

Run the test suite with `pip install -r requirements-dev.txt` followed by
`python -m pytest -q`.

## Authentication configuration

Set `JWT_SECRET_KEY` to a secret of at least 32 characters in deployed
environments. `JWT_ACCESS_TOKEN_MINUTES` sets access-token lifetime and defaults
to 30. When no secret is configured, development uses a generated process-local
secret; tokens become invalid after restart and across workers.

Existing databases need `password_hash VARCHAR(255) NULL` added to `users` and
a unique index on `users.email` before deploying this schema. Existing users
have no password hash and cannot log in until a password-setting flow exists.
