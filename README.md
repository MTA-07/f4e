# F4E — Yapay Zekâ Destekli Kişisel Finans ve Yatırım Takip Uygulaması (PyQt5)

**F4E (Finance For Everybody)**, bireysel kullanıcıların yatırım portföylerini (BIST, ABD hisseleri, kripto paralar, altın ve döviz) ve aylık gelir-gider bütçelerini tek bir masaüstü uygulamasında yönetmelerini sağlayan, Python + PyQt5 + FastAPI + SQLite tabanlı kişisel finans uygulamasıdır.

> **Ders Bilgisi:** Kütahya Dumlupınar Üniversitesi — Mühendislik Fakültesi, Yazılım Mühendisliği Bölümü · Görsel Programlama Dönem Projesi (2026–2027 Güz)  
> **Öğrenci:** Mehmet Turan Arslan · **Öğretim Elemanı:** Dr. Naciye Nur Arslan

---

## Temel Özellikler

- **Portföy Yönetimi & Tam CRUD:** Çoklu portföy oluşturma, alış/satış işlemi ekleme-düzenleme-silme, ağırlıklı ortalama maliyet, gerçekleşmiş/gerçekleşmemiş kâr-zarar hesabı ve çoklu para birimi (TRY/USD) dönüşümü.
- **Gelir / Gider & Bütçe Takibi:** Kategori yönetimi, kategori bazlı aylık bütçe limitleri, `%80` uyarı / `%100` kritik aşım bildirimleri, tasarruf oranı ve aylık gelir-gider grafiği.
- **Canlı Piyasalar & Varlık Detayı:** BIST, NASDAQ, NYSE, Kripto ve Döviz/Altın sekmeleri; günün en çok yükselen/düşenleri, sektör filtresi ve `QPainter` ile çizilen dönemsel fiyat grafikleri.
- **Canlı Haberler:** Portföydeki varlıklarla ilgili Google News RSS canlı haber akışı, kaynak/sembol/arama filtreleri ve Graham AI haber analizi.
- **Graham AI Finans Asistanı:** Kullanıcının portföy ve bütçe verilerini analiz eden yerleşik sohbet asistanı (isteğe bağlı olarak Ayarlar ekranından OpenRouter bulut LLM bağlantısı yapılabilir).
- **Abonelik Planları & Güvenlik:** Plan bazlı yetki/kota modeli, `bcrypt` parola özetleme, JWT kimlik doğrulama ve kullanıcı bazlı veri izolasyonu.

---

## Uygulama Ekranları (11 İşlevsel Ekran)

| # | Ekran | Dosya | Açıklama |
|---|---|---|---|
| 1 | Giriş / Kayıt | `desktop/giris_penceresi.py` | E-posta/şifre girişi ve yeni kullanıcı kaydı |
| 2 | Ana Panel | `desktop/sayfalar/ana_panel.py` | 4 KPI kartı, varlık dağılımı tablosu, portföy değer grafiği, uyarılar, Graham AI yorumu |
| 3–4 | Portföyüm & İşlem Dialogu | `desktop/sayfalar/portfoy.py` | Portföy seçimi, pozisyonlar, işlem CRUD, arama ve çoklu filtreleme |
| 5 | Gelir / Gider | `desktop/sayfalar/butce.py` | Bütçe KPI'ları, kategori limitleri, aylık gelir/gider çubuk grafiği, kayıt CRUD |
| 6 | Piyasalar | `desktop/sayfalar/piyasalar.py` | Borsa sekmeleri, endeks özeti, yükselenler/düşenler, sektör filtresi |
| 7 | Varlık Detayı | `desktop/sayfalar/varlik_detay.py` | 1G–5Y çizgi fiyat grafiği, temel göstergeler, portföy durumu, AI analizi |
| 8 | Haberler | `desktop/sayfalar/haberler.py` | Canlı haber akışı, filtreleme, tarayıcıda açma ve AI etki analizi |
| 9 | Graham AI | `desktop/sayfalar/sohbet.py` | Çok oturumlu sohbet ekranı, hazır soru önerileri, kalan soru kotası |
| 10 | Ayarlar | `desktop/sayfalar/ayarlar.py` | Profil/şifre, kategori CRUD, OpenRouter bağlantısı, örnek veri ve hesap yönetimi |
| 11 | Abonelik Planları | `desktop/sayfalar/abonelik.py` | Plan karşılaştırması ve demo plan aktivasyonu |

---

## İş Kuralları (K1–K8)

