"""Ekran 1 - Giriş / Kayıt penceresi."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QDialog, QFormLayout, QLabel, QLineEdit, QPushButton,
                             QTabWidget, QVBoxLayout, QWidget)

from api_client import ApiHatasi, api
from yardimcilar import hata_goster


class GirisPenceresi(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("F4E - Giriş")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setFixedSize(470, 470)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(26, 22, 26, 20)
        duzen.setSpacing(10)
        baslik = QLabel("F4E")
        baslik.setAlignment(Qt.AlignCenter)
        baslik.setStyleSheet("font-size: 28pt; font-weight: bold; color: #2563eb;")
        alt = QLabel("Yapay Zekâ Destekli Kişisel Finans ve Yatırım Takibi")
        alt.setAlignment(Qt.AlignCenter)
        alt.setWordWrap(True)
        alt.setStyleSheet("color: #64748b; font-size: 9.5pt; padding: 0 6px 4px 6px;")
        duzen.addWidget(baslik)
        duzen.addWidget(alt)

        sekmeler = QTabWidget()
        sekmeler.addTab(self._giris_sekmesi(), "Giriş Yap")
        sekmeler.addTab(self._kayit_sekmesi(), "Kayıt Ol")
        duzen.addWidget(sekmeler)

        not_ = QLabel("Demo hesap: demo@f4e.app / demo1234")
        not_.setObjectName("bilgiNotu")
        not_.setAlignment(Qt.AlignCenter)
        duzen.addWidget(not_)

    def _giris_sekmesi(self):
        w = QWidget()
        form = QFormLayout(w)
        form.setContentsMargins(14, 16, 14, 12)
        form.setVerticalSpacing(11)
        form.setHorizontalSpacing(12)
        self.txt_email = QLineEdit("demo@f4e.app")
        self.txt_sifre = QLineEdit("demo1234")
        self.txt_sifre.setEchoMode(QLineEdit.Password)
        self.txt_sifre.returnPressed.connect(self.giris_yap)
        btn = QPushButton("Giriş Yap")
        btn.setObjectName("birincil")
        btn.clicked.connect(self.giris_yap)
        form.addRow("E-posta:", self.txt_email)
        form.addRow("Şifre:", self.txt_sifre)
        form.addRow(btn)
        return w

    def _kayit_sekmesi(self):
        w = QWidget()
        form = QFormLayout(w)
        form.setContentsMargins(14, 16, 14, 12)
        form.setVerticalSpacing(11)
        form.setHorizontalSpacing(12)
        self.txt_k_ad = QLineEdit()
        self.txt_k_email = QLineEdit()
        self.txt_k_sifre = QLineEdit()
        self.txt_k_sifre2 = QLineEdit()
        for t in (self.txt_k_sifre, self.txt_k_sifre2):
            t.setEchoMode(QLineEdit.Password)
        btn = QPushButton("Hesap Oluştur")
        btn.setObjectName("birincil")
        btn.clicked.connect(self.kayit_ol)
        form.addRow("Ad Soyad:", self.txt_k_ad)
        form.addRow("E-posta:", self.txt_k_email)
        form.addRow("Şifre:", self.txt_k_sifre)
        form.addRow("Şifre (tekrar):", self.txt_k_sifre2)
        form.addRow(btn)
        return w

    def giris_yap(self):
        try:
            api.giris_yap(self.txt_email.text().strip(), self.txt_sifre.text())
            self.accept()
        except ApiHatasi as e:
            hata_goster(str(e))

    def kayit_ol(self):
        try:
            api.kayit_ol(self.txt_k_ad.text().strip(), self.txt_k_email.text().strip(),
                         self.txt_k_sifre.text(), self.txt_k_sifre2.text())
            self.accept()
        except ApiHatasi as e:
            hata_goster(str(e))
