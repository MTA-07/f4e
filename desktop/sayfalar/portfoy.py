"""Ekran 3 & 4 - Portföyüm: pozisyonlar, işlem geçmişi, işlem ekleme/düzenleme/silme."""
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import (QComboBox, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
                             QFormLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
                             QLineEdit, QPushButton, QVBoxLayout, QWidget)

from api_client import ApiHatasi, api
from yardimcilar import (SEKTOR_ADLARI, TUR_ADLARI, arka_planda, hata_goster, kart, onay_al, para,
                         renk, sayfa_basligi, secili_veri, tablo_doldur, tablo_olustur, yuzde)


class IslemPenceresi(QDialog):
    """Ekran 4 - Yeni işlem ekleme / mevcut işlemi düzenleme formu."""

    def __init__(self, katalog, islem=None, parent=None):
        super().__init__(parent)
        self.katalog = {k["symbol"]: k for k in katalog}
        self.setWindowTitle("İşlemi Düzenle" if islem else "Yeni İşlem Ekle")
        self.setMinimumWidth(420)
        form = QFormLayout(self)

        self.cmb_sembol = QComboBox()
        for k in katalog:
            self.cmb_sembol.addItem(f"{k['symbol']} - {k['name']}", k["symbol"])
        self.cmb_sembol.currentIndexChanged.connect(self._fiyat_doldur)
        self.cmb_tur = QComboBox()
        self.cmb_tur.addItem("Alış (BUY)", "BUY")
        self.cmb_tur.addItem("Satış (SELL)", "SELL")
        self.spn_miktar = QDoubleSpinBox(decimals=6, maximum=1e12)
        self.spn_fiyat = QDoubleSpinBox(decimals=4, maximum=1e12)
        self.spn_komisyon = QDoubleSpinBox(decimals=2, maximum=1e9)
        self.dt_tarih = QDateEdit(QDate.currentDate(), calendarPopup=True)
        self.dt_tarih.setDisplayFormat("dd.MM.yyyy")
        self.txt_not = QLineEdit()

        form.addRow("Varlık:", self.cmb_sembol)
        form.addRow("İşlem Türü:", self.cmb_tur)
        form.addRow("Miktar:", self.spn_miktar)
        form.addRow("Birim Fiyat:", self.spn_fiyat)
        form.addRow("Komisyon:", self.spn_komisyon)
        form.addRow("Tarih:", self.dt_tarih)
        form.addRow("Not:", self.txt_not)
        butonlar = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        butonlar.accepted.connect(self.accept)
        butonlar.rejected.connect(self.reject)
        form.addRow(butonlar)

        if islem:  # düzenleme modu
            self.cmb_sembol.setCurrentIndex(self.cmb_sembol.findData(islem["symbol"]))
            self.cmb_sembol.setEnabled(False)
            self.cmb_tur.setCurrentIndex(self.cmb_tur.findData(islem["tx_type"]))
            self.spn_miktar.setValue(islem["quantity"])
            self.spn_fiyat.setValue(islem["unit_price"])
            self.spn_komisyon.setValue(islem["commission"])
            self.dt_tarih.setDate(QDate.fromString(islem["tx_date"], "yyyy-MM-dd"))
            self.txt_not.setText(islem.get("note") or "")
        else:
            self._fiyat_doldur()

    def _fiyat_doldur(self):
        k = self.katalog.get(self.cmb_sembol.currentData())
        if k:
            self.spn_fiyat.setValue(float(k.get("price") or 0))

    def veriler(self):
        return {
            "symbol": self.cmb_sembol.currentData(),
            "tx_type": self.cmb_tur.currentData(),
            "quantity": self.spn_miktar.value(),
            "unit_price": self.spn_fiyat.value(),
            "commission": self.spn_komisyon.value(),
            "tx_date": self.dt_tarih.date().toString("yyyy-MM-dd"),
            "note": self.txt_not.text(),
        }


class PortfoySayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.portfoy_id = None
        self.katalog = []
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("Portföyüm"))
        ust.addStretch()
        ust.addWidget(QLabel("Portföy:"))
        self.cmb_portfoy = QComboBox()
        self.cmb_portfoy.setMinimumWidth(180)
        self.cmb_portfoy.activated.connect(self._portfoy_secildi)
        ust.addWidget(self.cmb_portfoy)
        btn_yeni_p = QPushButton("+ Yeni Portföy")
        btn_yeni_p.clicked.connect(self.portfoy_olustur)
        ust.addWidget(btn_yeni_p)
        duzen.addLayout(ust)

        kartlar = QHBoxLayout()
        k1, self.lbl_deger, _ = kart("Toplam Değer")
        k2, self.lbl_maliyet, _ = kart("Toplam Maliyet")
        k3, self.lbl_kz, self.lbl_kz_alt = kart("Gerçekleşmemiş K/Z")
        k4, self.lbl_rkz, _ = kart("Gerçekleşmiş K/Z")
        for k in (k1, k2, k3, k4):
            kartlar.addWidget(k)
        duzen.addLayout(kartlar)

        grp_poz = QGroupBox("Pozisyonlar")
        g1 = QVBoxLayout(grp_poz)
        self.tbl_poz = tablo_olustur(["Sembol", "Ad", "Tür", "Sektör", "Miktar", "Ort. Maliyet",
                                      "Güncel Fiyat", "Değer", "K/Z", "K/Z %", "Ağırlık"])
        self.tbl_poz.doubleClicked.connect(self._varlik_detayi_ac)
        g1.addWidget(self.tbl_poz)
        ipucu = QLabel("İpucu: Bir pozisyona çift tıklayarak varlık detayını açabilirsiniz.")
        ipucu.setObjectName("bilgiNotu")
        g1.addWidget(ipucu)
        duzen.addWidget(grp_poz, 3)

        grp_islem = QGroupBox("İşlem Geçmişi")
        g2 = QVBoxLayout(grp_islem)
        butonlar = QHBoxLayout()
        btn_ekle = QPushButton("+ İşlem Ekle")
        btn_ekle.setObjectName("birincil")
        btn_ekle.clicked.connect(self.islem_ekle)
        btn_duzenle = QPushButton("Düzenle")
        btn_duzenle.clicked.connect(self.islem_duzenle)
        btn_sil = QPushButton("Sil")
        btn_sil.setObjectName("tehlike")
        btn_sil.clicked.connect(self.islem_sil)
        for b in (btn_ekle, btn_duzenle, btn_sil):
            butonlar.addWidget(b)
        butonlar.addStretch()
        g2.addLayout(butonlar)
        self.tbl_islem = tablo_olustur(["Tarih", "Tür", "Sembol", "Miktar", "Birim Fiyat",
                                        "Komisyon", "Toplam", "Not"])
        self.tbl_islem.doubleClicked.connect(self.islem_duzenle)
        g2.addWidget(self.tbl_islem)
        duzen.addWidget(grp_islem, 2)

    # ---------------- Veri yükleme ----------------
    def _portfoy_secildi(self):
        self.portfoy_id = self.cmb_portfoy.currentData()
        self.yenile()

    def yenile(self):
        arka_planda(lambda: api.get("/portfolios", portfolio_id=self.portfoy_id), self._goster)

    def _goster(self, d):
        self.katalog = d.get("catalog", [])
        self.portfoy_id = d["portfolio"]["id"]
        pb = d.get("base_currency", "TRY")
        self.cmb_portfoy.clear()
        for p in d["portfolios"]:
            self.cmb_portfoy.addItem(p["name"], p["id"])
        self.cmb_portfoy.setCurrentIndex(max(0, self.cmb_portfoy.findData(self.portfoy_id)))

        self.lbl_deger.setText(para(d["total_value"], pb))
        self.lbl_maliyet.setText(para(d["total_cost"], pb))
        self.lbl_kz.setText(para(d["unrealized_pl"], pb))
        self.lbl_kz_alt.setText(yuzde(d["unrealized_pl_pct"]))
        self.lbl_kz_alt.setStyleSheet(f"color: {renk(d['unrealized_pl'])}")
        self.lbl_rkz.setText(para(d["realized_pl"], pb))

        pozlar = d["positions"]
        tablo_doldur(self.tbl_poz, [
            [p["symbol"], p["name"], TUR_ADLARI.get(p["asset_type"], p["asset_type"]),
             SEKTOR_ADLARI.get(p["sector"], p["sector"]), f"{p['quantity']:g}",
             para(p["avg_cost"], p["currency"]), para(p["current_price"], p["currency"]),
             para(p["current_value_base"], pb),
             (para(p["unrealized_pl_base"], pb), renk(p["unrealized_pl_base"])),
             (yuzde(p["unrealized_pl_pct"]), renk(p["unrealized_pl_pct"])),
             f"%{p['weight_pct']:.1f}"]
            for p in pozlar
        ], [p["symbol"] for p in pozlar])

        islemler = d["transactions"]
        tablo_doldur(self.tbl_islem, [
            [t["tx_date"], "Alış" if t["tx_type"] == "BUY" else "Satış", t["symbol"],
             f"{t['quantity']:g}", para(t["unit_price"], t["currency"]),
             para(t["commission"], t["currency"]), para(t["total"], t["currency"]), t.get("note") or ""]
            for t in islemler
        ], [t["id"] for t in islemler])

    # ---------------- İşlemler ----------------
    def portfoy_olustur(self):
        ad, ok = QInputDialog.getText(self, "Yeni Portföy", "Portföy adı:")
        if ok and ad.strip():
            try:
                p = api.post("/portfolios", {"name": ad.strip(), "description": ""})
                self.portfoy_id = p["id"]
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def islem_ekle(self):
        pencere = IslemPenceresi(self.katalog, parent=self)
        if pencere.exec_():
            veri = pencere.veriler()
            veri["portfolio_id"] = self.portfoy_id
            try:
                api.post("/portfolios/transactions", veri)
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def islem_duzenle(self):
        tx_id = secili_veri(self.tbl_islem)
        if tx_id is None:
            hata_goster("Lütfen düzenlenecek işlemi seçin.")
            return
        try:
            islem = api.get(f"/portfolios/transactions/{tx_id}")
        except ApiHatasi as e:
            hata_goster(str(e))
            return
        pencere = IslemPenceresi(self.katalog, islem=islem, parent=self)
        if pencere.exec_():
            veri = pencere.veriler()
            veri.pop("symbol")
            try:
                api.put(f"/portfolios/transactions/{tx_id}", veri)
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def islem_sil(self):
        tx_id = secili_veri(self.tbl_islem)
        if tx_id is None:
            hata_goster("Lütfen silinecek işlemi seçin.")
            return
        if onay_al("Seçili işlem silinsin mi?"):
            try:
                api.delete(f"/portfolios/transactions/{tx_id}")
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def _varlik_detayi_ac(self):
        sembol = secili_veri(self.tbl_poz)
        if sembol and sembol != "TRY":
            from sayfalar.varlik_detay import VarlikDetayPenceresi
            VarlikDetayPenceresi(sembol, self).exec_()
