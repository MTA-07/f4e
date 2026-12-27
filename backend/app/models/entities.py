from datetime import date, datetime
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base

haber_varlik_tablosu = Table(
    "news_assets",
    Base.metadata,
    Column("news_id", Integer, ForeignKey("news_articles.id", ondelete="CASCADE"), primary_key=True),
    Column("asset_id", Integer, ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True),
)


class Kullanici(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    preferred_language = Column(String(5), default="tr", nullable=False)
    base_currency = Column(String(5), default="TRY", nullable=False)
    subscription_plan = Column(String(20), default="FREE", nullable=False)
    billing_cycle = Column(String(16), default="MONTHLY", nullable=False)
    subscription_expires_at = Column(DateTime, nullable=True)
    openrouter_api_key = Column(String(255), default="", nullable=False)
    openrouter_model = Column(String(120), default="openrouter/auto", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    portfolios = relationship("Portfoy", back_populates="user", cascade="all, delete-orphan")
    categories = relationship("Kategori", back_populates="user", cascade="all, delete-orphan")
    budget_entries = relationship("GelirGiderKaydi", back_populates="user", cascade="all, delete-orphan")
    chat_sessions = relationship("SohbetOturumu", back_populates="user", cascade="all, delete-orphan")
    subscriptions = relationship("AbonelikKaydi", back_populates="user", cascade="all, delete-orphan", order_by="AbonelikKaydi.created_at.desc()")


class AbonelikKaydi(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_code = Column(String(20), nullable=False)
    billing_cycle = Column(String(16), nullable=False)
    amount_paid = Column(Float, default=0.0, nullable=False)
    card_last4 = Column(String(8), default="4242", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("Kullanici", back_populates="subscriptions")


class Portfoy(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(255), default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("Kullanici", back_populates="portfolios")
    transactions = relationship("Islem", back_populates="portfolio", cascade="all, delete-orphan")


class Varlik(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(140), nullable=False)
    asset_type = Column(String(32), nullable=False)
    exchange = Column(String(32), nullable=False)
    currency = Column(String(8), nullable=False, default="TRY")
    sector = Column(String(64), nullable=False, default="general")
    pe_ratio = Column(Float, nullable=True)
    pb_ratio = Column(Float, nullable=True)
    market_cap = Column(String(64), nullable=True)
    range_52w = Column(String(64), nullable=True)
    daily_volume = Column(String(64), nullable=True)
    dividend_yield = Column(Float, nullable=True)

    transactions = relationship("Islem", back_populates="asset")
    price_cache = relationship("FiyatOnbellegi", back_populates="asset", uselist=False, cascade="all, delete-orphan")
    news_articles = relationship("Haber", secondary=haber_varlik_tablosu, back_populates="assets")


class Islem(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False, index=True)
    tx_type = Column(String(10), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)
    commission = Column(Float, default=0.0, nullable=False)
    tx_date = Column(Date, default=date.today, nullable=False)
    note = Column(String(255), default="")

    portfolio = relationship("Portfoy", back_populates="transactions")
    asset = relationship("Varlik", back_populates="transactions")


class Kategori(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(80), nullable=False)
    kind = Column(String(16), nullable=False)
    monthly_limit = Column(Float, default=0.0, nullable=False)

    user = relationship("Kullanici", back_populates="categories")
    entries = relationship("GelirGiderKaydi", back_populates="category")


class GelirGiderKaydi(Base):
    __tablename__ = "budget_entries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    kind = Column(String(16), nullable=False)
    amount = Column(Float, nullable=False)
    entry_date = Column(Date, default=date.today, nullable=False)
    description = Column(String(255), default="")

    user = relationship("Kullanici", back_populates="budget_entries")
    category = relationship("Kategori", back_populates="entries")


class FiyatOnbellegi(Base):
    __tablename__ = "price_cache"

    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), unique=True, nullable=False)
    price = Column(Float, nullable=False)
    change_pct = Column(Float, default=0.0, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    asset = relationship("Varlik", back_populates="price_cache")


class Haber(Base):
    __tablename__ = "news_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    source = Column(String(80), nullable=False)
    url = Column(String(500), nullable=False)
    published_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    language = Column(String(8), default="tr", nullable=False)
    summary_tr = Column(Text, default="")
    summary_en = Column(Text, default="")
    impact = Column(String(16), default="POSITIVE")

    assets = relationship("Varlik", secondary=haber_varlik_tablosu, back_populates="news_articles")


class AiYorumOnbellegi(Base):
    __tablename__ = "ai_insights"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=True)
    news_id = Column(Integer, ForeignKey("news_articles.id", ondelete="CASCADE"), nullable=True)
    kind = Column(String(32), nullable=False)
    language = Column(String(8), default="tr", nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class SohbetOturumu(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(140), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("Kullanici", back_populates="chat_sessions")
    messages = relationship("SohbetMesaji", back_populates="session", cascade="all, delete-orphan", order_by="SohbetMesaji.created_at")


class SohbetMesaji(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(16), nullable=False)
    content = Column(Text, nullable=False)
    tools_used = Column(String(255), default="")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    session = relationship("SohbetOturumu", back_populates="messages")
