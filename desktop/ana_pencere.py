"""
Ana pencere: Solda menü, sağda seçilen ekran (QStackedWidget).
Her sayfa sınıfının bir yenile() metodu vardır; sayfa açıldığında çağrılır.
"""
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (QFrame, QHBoxLayout, QLabel, QListWidget, QMainWindow, QPushButton,
                             QStackedWidget, QVBoxLayout, QWidget)

from api_client import api
from sayfalar.abonelik import AbonelikSayfasi
from sayfalar.ana_panel import AnaPanelSayfasi
from sayfalar.ayarlar import AyarlarSayfasi
from sayfalar.butce import ButceSayfasi
from sayfalar.haberler import HaberlerSayfasi
from sayfalar.piyasalar import PiyasalarSayfasi
from sayfalar.portfoy import PortfoySayfasi
from sayfalar.sohbet import SohbetSayfasi


class AnaPencere(QMainWindow):
    cikis_istendi = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("F4E - Kişisel Finans ve Yatırım Takibi")
        self.resize(1280, 800)
        self.setMinimumSize(960, 640)

        merkez = QWidget()
        self.setCentralWidget(merkez)
        ana = QHBoxLayout(merkez)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(0)

        # ---------- Sol menü ----------
        sol = QWidget()
        sol.setObjectName("solPanel")
        sol.setFixedWidth(232)
        sol_duzen = QVBoxLayout(sol)
        sol_duzen.setContentsMargins(0, 0, 0, 0)
        sol_duzen.setSpacing(2)

        logo = QLabel("F4E")
        logo.setObjectName("logo")
        logo_alt = QLabel("Kişisel Finans & Yatırım")
        logo_alt.setObjectName("logoAlt")

        ayirici = QFrame()
        ayirici.setObjectName("solAyirici")
        ayirici.setFrameShape(QFrame.HLine)

        self.menu = QListWidget()
        self.menu.setObjectName("yanMenu")
        self.menu.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.menu.setSpacing(2)

        self.kullanici_etiketi = QLabel()
        self.kullanici_etiketi.setObjectName("kullaniciKutusu")
        self.kullanici_etiketi.setWordWrap(True)

        btn_cikis = QPushButton("Çıkış Yap")
        btn_cikis.setObjectName("cikisBtn")
        btn_cikis.setCursor(Qt.PointingHandCursor)
        btn_cikis.clicked.connect(self.cikis_istendi.emit)

        for w in (logo, logo_alt, ayirici, self.menu, self.kullanici_etiketi, btn_cikis):
            sol_duzen.addWidget(w)

        # ---------- Sayfalar ----------
        self.yigin = QStackedWidget()
        self.sayfalar = [
            ("Ana Panel", AnaPanelSayfasi()),
            ("Portföyüm", PortfoySayfasi()),
            ("Gelir / Gider", ButceSayfasi()),
            ("Piyasalar", PiyasalarSayfasi()),
            ("Haberler", HaberlerSayfasi()),
            ("Graham AI", SohbetSayfasi()),
            ("Abonelik Planları", AbonelikSayfasi()),
            ("Ayarlar", AyarlarSayfasi()),
        ]
        for ad, sayfa in self.sayfalar:
            self.menu.addItem(ad)
            self.yigin.addWidget(sayfa)
            # Plan değişince / profil güncellenince kullanıcı kutusunu tazele
            if hasattr(sayfa, "kullanici_degisti"):
                sayfa.kullanici_degisti.connect(self.kullanici_bilgisini_guncelle)
            if hasattr(sayfa, "cikis_istendi"):
                sayfa.cikis_istendi.connect(self.cikis_istendi.emit)

        self.menu.currentRowChanged.connect(self.sayfa_degistir)
        ana.addWidget(sol)
        ana.addWidget(self.yigin, 1)

        self.kullanici_bilgisini_guncelle()
        self.menu.setCurrentRow(0)

    def sayfa_degistir(self, indeks):
        self.yigin.setCurrentIndex(indeks)
        self.sayfalar[indeks][1].yenile()

    def kullanici_bilgisini_guncelle(self):
        try:
            k = api.kullaniciyi_yenile()
        except Exception:  # noqa: BLE001
            k = api.kullanici or {}
        ad = k.get("full_name", "")
        eposta = k.get("email", "")
        plan = k.get("subscription_plan", "FREE")
        self.kullanici_etiketi.setText(f"{ad}\n{eposta}\nPlan: {plan}")