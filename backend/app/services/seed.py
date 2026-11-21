"""
Sentetik Örnek Veri Yükleme Servisi (OrnekVeriServisi).
Ön Rapordaki ekran taslaklarında yer alan örnek varlık kataloğunu, haberleri,
demo kullanıcısını (demo@f4e.app / demo1234), işlemleri ve gelir/gider kayıtlarını oluşturur.
"""
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session

from app.models.entities import (
    FiyatOnbellegi,
    GelirGiderKaydi,
    Haber,
    Islem,
    Kategori,
    Kullanici,
    Portfoy,
    SohbetMesaji,
    SohbetOturumu,
    Varlik,
)
from app.services.services import KimlikDogrulamaServisi


CATALOG_ASSETS = [
    # (symbol, name, asset_type, exchange, currency, sector, price, chg, pe, pb, mcap, r52w, vol, div)
    ("THYAO.IS", "Türk Hava Yolları", "BIST_STOCK", "BIST", "TRY", "transport", 312.75, 2.64, 4.8, 0.9, "₺ 431,6 Mr", "₺ 218,50 – ₺ 334,00", "₺ 8,4 Mr", 0.0),
    ("ASELS.IS", "Aselsan Elektronik Sanayi", "BIST_STOCK", "BIST", "TRY", "defense", 58.30, 4.20, 22.4, 3.1, "₺ 265,8 Mr", "₺ 38,20 – ₺ 64,90", "₺ 4,2 Mr", 0.6),
    ("SASA.IS", "Sasa Polyester", "BIST_STOCK", "BIST", "TRY", "chemicals", 42.18, 3.85, 18.2, 2.7, "₺ 224,1 Mr", "₺ 34,10 – ₺ 56,80", "₺ 3,1 Mr", 0.0),
    ("AKBNK.IS", "Akbank T.A.Ş.", "BIST_STOCK", "BIST", "TRY", "banking", 61.40, 3.10, 4.2, 1.3, "₺ 319,2 Mr", "₺ 36,00 – ₺ 68,50", "₺ 6,5 Mr", 3.2),
    ("TUPRS.IS", "Tüpraş", "BIST_STOCK", "BIST", "TRY", "energy", 168.90, 2.22, 6.4, 1.5, "₺ 325,4 Mr", "₺ 138,00 – ₺ 204,20", "₺ 4,8 Mr", 8.4),
    ("YKBNK.IS", "Yapı ve Kredi Bankası", "BIST_STOCK", "BIST", "TRY", "banking", 29.84, 2.05, 4.5, 1.2, "₺ 252,0 Mr", "₺ 19,40 – ₺ 36,10", "₺ 5,9 Mr", 2.8),
    ("BIMAS.IS", "BİM Birleşik Mağazalar", "BIST_STOCK", "BIST", "TRY", "retail", 512.00, -2.90, 16.5, 4.4, "₺ 310,8 Mr", "₺ 340,00 – ₺ 612,00", "₺ 2,9 Mr", 1.9),
    ("EREGL.IS", "Ereğli Demir Çelik", "BIST_STOCK", "BIST", "TRY", "metals", 48.12, -2.41, 14.1, 0.9, "₺ 168,4 Mr", "₺ 38,90 – ₺ 56,40", "₺ 2,7 Mr", 1.5),
    ("PGSUS.IS", "Pegasus Hava Taşımacılığı", "BIST_STOCK", "BIST", "TRY", "transport", 221.50, -1.95, 7.9, 1.8, "₺ 110,7 Mr", "₺ 165,00 – ₺ 254,00", "₺ 2,1 Mr", 0.0),
    ("KCHOL.IS", "Koç Holding", "BIST_STOCK", "BIST", "TRY", "holding", 189.30, -1.62, 6.1, 1.1, "₺ 480,1 Mr", "₺ 142,00 – ₺ 270,50", "₺ 3,8 Mr", 3.5),
    ("ARCLK.IS", "Arçelik A.Ş.", "BIST_STOCK", "BIST", "TRY", "durables", 146.80, -1.30, 12.8, 1.6, "₺ 99,2 Mr", "₺ 128,40 – ₺ 196,00", "₺ 1,4 Mr", 1.8),
    ("FROTO.IS", "Ford Otosan", "BIST_STOCK", "BIST", "TRY", "automotive", 1012.00, -1.04, 8.9, 3.8, "₺ 355,1 Mr", "₺ 820,00 – ₺ 1.245,00", "₺ 1,9 Mr", 6.2),
    ("AAPL", "Apple Inc.", "US_STOCK", "NASDAQ", "USD", "technology", 228.40, 1.85, 31.2, 42.0, "$ 3,48 Tn", "$ 164,08 – $ 237,23", "$ 9,8 Bn", 0.5),
    ("NVDA", "NVIDIA Corp.", "US_STOCK", "NASDAQ", "USD", "technology", 138.60, 3.40, 54.0, 48.5, "$ 3,39 Tn", "$ 39,23 – $ 143,71", "$ 28,4 Bn", 0.03),
    ("MSFT", "Microsoft Corp.", "US_STOCK", "NASDAQ", "USD", "technology", 425.10, 0.92, 35.4, 11.8, "$ 3,16 Tn", "$ 324,39 – $ 468,35", "$ 7,6 Bn", 0.7),
    ("TSLA", "Tesla Inc.", "US_STOCK", "NASDAQ", "USD", "automotive", 248.50, -2.10, 62.0, 11.2, "$ 788 Bn", "$ 138,80 – $ 271,00", "$ 14,2 Bn", 0.0),
    ("JPM", "JPMorgan Chase & Co.", "US_STOCK", "NYSE", "USD", "banking", 224.80, 1.20, 12.4, 1.9, "$ 636 Bn", "$ 135,19 – $ 228,60", "$ 3,1 Bn", 2.1),
    ("KO", "Coca-Cola Co.", "US_STOCK", "NYSE", "USD", "retail", 68.40, -0.35, 27.1, 10.6, "$ 295 Bn", "$ 52,28 – $ 73,53", "$ 1,1 Bn", 2.8),
    ("BTC", "Bitcoin", "CRYPTO", "CRYPTO", "USD", "none", 67850.00, 2.80, None, None, "$ 1,34 Tn", "$ 28.100 – $ 73.750", "$ 31,5 Bn", None),
    ("ETH", "Ethereum", "CRYPTO", "CRYPTO", "USD", "none", 2640.00, 1.95, None, None, "$ 318 Bn", "$ 1.520 – $ 4.090", "$ 14,8 Bn", None),
    ("SOL", "Solana", "CRYPTO", "CRYPTO", "USD", "none", 158.20, 4.50, None, None, "$ 74 Bn", "$ 21,40 – $ 209,80", "$ 3,4 Bn", None),
    ("GAU", "Gram Altın", "COMMODITY", "FOREX", "TRY", "none", 3020.40, 0.45, None, None, "—", "₺ 1.820 – ₺ 3.065", "—", None),
    ("USDTRY", "ABD Doları / Türk Lirası", "COMMODITY", "FOREX", "TRY", "none", 34.21, -0.08, None, None, "—", "₺ 27,80 – ₺ 34,40", "—", None),
    ("EURTRY", "Euro / Türk Lirası", "COMMODITY", "FOREX", "TRY", "none", 37.18, 0.12, None, None, "—", "₺ 29,50 – ₺ 38,10", "—", None),
    ("TRY", "Türk Lirası (Nakit)", "CASH", "FOREX", "TRY", "none", 1.00, 0.0, None, None, "—", "—", "—", None),
]


