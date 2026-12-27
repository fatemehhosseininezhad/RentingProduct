from sqlalchemy import create_engine

DATABASE_URL = "sqlite:///./renting_product.db"

engine = create_engine(
    DATABASE_URL,
    echo=False,
)