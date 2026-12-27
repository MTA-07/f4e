"""Ekran 5 - Gelir / Gider: aylık özet, kategori limitleri ve kayıt yönetimi."""
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import (QComboBox, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
                             QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QProgressBar,
                             QPushButton, QTableWidgetItem, QVBoxLayout, QWidget)

from api_client import ApiHatasi, api
from grafikler import CubukGrafik
from yardimcilar import (arka_planda, hata_goster, kart, onay_al, para, sayfa_basligi,
                         secili_veri, tablo_doldur, tablo_olustur)


class KayitPenceresi(QDialog):
    """Gelir/gider kaydı ekleme ve düzenleme formu."""

    def __init__(self, kategoriler, kayit=None, parent=None):
        super().__init__(parent)
        self.kategoriler = kategoriler
        self.setWindowTitle("Kaydı Düzenle" if kayit else "Yeni Gelir / Gider Kaydı")
        self.setMinimumWidth(380)
        form = QFormLayout(self)
        self.cmb_tur = QComboBox()
        self.cmb_tur.addItem("Gider", "EXPENSE")
        self.cmb_tur.addItem("Gelir", "INCOME")
        self.cmb_tur.currentIndexChanged.connect(self._kategorileri_doldur)
        self.cmb_kategori = QComboBox()
        self.spn_tutar = QDoubleSpinBox(decimals=2, maximum=1e12)
        self.dt_tarih = QDateEdit(QDate.currentDate(), calendarPopup=True)
        self.dt_tarih.setDisplayFormat("dd.MM.yyyy")
        self.txt_aciklama = QLineEdit()
        form.addRow("Tür:", self.cmb_tur)
        form.addRow("Kategori:", self.cmb_kategori)
        form.addRow("Tutar (₺):", self.spn_tutar)
        form.addRow("Tarih:", self.dt_tarih)
        form.addRow("Açıklama:", self.txt_aciklama)
        butonlar = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        butonlar.accepted.connect(self.accept)
        butonlar.rejected.connect(self.reject)
        form.addRow(butonlar)

        if kayit:
            self.cmb_tur.setCurrentIndex(self.cmb_tur.findData(kayit["kind"]))
        self._kategorileri_doldur()
        if kayit:
            self.cmb_kategori.setCurrentIndex(self.cmb_kategori.findData(kayit["category_id"]))
            self.spn_tutar.setValue(kayit["amount"])
            self.dt_tarih.setDate(QDate.fromString(kayit["entry_date"], "yyyy-MM-dd"))
            self.txt_aciklama.setText(kayit.get("description") or "")

    def _kategorileri_doldur(self):
        tur = self.cmb_tur.currentData()
        self.cmb_kategori.clear()
        for k in self.kategoriler:
            if k["kind"] == tur:
                self.cmb_kategori.addItem(k["name"], k["id"])

    def veriler(self):
        return {
            "kind": self.cmb_tur.currentData(),
            "category_id": self.cmb_kategori.currentData(),
            "amount": self.spn_tutar.value(),
            "entry_date": self.dt_tarih.date().toString("yyyy-MM-dd"),
            "description": self.txt_aciklama.text(),
        }


class ButceSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.kategoriler, self.kayitlar = [], {}
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("Gelir / Gider"))
        ust.addStretch()
        ust.addWidget(QLabel("Filtre:"))
        self.cmb_filtre = QComboBox()
        self.cmb_filtre.addItem("Tümü", None)
        self.cmb_filtre.addItem("Sadece Gelirler", "INCOME")
        self.cmb_filtre.addItem("Sadece Giderler", "EXPENSE")
        self.cmb_filtre.activated.connect(self.yenile)
        ust.addWidget(self.cmb_filtre)
        self.txt_ara = QLineEdit(placeholderText="Açıklamada ara...")
        self.txt_ara.returnPressed.connect(self.yenile)
        ust.addWidget(self.txt_ara)
        duzen.addLayout(ust)

        kartlar = QHBoxLayout()
        k1, self.lbl_gelir, _ = kart("Bu Ay Gelir")
        k2, self.lbl_gider, _ = kart("Bu Ay Gider")
        k3, self.lbl_net, _ = kart("Net Tasarruf")
        k4, self.lbl_oran, self.lbl_oran_alt = kart("Tasarruf Oranı")
        for k in (k1, k2, k3, k4):
            kartlar.addWidget(k)
        duzen.addLayout(kartlar)

        orta = QHBoxLayout()
        grp_limit = QGroupBox("Kategori Bütçe Limitleri (Bu Ay)")
        g1 = QVBoxLayout(grp_limit)
        self.tbl_limit = tablo_olustur(["Kategori", "Harcanan", "Limit", "Kullanım"])
        g1.addWidget(self.tbl_limit)
        grp_grafik = QGroupBox("Aylık Gelir / Gider")
        g2 = QVBoxLayout(grp_grafik)
        self.grafik = CubukGrafik()
        g2.addWidget(self.grafik)
        orta.setSpacing(14)
        self.grafik.setMinimumWidth(340)
        orta.addWidget(grp_limit, 1)
        orta.addWidget(grp_grafik, 1)
        duzen.addLayout(orta, 2)

        grp_kayit = QGroupBox("Kayıtlar")
        g3 = QVBoxLayout(grp_kayit)
        butonlar = QHBoxLayout()
        btn_ekle = QPushButton("+ Kayıt Ekle")
        btn_ekle.setObjectName("birincil")
        btn_ekle.clicked.connect(self.kayit_ekle)
        btn_duzenle = QPushButton("Düzenle")
        btn_duzenle.clicked.connect(self.kayit_duzenle)
        btn_sil = QPushButton("Sil")
        btn_sil.setObjectName("tehlike")
        btn_sil.clicked.connect(self.kayit_sil)
        for b in (btn_ekle, btn_duzenle, btn_sil):
            butonlar.addWidget(b)
        butonlar.addStretch()
        g3.addLayout(butonlar)
        self.tbl_kayit = tablo_olustur(["Tarih", "Tür", "Kategori", "Açıklama", "Tutar"])
        self.tbl_kayit.doubleClicked.connect(self.kayit_duzenle)
        g3.addWidget(self.tbl_kayit)
        duzen.addWidget(grp_kayit, 3)

    def yenile(self):
        arka_planda(lambda: api.get("/budget", kind=self.cmb_filtre.currentData(),
                                    q=self.txt_ara.text().strip()), self._goster)

    def _goster(self, d):
        self.kategoriler = d.get("categories", [])
        self.lbl_gelir.setText(para(d["total_income"]))
        self.lbl_gider.setText(para(d["total_expense"]))
        self.lbl_net.setText(para(d["net_savings"]))
        self.lbl_oran.setText(f"%{d['savings_rate_pct']:.1f}")
        self.lbl_oran_alt.setText(f"Kalan bütçe: {para(d['remaining_budget'])}")

        # Limit tablosu: son sütunda ilerleme çubuğu
        limitler = d.get("limits", [])
        tablo_doldur(self.tbl_limit, [[l["name"], para(l["spent"]), para(l["limit"]), ""] for l in limitler])
        for i, l in enumerate(limitler):
            bar = QProgressBar()
            bar.setValue(int(min(100, l["bar_pct"])))
            bar.setFormat(f"%{l['pct']:.0f}")
            if l["status"] != "OK":
                bar.setStyleSheet("QProgressBar::chunk { background: %s; }"
                                  % ("#dc2626" if l["status"] == "EXCEEDED" else "#f59e0b"))
            self.tbl_limit.setCellWidget(i, 3, bar)

        seri = d.get("monthly_series", [])
        self.grafik.veri_ayarla([s["month"] for s in seri], [
            ("Gelir", "#16a34a", [s["income"] for s in seri]),
            ("Gider", "#dc2626", [s["expense"] for s in seri]),
        ])

        kayitlar = d.get("entries", [])
        self.kayitlar = {k["id"]: k for k in kayitlar}
        tablo_doldur(self.tbl_kayit, [
            [k["entry_date"], "Gelir" if k["kind"] == "INCOME" else "Gider", k["category_name"],
             k.get("description") or "",
             (para(k["amount"]), "#16a34a" if k["kind"] == "INCOME" else "#dc2626")]
            for k in kayitlar
        ], [k["id"] for k in kayitlar])

    def kayit_ekle(self):
        pencere = KayitPenceresi(self.kategoriler, parent=self)
        if pencere.exec_():
            try:
                api.post("/budget/entries", pencere.veriler())
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def kayit_duzenle(self):
        kayit_id = secili_veri(self.tbl_kayit)
        if kayit_id is None:
            hata_goster("Lütfen düzenlenecek kaydı seçin.")
            return
        pencere = KayitPenceresi(self.kategoriler, kayit=self.kayitlar[kayit_id], parent=self)
        if pencere.exec_():
            try:
                api.put(f"/budget/entries/{kayit_id}", pencere.veriler())
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def kayit_sil(self):
        kayit_id = secili_veri(self.tbl_kayit)
        if kayit_id is None:
            hata_goster("Lütfen silinecek kaydı seçin.")
            return
        if onay_al("Seçili kayıt silinsin mi?"):
            try:
                api.delete(f"/budget/entries/{kayit_id}")
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))
