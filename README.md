# F4E — Yapay Zekâ Destekli Kişisel Finans ve Yatırım Takip Uygulaması (PyQt5 Masaüstü Sürümü)

Bu klasör, **F4E** projesinin ders sunumu için hazırlanmış **PyQt5 masaüstü arayüzü** sürümüdür.
Backend katmanı (`backend/` — FastAPI + SQLAlchemy + SQLite) aynen korunmuş, arayüz katmanı ise sade ve anlaşılır bir **PyQt5** masaüstü uygulaması (`desktop/`) olarak tasarlanmıştır.

## Çalıştırma (Tek Tıkla veya Komutla)

`desktop/main.py` çalıştırıldığında arka planda FastAPI sunucusunu (`127.0.0.1:8000`) otomatik olarak başlatır ve PyQt5 giriş ekranını açar:

- **Çift tıklayarak:** `F4E_Baslat.bat`
- **Terminalden:**
  ```powershell
  .\.venv\Scripts\python.exe desktop\main.py
  ```

**Demo Hesap:** `demo@f4e.app` / `demo1234`

## Klasör Yapısı

```text
F4E-PyQt/
├── F4E_Baslat.bat              # Tek tıkla başlatıcı
├── backend/                    # Python FastAPI REST API + SQLite (f4e.db)
│   └── app/                    # API, servis, repository, model ve entegrasyon katmanları
└── desktop/                    # PyQt5 Masaüstü Arayüzü
    ├── main.py                 # Backend'i arka planda başlatır ve PyQt5 uygulamasını açar
    ├── api_client.py           # REST API istemcisi (requests)
    ├── giris_penceresi.py      # Ekran 1: Giriş & Kayıt
    ├── ana_pencere.py          # Sol menü ve sayfa geçişleri (QStackedWidget)
    ├── grafikler.py            # QPainter tabanlı çizgi ve çubuk grafikler
    ├── yardimcilar.py          # Tablo, kart ve arka plan iş parçacığı yardımcıları
    ├── stil.py                 # QSS arayüz stili
    └── sayfalar/
        ├── ana_panel.py        # Ekran 2: Ana Panel
        ├── portfoy.py          # Ekran 3 & 4: Portföyüm ve İşlem Ekle/Düzenle
        ├── butce.py            # Ekran 5: Gelir / Gider ve Bütçe Limitleri
        ├── piyasalar.py        # Ekran 6: Canlı Piyasalar
        ├── varlik_detay.py     # Ekran 7: Varlık Detayı ve Fiyat Grafiği
        ├── haberler.py         # Ekran 8: Canlı Haberler ve AI Analizi
        ├── sohbet.py           # Ekran 9: Graham AI Sohbet Asistanı
        ├── ayarlar.py          # Ekran 10: Ayarlar & OpenRouter
        └── abonelik.py         # Ekran 11: Abonelik Planları
```