class OrnekVeriServisi:
    """Katalog, haber ve demo kullanıcı örnek verilerini yükleyen servis."""

    def __init__(self, db: Session):
        self.db = db

    def katalog_ve_demo_hazirla(self) -> None:
        self._katalog_yukle()
        self._haberleri_yukle()
        auth = KimlikDogrulamaServisi(self.db)
        demo = self.db.query(Kullanici).filter(Kullanici.email == "demo@f4e.app").first()
        if not demo:
            demo = auth.kayit_ol(
                full_name="Demo Kullanıcı",
                email="demo@f4e.app",
                password="demo1234",
                password_confirm="demo1234",
                preferred_language="tr",
                base_currency="TRY",
            )
            self.kullanici_icin_ornek_veri_yukle(demo)

    def _katalog_yukle(self) -> None:
        simdi = datetime.utcnow()
        for row in CATALOG_ASSETS:
            (sym, name, atype, exch, curr, sec, price, chg, pe, pb, mcap, r52, vol, div) = row
            mevcut = self.db.query(Varlik).filter(Varlik.symbol == sym).first()
            if not mevcut:
                v = Varlik(
                    symbol=sym,
                    name=name,
                    asset_type=atype,
                    exchange=exch,
                    currency=curr,
                    sector=sec,
                    pe_ratio=pe,
                    pb_ratio=pb,
                    market_cap=mcap,
                    range_52w=r52,
                    daily_volume=vol,
                    dividend_yield=div,
                )
                self.db.add(v)
                self.db.flush()
                self.db.add(
                    FiyatOnbellegi(asset_id=v.id, price=price, change_pct=chg, updated_at=simdi)
                )
        self.db.commit()

    def _haberleri_yukle(self) -> None:
        if self.db.query(Haber).count() > 0:
            return
        simdi = datetime.utcnow()
        ornek_haberler = [
            (
                "Aselsan'dan yeni ihracat sözleşmesi açıklaması",
                "AA",
                "https://www.aa.com.tr",
                simdi - timedelta(hours=2),
                "tr",
                "• Şirket, yurt dışı bir müşteriyle yeni bir ihracat sözleşmesi imzaladığını açıkladı.\n"
                "• Sözleşmenin teslimatlarının önümüzdeki iki yıla yayılması bekleniyor.\n"
                "• Açıklama sonrası hisse gün içinde %4'ün üzerinde değer kazandı.",
                "• The company announced a new export contract with an international client.\n"
                "• Deliveries are scheduled over the next two years.\n"
                "• Shares gained over 4% following the announcement.",
                "POSITIVE",
                ["ASELS.IS"],
            ),
            (
                "THY eylül ayı yolcu verilerini açıkladı",
                "KAP",
                "https://www.kap.org.tr",
                simdi - timedelta(hours=5),
                "tr",
                "• Eylül ayında toplam yolcu sayısı geçen yılın aynı ayına göre artış gösterdi.\n"
                "• Dıştan dışa transfer yolcu sayısında güçlü seyir korundu.\n"
                "• Doluluk oranı %83,4 olarak gerçekleşti.",
                "• Total passenger count in September increased year-over-year.\n"
                "• International transit passenger growth remained strong.\n"
                "• Load factor reached 83.4%.",
                "POSITIVE",
                ["THYAO.IS"],
            ),
            (
                "Apple announces new product event date and AI rollout",
                "Reuters",
                "https://www.reuters.com",
                simdi - timedelta(hours=8),
                "en",
                "• Apple, yeni donanım ve yapay zekâ özelliklerinin tanıtılacağı etkinlik tarihini duyurdu.\n"
                "• Analistler yeni serinin servis gelirlerini desteklemesini bekliyor.",
                "• Apple announced the date for its upcoming hardware and AI software event.\n"
                "• Analysts expect the rollout to support services revenue growth.",
                "POSITIVE",
                ["AAPL"],
            ),
            (
                "Bitcoin ETF'lerine haftalık kurumsal giriş sürdü",
                "CoinDesk",
                "https://www.coindesk.com",
                simdi - timedelta(days=1),
                "tr",
                "• Spot Bitcoin ETF'lerine son haftada net kurumsal giriş devam etti.\n"
                "• Kripto piyasasında işlem hacimleri bir önceki haftaya göre %12 arttı.",
                "• Spot Bitcoin ETFs recorded net institutional inflows over the past week.\n"
                "• Trading volumes rose 12% week-over-week.",
                "POSITIVE",
                ["BTC"],
            ),
            (
                "Altın fiyatlarında merkez bankası toplantısı öncesi bekleyiş",
                "Bloomberg HT",
                "https://www.bloomberght.com",
                simdi - timedelta(days=1, hours=4),
                "tr",
                "• Küresel piyasalarda faiz kararı öncesinde ons ve gram altın dar bantta hareket ediyor.\n"
                "• Jeopolitik gelişmeler güvenli liman talebini canlı tutuyor.",
                "• Gold prices trade in a narrow range ahead of central bank rate decisions.\n"
                "• Safe-haven demand remains supported.",
                "NEUTRAL",
                ["GAU"],
            ),
            (
                "BIST 100 güne bankacılık ve savunma hisseleri öncülüğünde yükselişle başladı",
                "Dünya",
                "https://www.dunya.com",
                simdi - timedelta(days=2),
                "tr",
                "• Endeks güne alıcılı başladı; bankacılık ve savunma sanayii hisseleri öne çıktı.\n"
                "• Yabancı yatırımcıların haftalık hisse senedi istatistikleri takip ediliyor.",
                "• BIST 100 opened higher led by banking and defense stocks.",
                "POSITIVE",
                ["ASELS.IS", "THYAO.IS", "AKBNK.IS"],
            ),
        ]
        for title, src, url, pub, lang, sum_tr, sum_en, imp, syms in ornek_haberler:
            h = Haber(
                title=title,
                source=src,
                url=url,
                published_at=pub,
                language=lang,
                summary_tr=sum_tr,
                summary_en=sum_en,
                impact=imp,
            )
            self.db.add(h)
            for s in syms:
                v = self.db.query(Varlik).filter(Varlik.symbol == s).first()
                if v:
                    h.assets.append(v)
        self.db.commit()

    def kullanici_icin_ornek_veri_yukle(self, user: Kullanici) -> None:
        """Kullanıcının portföyüne ve bütçesine rapordaki örnek işlemleri yükler."""
        portfoyler = self.db.query(Portfoy).filter(Portfoy.user_id == user.id).all()
        if not portfoyler:
            ana = Portfoy(user_id=user.id, name="Uzun Vade", description="Ana yatırım portföyü")
            self.db.add(ana)
            self.db.commit()
            self.db.refresh(ana)
        else:
            ana = portfoyler[0]

        if len(portfoyler) < 2:
            trade = Portfoy(user_id=user.id, name="Trade", description="Kısa vadeli işlemler")
            self.db.add(trade)
            self.db.commit()

        # Mevcut işlemleri temizleyip temiz örnek seti yükle
        self.db.query(Islem).filter(Islem.portfolio_id == ana.id).delete()
        varlik_map = {v.symbol: v for v in self.db.query(Varlik).all()}
        bugun = date.today()
        ornek_islemler = [
            ("THYAO.IS", "BUY", 200.0, 285.36, 7.50, bugun - timedelta(days=45), "İlk alım"),
            ("THYAO.IS", "SELL", 50.0, 309.00, 7.50, bugun - timedelta(days=15), "Kâr realizasyonu"),
            ("ASELS.IS", "BUY", 300.0, 63.40, 5.00, bugun - timedelta(days=35), "Savunma portföyü"),
            ("ASELS.IS", "BUY", 100.0, 58.10, 5.00, bugun - timedelta(days=2), "Düşüşte ekleme"),
            ("AAPL", "BUY", 6.0, 179.00, 1.00, bugun - timedelta(days=60), "ABD teknoloji"),
            ("AAPL", "BUY", 4.0, 186.25, 1.00, bugun - timedelta(days=25), "Ek alım"),
            ("BTC", "BUY", 0.012, 61200.00, 0.00, bugun - timedelta(days=40), "Kripto sepeti"),
            ("GAU", "BUY", 8.0, 2910.00, 0.00, bugun - timedelta(days=30), "Birikim"),
            ("TRY", "BUY", 12400.0, 1.00, 0.00, bugun - timedelta(days=10), "Nakit rezerv"),
        ]
        for sym, ttype, qty, price, comm, tdate, note in ornek_islemler:
            v = varlik_map.get(sym)
            if v:
                self.db.add(
                    Islem(
                        portfolio_id=ana.id,
                        asset_id=v.id,
                        tx_type=ttype,
                        quantity=qty,
                        unit_price=price,
                        commission=comm,
                        tx_date=tdate,
                        note=note,
                    )
                )

        # Gelir-gider kayıtları
        self.db.query(GelirGiderKaydi).filter(GelirGiderKaydi.user_id == user.id).delete()
        kat_map = {
            k.name: k
            for k in self.db.query(Kategori).filter(Kategori.user_id == user.id).all()
        }
        ay_basi = date(bugun.year, bugun.month, 1)
        ornek_butce = [
            ("Maaş", "INCOME", 32000.0, ay_basi, "Aylık maaş"),
            ("Kira", "EXPENSE", 8500.0, ay_basi + timedelta(days=2), "Ev kirası"),
            ("Market", "EXPENSE", 1240.0, ay_basi + timedelta(days=4), "Haftalık alışveriş"),
            ("Ulaşım", "EXPENSE", 650.0, ay_basi + timedelta(days=7), "Ulaşım kartı yükleme"),
            ("Ek Gelir", "INCOME", 4000.0, ay_basi + timedelta(days=10), "Freelance proje"),
            ("Eğlence", "EXPENSE", 1300.0, ay_basi + timedelta(days=12), "Konser ve etkinlik"),
            ("Market", "EXPENSE", 1310.0, ay_basi + timedelta(days=14), "Aylık mutfak alışverişi"),
            ("Faturalar", "EXPENSE", 890.0, ay_basi + timedelta(days=15), "Elektrik ve internet"),
        ]
        for kad, kind, amt, edate, desc in ornek_butce:
            kat = kat_map.get(kad)
            if kat:
                self.db.add(
                    GelirGiderKaydi(
                        user_id=user.id,
                        category_id=kat.id,
                        kind=kind,
                        amount=amt,
                        entry_date=min(edate, bugun),
                        description=desc,
                    )
                )

        # Örnek sohbet oturumu
        if self.db.query(SohbetOturumu).filter(SohbetOturumu.user_id == user.id).count() == 0:
            oturum = SohbetOturumu(user_id=user.id, title="Portföy ve bütçe değerlendirmesi")
            self.db.add(oturum)
            self.db.flush()
            self.db.add(
                SohbetMesaji(
                    session_id=oturum.id,
                    role="user",
                    content="Portföyüm bu ay nasıl gitti? Sektör dağılımım dengeli mi?",
                )
            )
            self.db.add(
                SohbetMesaji(
                    session_id=oturum.id,
                    role="assistant",
                    content=(
                        "Portföyünüz genel olarak pozitif getiri sağlamaktadır; en büyük katkı AAPL ve THYAO "
                        "pozisyonlarından gelirken ASELS ortalama maliyetinizin hafif altındadır. "
                        "Teknoloji, ulaştırma ve savunma sektörleri arasında çeşitlendirme yapılmış olmakla birlikte "
                        "nakit oranınızı (%5) beklenmedik harcamalar için takip etmeniz faydalı olabilir."
                    ),
                    tools_used="📊 Kullanılan veri: Portföy özeti|📈 ASELS.IS fiyatı|🏷 Sektör dağılımı",
                )
            )
            self.db.add(
                SohbetMesaji(
                    session_id=oturum.id,
                    role="user",
                    content="Bu ay en çok nereye harcama yaptım?",
                )
            )
            self.db.add(
                SohbetMesaji(
                    session_id=oturum.id,
                    role="assistant",
                    content=(
                        "Bu ay en büyük gider kaleminiz Kira (₺ 8.500). Ardından Market (₺ 2.550) geliyor ve "
                        "aylık limitinizin %85'ine ulaştı. Eğlence kategorisinde ise aylık limitinizi ₺ 300 aştınız."
                    ),
                    tools_used="💰 Kullanılan veri: Ekim gelir/gider kayıtları",
                )
            )

        self.db.commit()
