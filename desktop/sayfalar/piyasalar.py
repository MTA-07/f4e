from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QComboBox, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QVBoxLayout, QWidget)

from api_client import api
from yardimcilar import (SEKTOR_ADLARI, arka_planda, kart, para, renk, sayfa_basligi,
                         secili_veri, tablo_doldur, tablo_olustur, yuzde)

BORSALAR = [("BIST", "Borsa İstanbul"), ("ALL", "Tüm Piyasalar"), ("NASDAQ", "NASDAQ"),
            ("NYSE", "NYSE"), ("CRYPTO", "Kripto Para"), ("FOREX", "Döviz"),
            ("COMMODITY", "Emtia / Altın")]


class PiyasalarSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self._arama_zamanlayici = QTimer(self)
        self._arama_zamanlayici.setSingleShot(True)
        self._arama_zamanlayici.setInterval(380)
        self._arama_zamanlayici.timeout.connect(lambda: self.yenile())

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("Piyasalar"))
        ust.addStretch()
        self.cmb_borsa = QComboBox()
        for kod, ad in BORSALAR:
            self.cmb_borsa.addItem(ad, kod)
        self.cmb_borsa.activated.connect(lambda: self.yenile())
        ust.addWidget(self.cmb_borsa)

        self.txt_ara = QLineEdit(placeholderText="Tüm piyasalarda sembol veya şirket ara...")
        self.txt_ara.setClearButtonEnabled(True)
        self.txt_ara.setMinimumWidth(240)
        self.txt_ara.returnPressed.connect(self._hemen_ara)
        self.txt_ara.textChanged.connect(self._metin_degisti)
        ust.addWidget(self.txt_ara)

        self.btn_ara = QPushButton("Ara")
        self.btn_ara.clicked.connect(self._hemen_ara)
        ust.addWidget(self.btn_ara)

        self.btn_canli = QPushButton("⟳ Canlı Fiyatları Yenile")
        self.btn_canli.setObjectName("birincil")
        self.btn_canli.clicked.connect(lambda: self.yenile(canli=True))
        ust.addWidget(self.btn_canli)
        duzen.addLayout(ust)

        self.endeks_duzeni = QHBoxLayout()
        self.endeks_kartlari = []
        for _ in range(6):
            k, deger, alt = kart("")
            self.endeks_kartlari.append((k, k.findChild(QLabel, "kartBaslik"), deger, alt))
            self.endeks_duzeni.addWidget(k)
        duzen.addLayout(self.endeks_duzeni)

        self.grp_tum = QGroupBox("Tüm Varlıklar")
        g1 = QVBoxLayout(self.grp_tum)
        self.tbl_tum = tablo_olustur(["Sembol", "Ad", "Sektör", "Fiyat", "Günlük Değişim"])
        self.tbl_tum.doubleClicked.connect(lambda: self._detay_ac(self.tbl_tum))
        g1.addWidget(self.tbl_tum)
        self.lbl_guncelleme = QLabel("")
        self.lbl_guncelleme.setObjectName("bilgiNotu")
        g1.addWidget(self.lbl_guncelleme)
        duzen.addWidget(self.grp_tum, 3)

        alt = QHBoxLayout()
        grp_y = QGroupBox("En Çok Yükselenler")
        gy = QVBoxLayout(grp_y)
        self.tbl_yukselen = tablo_olustur(["Sembol", "Fiyat", "Değişim"])
        self.tbl_yukselen.doubleClicked.connect(lambda: self._detay_ac(self.tbl_yukselen))
        gy.addWidget(self.tbl_yukselen)
        grp_d = QGroupBox("En Çok Düşenler")
        gd = QVBoxLayout(grp_d)
        self.tbl_dusen = tablo_olustur(["Sembol", "Fiyat", "Değişim"])
        self.tbl_dusen.doubleClicked.connect(lambda: self._detay_ac(self.tbl_dusen))
        gd.addWidget(self.tbl_dusen)
        grp_s = QGroupBox("Sektör Performansı")
        gs = QVBoxLayout(grp_s)
        self.tbl_sektor = tablo_olustur(["Sektör", "Ort. Değişim"])
        gs.addWidget(self.tbl_sektor)
        for g in (grp_y, grp_d, grp_s):
            alt.addWidget(g)
        duzen.addLayout(alt, 2)

    def _metin_degisti(self, _metin):
        self._arama_zamanlayici.start()

    def _hemen_ara(self):
        self._arama_zamanlayici.stop()
        self.yenile()

    def yenile(self, canli=False):
        self.btn_canli.setEnabled(False)
        self.btn_ara.setEnabled(False)
        self.btn_canli.setText("Yükleniyor...")
        borsa = self.cmb_borsa.currentData()
        sorgu = self.txt_ara.text().strip()
        arka_planda(lambda: api.get("/markets", exchange=borsa, q=sorgu,
                                    limit=5, refresh="true" if canli else None),
                    self._goster, self._hata)

    def _hata(self, mesaj):
        self.btn_canli.setEnabled(True)
        self.btn_ara.setEnabled(True)
        self.btn_canli.setText("⟳ Canlı Fiyatları Yenile")
        from yardimcilar import hata_goster
        hata_goster(mesaj)

    def _goster(self, d):
        self.btn_canli.setEnabled(True)
        self.btn_ara.setEnabled(True)
        self.btn_canli.setText("⟳ Canlı Fiyatları Yenile")
        sorgu = self.txt_ara.text().strip()
        liste_tum = d.get("all_assets", [])
        if sorgu:
            self.grp_tum.setTitle(f"Arama Sonuçları ({len(liste_tum)} varlık)")
        else:
            self.grp_tum.setTitle("Tüm Varlıklar")

        for i, (k, baslik, deger, alt) in enumerate(self.endeks_kartlari):
            if i < len(d.get("indices", [])):
                e = d["indices"][i]
                baslik.setText(e["title"])
                deger.setText(str(e["value"]))
                alt.setText(yuzde(e["change_pct"]))
                alt.setStyleSheet(f"color: {renk(e['change_pct'])}")
                k.show()
            else:
                k.hide()

        def satir(a, tam=True):
            fiyat = para(a["price"], a["currency"])
            degisim = (yuzde(a["change_pct"]), renk(a["change_pct"]))
            if tam:
                return [a["symbol"], a["name"], SEKTOR_ADLARI.get(a["sector"], a["sector"]), fiyat, degisim]
            return [a["symbol"], fiyat, degisim]

        for tablo, liste, tam in ((self.tbl_tum, liste_tum, True),
                                  (self.tbl_yukselen, d["gainers"], False),
                                  (self.tbl_dusen, d["losers"], False)):
            tablo_doldur(tablo, [satir(a, tam) for a in liste], [a["symbol"] for a in liste])
        tablo_doldur(self.tbl_sektor, [
            [SEKTOR_ADLARI.get(s["sector"], s["sector"]), (yuzde(s["avg_change_pct"]), renk(s["avg_change_pct"]))]
            for s in d.get("sector_performance", [])
        ])
        if sorgu and not liste_tum:
            self.lbl_guncelleme.setText(f"'{sorgu}' için eşleşen varlık bulunamadı.")
        else:
            self.lbl_guncelleme.setText(f"Son güncelleme: {d.get('updated_at', '-')}  ·  "
                                        "Detay için bir satıra çift tıklayın.")

    def _detay_ac(self, tablo):
        sembol = secili_veri(tablo)
        if sembol:
            from sayfalar.varlik_detay import VarlikDetayPenceresi
            VarlikDetayPenceresi(sembol, self).exec_()
