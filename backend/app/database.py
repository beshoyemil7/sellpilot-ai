
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker, declarative_base


# =====================================
# 1. Load Environment Variables
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# =====================================
# 2. Database Configuration
# =====================================

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")

# Check required settings
if not DB_USER:
    raise ValueError("DB_USER is missing from .env file")

if not DB_PASSWORD:
    raise ValueError("DB_PASSWORD is missing from .env file")

if not DB_NAME:
    raise ValueError("DB_NAME is missing from .env file")


# =====================================
# 3. Create Database URL
# =====================================

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME
)


# =====================================
# 4. Create Database Engine
# =====================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)


# =====================================
# 5. Create Database Sessions
# =====================================

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# =====================================
# 6. Create Base Model
# =====================================

Base = declarative_base()


# =====================================
# 7. Database Dependency
# =====================================

def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
