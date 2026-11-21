"""Ekran 11 - Abonelik Planları: Free, Basic, High, Pro, Ultra plan kartları ve simüle ödeme."""
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QComboBox, QFrame, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
                             QPushButton, QVBoxLayout, QWidget)

from api_client import ApiHatasi, api
from yardimcilar import (arka_planda, bilgi_goster, hata_goster, para, sayfa_basligi,
                         tablo_doldur, tablo_olustur)


class AbonelikSayfasi(QWidget):
    kullanici_degisti = pyqtSignal()

    def __init__(self):
        super().__init__()
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("⭐ Abonelik Planları"))
        ust.addStretch()
        self.lbl_mevcut = QLabel("")
        ust.addWidget(self.lbl_mevcut)
        ust.addWidget(QLabel("Faturalama:"))
        self.cmb_donem = QComboBox()
        self.cmb_donem.addItem("Aylık", "MONTHLY")
        self.cmb_donem.addItem("Yıllık (%20 İndirimli)", "YEARLY")
        self.cmb_donem.activated.connect(self.yenile)
        ust.addWidget(self.cmb_donem)
        duzen.addLayout(ust)

        self.kart_duzeni = QHBoxLayout()
        duzen.addLayout(self.kart_duzeni, 2)

        grp_gecmis = QGroupBox("Abonelik ve Ödeme Geçmişi")
        gg = QVBoxLayout(grp_gecmis)
        self.tbl_gecmis = tablo_olustur(["Tarih", "Plan", "Periyot", "Ödenen Tutar", "Kart (Son 4)"])
        gg.addWidget(self.tbl_gecmis)
        duzen.addWidget(grp_gecmis, 1)

    def yenile(self):
        arka_planda(lambda: api.get("/plans"), self._goster)

    def _goster(self, d):
        mevcut = d["current_plan"]
        bitis = d.get("expires_at")
        self.lbl_mevcut.setText(f"Aktif Plan: {mevcut['name_tr']}" + (f" (Bitiş: {bitis})" if bitis else ""))

        # Önceki kartları temizle
        while self.kart_duzeni.count():
            item = self.kart_duzeni.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        yillik = self.cmb_donem.currentData() == "YEARLY"
        tum_planlar = [d["free_plan"]] + d.get("plans", [])
        for p in tum_planlar:
            cerceve = QFrame()
            cerceve.setObjectName("kart")
            kd = QVBoxLayout(cerceve)
            baslik = QLabel(f"<b>{p['name_tr']}</b><br><small style='color:#64748b'>{p['badge_tr']}</small>")
            fiyat_ay = p["yearly_monthly_price_try"] if yillik else p["monthly_price_try"]
            fiyat = QLabel("Ücretsiz" if fiyat_ay == 0 else f"₺ {fiyat_ay} / ay")
            fiyat.setObjectName("kartDeger")
            aciklama = QLabel(p["description_tr"])
            aciklama.setWordWrap(True)
            aciklama.setObjectName("bilgiNotu")
            ozellikler = QLabel("<br>".join(p.get("features_tr", [])[:5]))
            ozellikler.setWordWrap(True)

            aktif_mi = p["code"] == mevcut["code"]
            btn = QPushButton("✓ Mevcut Planınız" if aktif_mi else f"{p['name_tr']} Seç")
            btn.setEnabled(not aktif_mi)
            if not aktif_mi and p["code"] != "FREE":
                btn.setObjectName("birincil")
            btn.clicked.connect(lambda _, kod=p["code"], ad=p["name_tr"]: self._abone_ol(kod, ad))

            for w in (baslik, fiyat, aciklama, ozellikler):
                kd.addWidget(w)
            kd.addStretch()
            kd.addWidget(btn)
            self.kart_duzeni.addWidget(cerceve)

        tablo_doldur(self.tbl_gecmis, [
            [h["created_at"], h["plan_name"],
             "Yıllık" if h["billing_cycle"] == "YEARLY" else "Aylık",
             para(h["amount_paid"]), f"**** {h['card_last4']}"]
            for h in d.get("history", [])
        ])

    def _abone_ol(self, kod, ad):
        kart_no = "4543600000004242"
        if kod != "FREE":
            kart_no, ok = QInputDialog.getText(
                self, f"{ad} - Demo Ödeme",
                "Test kredi kartı numarası (simülasyon):",
                text="4543 6000 0000 4242",
            )
            if not ok:
                return
        try:
            api.post("/plans/subscribe", {
                "plan_code": kod,
                "billing_cycle": self.cmb_donem.currentData(),
                "card_number": kart_no,
            })
            bilgi_goster(f"{ad} aboneliğiniz aktif edildi.")
            self.kullanici_degisti.emit()
            self.yenile()
        except ApiHatasi as e:
            hata_goster(str(e))
