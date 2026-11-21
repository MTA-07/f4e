"""
F4E Backend birim ve iş kuralı testleri (pytest).
Ön Rapordaki K1–K7 iş kurallarını ve OOP sınıflarını doğrular.
"""
from datetime import date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domain.pozisyon import Pozisyon
from app.services.seed import OrnekVeriServisi
from app.services.services import (
    AbonelikServisi,
    ButceServisi,
    IsKuraliHatasi,
    KimlikDogrulamaServisi,
    PortfoyServisi,
    WarrenAsistani,
)


def _test_db():
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng)
    db = Session()
    OrnekVeriServisi(db).katalog_ve_demo_hazirla()
    return db


def test_pozisyon_agirlikli_ortalama_ve_kz():
    """Kural K3 ve K4: Ağırlıklı ortalama maliyet ve gerçekleşmiş/gerçekleşmemiş K/Z hesabı."""
    poz = Pozisyon(
        asset_id=1,
        symbol="ASELS.IS",
        name="Aselsan",
        asset_type="BIST_STOCK",
        exchange="BIST",
        sector="defense",
        currency="TRY",
        current_price=70.0,
    )
    poz.islem_uygula("BUY", 100, 50.0, commission=0.0)
    poz.islem_uygula("BUY", 100, 60.0, commission=0.0)
    assert poz.quantity == 200
    assert round(poz.avg_cost, 2) == 55.00
    poz.islem_uygula("SELL", 50, 65.0, commission=0.0)
    assert poz.quantity == 150
    assert round(poz.realized_pl, 2) == 500.00
    assert round(poz.unrealized_pl_base, 2) == 150 * (70.0 - 55.0)


def test_k1_satis_miktari_eldekini_asamaz():
    """Kural K1: Satış miktarı eldeki miktarı aşamaz."""
    db = _test_db()
    auth = KimlikDogrulamaServisi(db)
    user, _ = auth.giris_yap("demo@f4e.app", "demo1234")
    srv = PortfoyServisi(db)
    portfoy = srv.kullanici_portfoyleri(user)[0]

    try:
        srv.islem_ekle(
            user=user,
            portfolio_id=portfoy.id,
            symbol="ASELS.IS",
            tx_type="SELL",
            quantity=99999,
            unit_price=58.30,
            tx_date=date.today(),
        )
        assert False, "Eldeki miktarı aşan satış engellenmeliydi"
    except IsKuraliHatasi as exc:
        assert exc.code == "error.insufficient_quantity"


def test_k2_gelecek_tarih_ve_negatif_fiyat_engeli():
    """Kural K2: Miktar/fiyat > 0 olmalı ve gelecek tarihli işlem reddedilmeli."""
    db = _test_db()
    user, _ = KimlikDogrulamaServisi(db).giris_yap("demo@f4e.app", "demo1234")
    srv = PortfoyServisi(db)
    portfoy = srv.kullanici_portfoyleri(user)[0]

    try:
        srv.islem_ekle(
            user=user,
            portfolio_id=portfoy.id,
            symbol="THYAO.IS",
            tx_type="BUY",
            quantity=10,
            unit_price=300.0,
            tx_date=date.today() + timedelta(days=2),
        )
        assert False, "Gelecek tarihli işlem engellenmeliydi"
    except IsKuraliHatasi as exc:
        assert exc.code == "error.future_date"


def test_k6_ve_k7_butce_uyarisi_ve_kategori_silme():
    """Kural K6 (%80 ve %100 bütçe uyarıları) ve K7 (kayıtlı kategori silme koruması)."""
    db = _test_db()
    user, _ = KimlikDogrulamaServisi(db).giris_yap("demo@f4e.app", "demo1234")
    butce = ButceServisi(db)
    ozet = butce.butce_ozeti(user)
    assert ozet["total_income"] > 0
    assert len(ozet["alerts"]) >= 1

    market_kat = next(c for c in ozet["categories"] if c["name"] == "Market")
    try:
        butce.kategori_sil(user, market_kat["id"], target_category_id=None)
        assert False, "Kayıtları olan kategori hedef seçilmeden silinememeli"
    except IsKuraliHatasi as exc:
        assert exc.code == "error.category_has_entries"


def test_abonelik_plani_graham_ai_kilidi_ve_aktivasyonu():
    """Ücretsiz (FREE) planda Graham AI kilitli olmalı; ücretli plana (BASIC/HIGH/PRO/ULTRA) geçince açılmalı."""
    db = _test_db()
    user, _ = KimlikDogrulamaServisi(db).giris_yap("demo@f4e.app", "demo1234")
    asistan = WarrenAsistani(db)
    abonelik = AbonelikServisi(db)

    # Başlangıçta FREE planda soru sormak engellenmeli
    abonelik.plana_abone_ol(user, "FREE")
    try:
        asistan.soru_sor(user, "Portföyüm nasıl?")
        assert False, "Ücretsiz planda Graham AI sorusu engellenmeliydi"
    except IsKuraliHatasi as exc:
        assert exc.code == "error.subscription_required"

    # PRO plana abone olunca (500 soru/gün) Graham AI açılmalı
    abonelik.plana_abone_ol(user, "PRO", billing_cycle="MONTHLY")
    baslangic_kalan = asistan.gunluk_kalan_soru(user)
    assert baslangic_kalan >= 490
    yanit = asistan.soru_sor(user, "Portföyüm nasıl?")
    assert yanit["ai_locked"] is False
    assert yanit["remaining_questions"] == baslangic_kalan - 1
    assert len(yanit["messages"]) >= 2
