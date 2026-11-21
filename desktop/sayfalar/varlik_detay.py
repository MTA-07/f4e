"""Ekran 7 - Varlık Detayı: fiyat grafiği, temel göstergeler, portföydeki durum, haberler, AI analizi."""
from PyQt5.QtWidgets import (QComboBox, QDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                             QListWidget, QTextBrowser, QVBoxLayout)

from api_client import api
from grafikler import CizgiGrafik
from yardimcilar import (SEKTOR_ADLARI, arka_planda, para, renk, tablo_doldur, tablo_olustur, yuzde)

DONEMLER = [("1D", "1 Gün"), ("1W", "1 Hafta"), ("1M", "1 Ay"), ("3M", "3 Ay"), ("1Y", "1 Yıl"), ("5Y", "5 Yıl")]


class VarlikDetayPenceresi(QDialog):
    def __init__(self, sembol, parent=None):
        super().__init__(parent)
        self.sembol = sembol
        self.setWindowTitle(f"Varlık Detayı - {sembol}")
        self.resize(1000, 720)
        duzen = QVBoxLayout(self)

        ust = QHBoxLayout()
        self.lbl_ad = QLabel(sembol)
        self.lbl_ad.setObjectName("sayfaBaslik")
        self.lbl_fiyat = QLabel("")
        self.lbl_fiyat.setStyleSheet("font-size: 15pt; font-weight: bold;")
        ust.addWidget(self.lbl_ad)
        ust.addStretch()
        ust.addWidget(self.lbl_fiyat)
        ust.addWidget(QLabel("Dönem:"))
        self.cmb_donem = QComboBox()
        for kod, ad in DONEMLER:
            self.cmb_donem.addItem(ad, kod)
        self.cmb_donem.setCurrentIndex(2)
        self.cmb_donem.activated.connect(self.yenile)
        ust.addWidget(self.cmb_donem)
        duzen.addLayout(ust)

        self.grafik = CizgiGrafik()
        grp_grafik = QGroupBox("Fiyat Geçmişi")
        QVBoxLayout(grp_grafik).addWidget(self.grafik)
        duzen.addWidget(grp_grafik, 2)

        izgara = QGridLayout()
        grp_bilgi = QGroupBox("Temel Göstergeler")
        self.bilgi_duzeni = QGridLayout(grp_bilgi)
        self.bilgi_etiketleri = {}
        alanlar = [("exchange", "Borsa"), ("sector", "Sektör"), ("market_cap", "Piyasa Değeri"),
                   ("pe_ratio", "F/K"), ("pb_ratio", "PD/DD"), ("range_52w", "52 Hafta Aralık"),
                   ("daily_volume", "Günlük Hacim"), ("dividend_yield", "Temettü Verimi")]
        for i, (anahtar, ad) in enumerate(alanlar):
            self.bilgi_duzeni.addWidget(QLabel(f"<b>{ad}:</b>"), i // 2, (i % 2) * 2)
            lbl = QLabel("-")
            self.bilgi_etiketleri[anahtar] = lbl
            self.bilgi_duzeni.addWidget(lbl, i // 2, (i % 2) * 2 + 1)

        grp_port = QGroupBox("Portföylerimdeki Durum")
        self.tbl_port = tablo_olustur(["Portföy", "Miktar", "Ort. Maliyet", "Değer", "K/Z"])
        QVBoxLayout(grp_port).addWidget(self.tbl_port)

        grp_haber = QGroupBox("İlgili Haberler")
        self.lst_haber = QListWidget()
        QVBoxLayout(grp_haber).addWidget(self.lst_haber)

        grp_ai = QGroupBox("🤖 Graham AI Analizi")
        self.txt_ai = QTextBrowser()
        QVBoxLayout(grp_ai).addWidget(self.txt_ai)

        izgara.addWidget(grp_bilgi, 0, 0)
        izgara.addWidget(grp_port, 0, 1)
        izgara.addWidget(grp_haber, 1, 0)
        izgara.addWidget(grp_ai, 1, 1)
        duzen.addLayout(izgara, 3)
        self.yenile()

    def yenile(self):
        donem = self.cmb_donem.currentData()
        arka_planda(lambda: api.get(f"/assets/{self.sembol}", period=donem), self._goster)

    def _goster(self, d):
        self.lbl_ad.setText(f"{d['symbol']} · {d['name']}")
        self.lbl_fiyat.setText(f"{para(d['price'], d['currency'])}  {yuzde(d['change_pct'])}")
        self.lbl_fiyat.setStyleSheet(f"font-size: 15pt; font-weight: bold; color: {renk(d['change_pct'])}")
        seri = d.get("series", [])
        self.grafik.veri_ayarla([s["step"] for s in seri], [s["price"] for s in seri])

        for anahtar, lbl in self.bilgi_etiketleri.items():
            deger = d.get(anahtar)
            if anahtar == "sector":
                deger = SEKTOR_ADLARI.get(deger, deger)
            elif anahtar == "dividend_yield":
                deger = f"%{float(deger or 0):.2f}"
            lbl.setText(str(deger if deger not in (None, "") else "-"))

        tablo_doldur(self.tbl_port, [
            [h["portfolio_name"], f"{h['quantity']:g}", para(h["avg_cost"], d["currency"]),
             para(h["current_value"]), (para(h["unrealized_pl"]), renk(h["unrealized_pl"]))]
            for h in d.get("holdings", [])
        ])
        self.lst_haber.clear()
        for n in d.get("news", []):
            self.lst_haber.addItem(f"{n['title']}  ({n['source']})")
        if not d.get("news"):
            self.lst_haber.addItem("Bu varlıkla ilgili güncel haber bulunamadı.")

        ai = d.get("ai_analysis") or {}
        if ai.get("locked"):
            self.txt_ai.setHtml("🔒 <b>Varlık analizi mevcut planınızda kilitli.</b><br>"
                                "Pro veya Ultra plana geçerek bu özelliği açabilirsiniz.")
        else:
            self.txt_ai.setHtml((ai.get("content") or "").replace("\n", "<br>"))
