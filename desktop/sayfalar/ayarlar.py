"""Ekran 10 - Ayarlar: profil, şifre, OpenRouter API anahtarı, bütçe kategorileri ve örnek veri."""
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QGridLayout, QGroupBox,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget)

from api_client import ApiHatasi, api
from yardimcilar import (arka_planda, bilgi_goster, hata_goster, onay_al, para, sayfa_basligi,
                         secili_veri, tablo_doldur, tablo_olustur)


class AyarlarSayfasi(QWidget):
    kullanici_degisti = pyqtSignal()
    cikis_istendi = pyqtSignal()

    def __init__(self):
        super().__init__()
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.addWidget(sayfa_basligi("⚙️ Ayarlar"))

        izgara = QGridLayout()
        izgara.addWidget(self._profil_grubu(), 0, 0)
        izgara.addWidget(self._openrouter_grubu(), 0, 1)
        izgara.addWidget(self._sifre_grubu(), 1, 0)
        izgara.addWidget(self._kategori_grubu(), 1, 1)
        duzen.addLayout(izgara, 1)

        alt = QHBoxLayout()
        btn_ornek = QPushButton("📦 Örnek Verileri Yükle")
        btn_ornek.clicked.connect(self.ornek_veri_yukle)
        btn_sil = QPushButton("🗑️ Hesabımı Sil")
        btn_sil.setObjectName("tehlike")
        btn_sil.clicked.connect(self.hesap_sil)
        alt.addWidget(btn_ornek)
        alt.addStretch()
        alt.addWidget(btn_sil)
        duzen.addLayout(alt)

    # ---------------- Gruplar ----------------
    def _profil_grubu(self):
        grp = QGroupBox("Profil Bilgileri")
        form = QFormLayout(grp)
        self.txt_ad = QLineEdit()
        self.txt_email = QLineEdit()
        self.cmb_pb = QComboBox()
        self.cmb_pb.addItems(["TRY", "USD"])
        btn = QPushButton("Profili Kaydet")
        btn.setObjectName("birincil")
        btn.clicked.connect(self.profil_kaydet)
        form.addRow("Ad Soyad:", self.txt_ad)
        form.addRow("E-posta:", self.txt_email)
        form.addRow("Baz Para Birimi:", self.cmb_pb)
        form.addRow(btn)
        return grp

    def _openrouter_grubu(self):
        grp = QGroupBox("🤖 OpenRouter Yapay Zekâ Bağlantısı")
        form = QFormLayout(grp)
        self.lbl_or_durum = QLabel("-")
        self.txt_or_key = QLineEdit(placeholderText="sk-or-v1-... (değiştirmek için girin)")
        self.txt_or_key.setEchoMode(QLineEdit.Password)
        self.cmb_or_model = QComboBox()
        btn = QPushButton("OpenRouter Ayarlarını Kaydet")
        btn.setObjectName("birincil")
        btn.clicked.connect(self.openrouter_kaydet)
        form.addRow("Durum:", self.lbl_or_durum)
        form.addRow("API Anahtarı:", self.txt_or_key)
        form.addRow("Model:", self.cmb_or_model)
        form.addRow(btn)
        return grp

    def _sifre_grubu(self):
        grp = QGroupBox("Şifre Değiştir")
        form = QFormLayout(grp)
        self.txt_eski = QLineEdit(echoMode=QLineEdit.Password)
        self.txt_yeni = QLineEdit(echoMode=QLineEdit.Password)
        self.txt_yeni2 = QLineEdit(echoMode=QLineEdit.Password)
        btn = QPushButton("Şifreyi Güncelle")
        btn.clicked.connect(self.sifre_degistir)
        form.addRow("Mevcut Şifre:", self.txt_eski)
        form.addRow("Yeni Şifre:", self.txt_yeni)
        form.addRow("Yeni Şifre (Tekrar):", self.txt_yeni2)
        form.addRow(btn)
        return grp

    def _kategori_grubu(self):
        grp = QGroupBox("Bütçe Kategorileri")
        v = QVBoxLayout(grp)
        self.tbl_kat = tablo_olustur(["Ad", "Tür", "Aylık Limit", "Kayıt"])
        v.addWidget(self.tbl_kat)
        alt = QHBoxLayout()
        self.txt_kat_ad = QLineEdit(placeholderText="Kategori adı")
        self.cmb_kat_tur = QComboBox()
        self.cmb_kat_tur.addItem("Gider", "EXPENSE")
        self.cmb_kat_tur.addItem("Gelir", "INCOME")
        self.spn_kat_limit = QDoubleSpinBox(decimals=0, maximum=1e9, prefix="Limit: ₺ ")
        btn_ekle = QPushButton("+ Ekle")
        btn_ekle.clicked.connect(self.kategori_ekle)
        btn_sil = QPushButton("Sil")
        btn_sil.setObjectName("tehlike")
        btn_sil.clicked.connect(self.kategori_sil)
        for w in (self.txt_kat_ad, self.cmb_kat_tur, self.spn_kat_limit, btn_ekle, btn_sil):
            alt.addWidget(w)
        v.addLayout(alt)
        return grp

    # ---------------- Veri yükleme ----------------
    def yenile(self):
        arka_planda(lambda: (api.kullaniciyi_yenile(), api.get("/plans"), api.get("/budget")),
                    self._goster)

    def _goster(self, veri):
        k, plan, butce = veri
        self.txt_ad.setText(k.get("full_name", ""))
        self.txt_email.setText(k.get("email", ""))
        self.cmb_pb.setCurrentText(k.get("base_currency", "TRY"))

        or_cfg = plan.get("openrouter", {})
        bagli = or_cfg.get("connected")
        self.lbl_or_durum.setText(f"✅ Bağlı ({or_cfg.get('masked_key')})" if bagli else "⚪ Bağlı değil (yerleşik motor aktif)")
        self.cmb_or_model.clear()
        for m in or_cfg.get("available_models", []):
            self.cmb_or_model.addItem(m["name"], m["id"])
        self.cmb_or_model.setCurrentIndex(max(0, self.cmb_or_model.findData(or_cfg.get("model"))))

        kategoriler = butce.get("categories", [])
        tablo_doldur(self.tbl_kat, [
            [c["name"], "Gelir" if c["kind"] == "INCOME" else "Gider",
             para(c["monthly_limit"]) if c["kind"] == "EXPENSE" else "-", c["entry_count"]]
            for c in kategoriler
        ], [c["id"] for c in kategoriler])

    # ---------------- Aksiyonlar ----------------
    def profil_kaydet(self):
        try:
            api.put("/settings/profile", {
                "full_name": self.txt_ad.text().strip(),
                "email": self.txt_email.text().strip(),
                "preferred_language": "tr",
                "base_currency": self.cmb_pb.currentText(),
            })
            self.kullanici_degisti.emit()
            bilgi_goster("Profil bilgileri güncellendi.")
        except ApiHatasi as e:
            hata_goster(str(e))

    def openrouter_kaydet(self):
        try:
            api.post("/settings/openrouter", {
                "api_key": self.txt_or_key.text().strip(),
                "model": self.cmb_or_model.currentData(),
            })
            self.txt_or_key.clear()
            bilgi_goster("OpenRouter ayarları kaydedildi.")
            self.yenile()
        except ApiHatasi as e:
            hata_goster(str(e))

    def sifre_degistir(self):
        try:
            api.post("/settings/password", {
                "current_password": self.txt_eski.text(),
                "new_password": self.txt_yeni.text(),
                "new_password_confirm": self.txt_yeni2.text(),
            })
            for t in (self.txt_eski, self.txt_yeni, self.txt_yeni2):
                t.clear()
            bilgi_goster("Şifreniz güncellendi.")
        except ApiHatasi as e:
            hata_goster(str(e))

    def kategori_ekle(self):
        try:
            api.post("/settings/categories", {
                "name": self.txt_kat_ad.text().strip(),
                "kind": self.cmb_kat_tur.currentData(),
                "monthly_limit": self.spn_kat_limit.value(),
            })
            self.txt_kat_ad.clear()
            self.yenile()
        except ApiHatasi as e:
            hata_goster(str(e))

    def kategori_sil(self):
        kat_id = secili_veri(self.tbl_kat)
        if kat_id is None:
            hata_goster("Lütfen silinecek kategoriyi seçin.")
            return
        if onay_al("Seçili kategori silinsin mi?"):
            try:
                api.delete(f"/settings/categories/{kat_id}")
                self.yenile()
            except ApiHatasi as e:
                hata_goster(str(e))

    def ornek_veri_yukle(self):
        try:
            api.post("/settings/seed")
            bilgi_goster("Örnek portföy ve bütçe verileri yüklendi.")
        except ApiHatasi as e:
            hata_goster(str(e))

    def hesap_sil(self):
        if onay_al("Hesabınız ve tüm verileriniz kalıcı olarak silinecek. Emin misiniz?"):
            try:
                api.delete("/settings/account")
                self.cikis_istendi.emit()
            except ApiHatasi as e:
                hata_goster(str(e))