- **K1:** Satış miktarı o tarihteki eldeki miktarı aşamaz; geçmiş satışı geçersiz kılacak alım silinemez.
- **K2:** Miktar ve birim fiyat sıfırdan büyük olmalıdır; gelecek tarihli işlem girilemez.
- **K3–K4:** Pozisyonlar işlemlerden dinamik hesaplanır; komisyon dahil ağırlıklı ortalama maliyet ve gerçekleşmiş K/Z tutulur.
- **K5:** USD cinsinden varlıklar güncel USD/TRY kuruyla ana para birimine çevrilir.
- **K6:** Kategori aylık gideri limitin `%80`'ine ulaşınca uyarı, `%100`'ünü aşınca kritik uyarı üretilir.
- **K7:** Kayıt içeren bir kategori silinirken kayıtların taşınacağı hedef kategori seçtirilir.
- **K8:** Piyasa fiyatları önbelleklenir; yapay zekâ sorgularında plan bazlı günlük limit uygulanır.

---

## Kurulum ve Çalıştırma

### 1. Sanal Ortam ve Bağımlılıklar (Python 3.12+)

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 2. Uygulamayı Başlatma

`desktop/main.py` çalıştırıldığında arka planda FastAPI sunucusunu (`127.0.0.1:8000`) otomatik başlatır ve PyQt5 giriş ekranını açar:

- **Tek tıkla:** `F4E_Baslat.bat` dosyasına çift tıklayın.
- **Terminalden:**
  ```powershell
  .\.venv\Scripts\python.exe desktop\main.py
  ```

### Demo Giriş Bilgileri

- **E-posta:** `demo@f4e.app`
- **Şifre:** `demo1234`

*(İsteğe bağlı olarak `backend/.env.example` dosyasını `backend/.env` şeklinde kopyalayıp kendi OpenRouter API anahtarınızı ekleyebilirsiniz; anahtar olmadan yerleşik motor doğrudan çalışır.)*

---

## Testleri Çalıştırma

```powershell
cd backend
..\.venv\Scripts\pytest.exe -v
```

Test paketi (`backend/tests/test_f4e.py`): ağırlıklı ortalama maliyet ve K/Z, K1 satış sınırı, K2 gelecek tarih/negatif fiyat engeli, K6/K7 bütçe uyarısı ve kategori taşıma, abonelik/Graham AI kilidi testlerini kapsar (**5 / 5 başarılı**).

---

## Proje Mimarisi ve Klasör Yapısı

```text
F4E-PyQt/
├── F4E_Baslat.bat              # Tek tıkla masaüstü başlatıcı
├── requirements.txt            # Tüm Python & PyQt5 bağımlılıkları
├── README.md                   # Proje dokümantasyonu
├── backend/                    # İş mantığı, API ve kalıcı veri katmanı
│   ├── .env.example            # Ortam değişkeni şablonu
│   ├── f4e.db                  # SQLite veritabanı (örnek verili)
│   ├── requirements.txt
│   ├── app/
│   │   ├── api/                # FastAPI REST uç noktaları
│   │   ├── core/               # Ayarlar, veritabanı, JWT/bcrypt güvenlik
│   │   ├── domain/             # Finansal hesaplama kuralları (OOP)
│   │   ├── integrations/       # Yahoo Finance, CoinGecko, OpenRouter adaptörleri
│   │   ├── models/             # SQLAlchemy ORM tabloları
│   │   ├── repositories/       # Veri erişim sınıfları
│   │   └── services/           # Portföy, bütçe, piyasa, haber, AI ve örnek veri servisleri
│   └── tests/
│       └── test_f4e.py         # Otomatik iş kuralı testleri
└── desktop/                    # PyQt5 masaüstü arayüz katmanı
    ├── main.py                 # Giriş noktası (backend + PyQt5 başlatıcı)
    ├── api_client.py           # REST API istemcisi (requests)
    ├── giris_penceresi.py      # Giriş / Kayıt penceresi
    ├── ana_pencere.py          # Sol menü + QStackedWidget ana kabuk
    ├── grafikler.py            # QPainter tabanlı CizgiGrafik ve CubukGrafik
    ├── yardimcilar.py          # KPI kartı, tablo, biçimlendirme ve QThreadPool yardımcıları
    ├── stil.py                 # Merkezî QSS tasarım sistemi
    └── sayfalar/               # 9 modüler ekran sınıfı
```

---

## Kullanılan Kütüphaneler ve Harici Kaynaklar

- **Arayüz:** PyQt5 (QSS + `QPainter` özel grafik widget'ları)
- **Backend & Veri:** FastAPI, Uvicorn, SQLAlchemy 2, Pydantic, SQLite, PyJWT, bcrypt, httpx, requests, pytest
- **Harici Veri Kaynakları:** Yahoo Finance Chart API, CoinGecko API, Google News RSS (`feedparser`), isteğe bağlı OpenRouter LLM API

---

*Yasal Uyarı: Bu uygulama eğitim amaçlı bir dönem projesidir. Gösterilen finansal veriler, grafikler ve Graham AI yorumları yatırım tavsiyesi değildir.*