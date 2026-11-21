"""SQLAlchemy veritabanı bağlantısı, oturum yönetimi ve otomatik şema göçü."""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Tüm ORM modellerinin türediği temel sınıf."""
    pass


def ensure_schema_migrations() -> None:
    """Mevcut SQLite veritabanına abonelik ve OpenRouter sütunlarını güvenle ekler."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        rows = conn.execute(text("PRAGMA table_info(users)")).fetchall()
        if not rows:
            return
        existing_cols = {r[1] for r in rows}
        alter_statements = [
            ("subscription_plan", "ALTER TABLE users ADD COLUMN subscription_plan VARCHAR(20) NOT NULL DEFAULT 'FREE'"),
            ("billing_cycle", "ALTER TABLE users ADD COLUMN billing_cycle VARCHAR(16) NOT NULL DEFAULT 'MONTHLY'"),
            ("subscription_expires_at", "ALTER TABLE users ADD COLUMN subscription_expires_at DATETIME"),
            ("openrouter_api_key", "ALTER TABLE users ADD COLUMN openrouter_api_key VARCHAR(255) NOT NULL DEFAULT ''"),
            ("openrouter_model", "ALTER TABLE users ADD COLUMN openrouter_model VARCHAR(120) NOT NULL DEFAULT 'openrouter/auto'"),
        ]
        for col_name, sql in alter_statements:
            if col_name not in existing_cols:
                conn.execute(text(sql))


def get_db():
    """FastAPI dependency injection için veritabanı oturumu."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
