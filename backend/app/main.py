"""
F4E Python Backend Ana Giriş Noktası (FastAPI).
Çalıştırmak için: uvicorn app.main:app --reload --port 8000
Swagger dokümantasyonu: http://localhost:8000/docs
"""
from contextlib import asynccontextmanager
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, ensure_schema_migrations
from app.repositories.repositories import VarlikRepository
from app.services.seed import OrnekVeriServisi
from app.services.services import HaberServisi, PiyasaServisi


def _arkaplanda_canli_veri_cek() -> None:
    """Sunucu açılışını bekletmeden arka planda canlı fiyatları ve güncel RSS haberlerini çeker."""
    db = SessionLocal()
    try:
        PiyasaServisi(db).toplu_canli_fiyat_yenile(VarlikRepository(db).list_all())
        HaberServisi(db).canli_haberleri_senkronize_et()
    except Exception:
        pass
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Veritabanı tablolarını oluştur, şema göçlerini uygula ve başlangıç kataloğunu hazırla
    Base.metadata.create_all(bind=engine)
    ensure_schema_migrations()
    db = SessionLocal()
    try:
        OrnekVeriServisi(db).katalog_ve_demo_hazirla()
    finally:
        db.close()
    threading.Thread(target=_arkaplanda_canli_veri_cek, daemon=True).start()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description=(
        "F4E Kişisel Finans ve Yatırım Takip Uygulaması REST API. "
        "Eğitim amaçlıdır, sunulan bilgiler yatırım tavsiyesi değildir."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "f4e-backend", "version": settings.VERSION}
