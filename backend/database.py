"""
Database Configuration - SQLite for zero-setup persistent storage
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
import os

# Prefer DATABASE_URL from environment (PostgreSQL in production).
# Fallback to local SQLite for zero-setup development.
_db_dir = os.path.dirname(os.path.abspath(__file__))
_db_path = os.path.join(_db_dir, "cryptojacking.db")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_db_path}")

engine_kwargs = {"echo": False, "pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
ScopedSession = scoped_session(SessionLocal)
Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a DB session"""
    db = ScopedSession()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables on startup"""
    from models import user, system, metric, alert  # noqa
    print(f"Database ready: {DATABASE_URL}")
    Base.metadata.create_all(bind=engine)
    print("All tables initialized")
