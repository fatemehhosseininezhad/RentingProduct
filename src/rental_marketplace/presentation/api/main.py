from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from rental_marketplace.presentation.api.routers.advertisements import (
    router as advertisements_router,
)
from rental_marketplace.presentation.api.routers.auth import router as auth_router
from rental_marketplace.presentation.api.routers.users import router as users_router
from rental_marketplace.presentation.api.routers.rentals import router as rentals_router
from rental_marketplace.presentation.api.routers.payments import router as payments_router
from rental_marketplace.presentation.api.routers.payouts import router as payouts_router
from rental_marketplace.presentation.api.routers.refunds import router as refunds_router
from rental_marketplace.config.settings import get_settings
from rental_marketplace.presentation.api.routers.demo import router as demo_router
from rental_marketplace.shared.infrastructure.persistence.sqlalchemy.database import (
    initialize_database,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="RentingProduct API", version="1.0.0", lifespan=lifespan)
app.include_router(users_router)
app.include_router(advertisements_router)
app.include_router(auth_router)
app.include_router(rentals_router)
app.include_router(payments_router)
app.include_router(payouts_router)
app.include_router(refunds_router)
if get_settings().app_environment.lower() in {"development", "demo"}:
    app.include_router(demo_router)


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )
