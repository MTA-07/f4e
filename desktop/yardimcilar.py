"""
Arayüzde ortak kullanılan yardımcılar:
- arka_planda(): Yavaş API isteklerini (canlı fiyat, haber, AI) arayüzü dondurmadan çalıştırır.
- Biçimlendirme fonksiyonları (para, yüzde) ve tablo doldurma yardımcıları.
"""
from PyQt5.QtCore import QObject, QRunnable, QThreadPool, Qt, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (QApplication, QFrame, QHeaderView, QLabel, QMessageBox,
                             QTableWidget, QTableWidgetItem, QVBoxLayout)

YESIL = "#15803d"
KIRMIZI = "#dc2626"

TUR_ADLARI = {
    "BIST_STOCK": "BIST Hisse", "US_STOCK": "ABD Hisse", "CRYPTO": "Kripto",
    "FOREX": "Döviz", "COMMODITY": "Emtia", "CASH": "Nakit", "FUND": "Fon",
}
SEKTOR_ADLARI = {
    "banking": "Bankacılık", "defense": "Savunma", "transport": "Ulaştırma",
    "technology": "Teknoloji", "energy": "Enerji", "retail": "Perakende",
    "metals": "Metal", "automotive": "Otomotiv", "chemicals": "Kimya",
    "durables": "Dayanıklı Tüketim", "holding": "Holding", "telecom": "Telekom",
    "crypto": "Kripto", "currency": "Döviz", "commodity": "Emtia", "none": "-",
}
ETKI_ADLARI = {"POSITIVE": "Olumlu", "NEUTRAL": "Nötr", "NEGATIVE": "Olumsuz"}


# -------------------- Biçimlendirme --------------------
def para(deger, birim="TRY"):
    simge = {"TRY": "₺", "USD": "$", "EUR": "€"}.get(birim, birim + " ")
    try:
        metin = f"{float(deger):,.2f}"
    except (TypeError, ValueError):
        return "-"
    # Türkçe biçim: 1.234,56
    metin = metin.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{simge} {metin}"


def yuzde(deger):
    try:
        return f"%{float(deger):+.2f}"
    except (TypeError, ValueError):
        return "-"


def renk(deger):
    try:
        return YESIL if float(deger) >= 0 else KIRMIZI
    except (TypeError, ValueError):
        return "#334155"


def _sayisal_metin_mi(metin):
    s = str(metin).strip()
    if not s or s == "-":
        return False
    return s[0] in ("₺", "$", "€", "%", "+", "-") or s[0].isdigit()


# -------------------- Arka plan iş parçacığı --------------------
class _Sinyaller(QObject):
    bitti = pyqtSignal(object)
    hata = pyqtSignal(str)


class _Gorev(QRunnable):
    def __init__(self, fonksiyon):
        super().__init__()
        self.fonksiyon = fonksiyon
        self.sinyaller = _Sinyaller()

    def run(self):
        try:
            sonuc = self.fonksiyon()
        except Exception as exc:  # noqa: BLE001
            self.sinyaller.hata.emit(str(exc))
            return
        self.sinyaller.bitti.emit(sonuc)


_aktif_gorevler = set()


def arka_planda(fonksiyon, basarili, hata=None):
    """fonksiyon()'u ayrı bir iş parçacığında çalıştırır, sonucu ana iş parçacığına iletir."""
    gorev = _Gorev(fonksiyon)
    _aktif_gorevler.add(gorev)

    def _bitir(sonuc):
        _aktif_gorevler.discard(gorev)
        basarili(sonuc)

    def _hata(mesaj):
        _aktif_gorevler.discard(gorev)
        if hata:
            hata(mesaj)
        else:
            hata_goster(mesaj)

    gorev.sinyaller.bitti.connect(_bitir)
    gorev.sinyaller.hata.connect(_hata)
    QThreadPool.globalInstance().start(gorev)


# -------------------- Mesaj kutuları --------------------
def hata_goster(mesaj):
    QMessageBox.warning(QApplication.activeWindow(), "F4E - Uyarı", mesaj)


def bilgi_goster(mesaj):
    QMessageBox.information(QApplication.activeWindow(), "F4E", mesaj)


def onay_al(mesaj):
    cevap = QMessageBox.question(QApplication.activeWindow(), "F4E - Onay", mesaj,
                                 QMessageBox.Yes | QMessageBox.No)
    return cevap == QMessageBox.Yes


# -------------------- Widget yardımcıları --------------------
def tablo_olustur(basliklar):
    t = QTableWidget(0, len(basliklar))
    t.setHorizontalHeaderLabels(basliklar)
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    t.setSelectionBehavior(QTableWidget.SelectRows)
    t.setSelectionMode(QTableWidget.SingleSelection)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(34)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.horizontalHeader().setHighlightSections(False)
    return t


def tablo_doldur(tablo, satirlar, veri_listesi=None):
    """satirlar: her biri hücre listesi olan liste. Hücre (metin, renk) tuple'ı da olabilir.
    veri_listesi verilirse her satırın ilk hücresine UserRole olarak eklenir (ör. kayıt id)."""
    tablo.setRowCount(0)
    for i, satir in enumerate(satirlar):
        tablo.insertRow(i)
        for j, hucre in enumerate(satir):
            metin, hucre_rengi = (hucre if isinstance(hucre, tuple) else (hucre, None))
            item = QTableWidgetItem(str(metin))
            if j > 0 and _sayisal_metin_mi(metin):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            else:
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            if hucre_rengi:
                item.setForeground(QColor(hucre_rengi))
            if j == 0 and veri_listesi is not None:
                item.setData(Qt.UserRole, veri_listesi[i])
            tablo.setItem(i, j, item)


def secili_veri(tablo):
    satir = tablo.currentRow()
    if satir < 0:
        return None
    return tablo.item(satir, 0).data(Qt.UserRole)


def kart(baslik):
    """Ana panelde kullanılan özet kartı. (frame, değer etiketi, alt etiket) döner."""
    cerceve = QFrame()
    cerceve.setObjectName("kart")
    cerceve.setMinimumHeight(102)
    duzen = QVBoxLayout(cerceve)
    duzen.setContentsMargins(16, 14, 16, 14)
    duzen.setSpacing(6)
    lbl_baslik = QLabel(baslik)
    lbl_baslik.setObjectName("kartBaslik")
    lbl_deger = QLabel("-")
    lbl_deger.setObjectName("kartDeger")
    lbl_alt = QLabel("")
    lbl_alt.setObjectName("kartAlt")
    lbl_alt.setWordWrap(True)
    for w in (lbl_baslik, lbl_deger, lbl_alt):
        duzen.addWidget(w)
    duzen.addStretch()
    return cerceve, lbl_deger, lbl_alt


def sayfa_basligi(metin):
    lbl = QLabel(metin)
    lbl.setObjectName("sayfaBaslik")
    return lbl