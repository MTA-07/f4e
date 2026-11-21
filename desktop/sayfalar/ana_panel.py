"""Ekran 2 - Ana Panel: portföy özeti, bütçe durumu, uyarılar ve Graham AI yorumu."""
from PyQt5.QtWidgets import (QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                             QListWidget, QPushButton, QTextBrowser, QVBoxLayout, QWidget)

from api_client import api
from grafikler import CubukGrafik
from yardimcilar import (TUR_ADLARI, arka_planda, kart, para, renk, sayfa_basligi,
                         tablo_doldur, tablo_olustur, yuzde)


class AnaPanelSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.portfoy_id = None
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        # Başlık + portföy seçimi
        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("Ana Panel"))
        ust.addStretch()
        ust.addWidget(QLabel("Portföy:"))
        self.cmb_portfoy = QComboBox()
        self.cmb_portfoy.setMinimumWidth(180)
        self.cmb_portfoy.activated.connect(self._portfoy_secildi)
        ust.addWidget(self.cmb_portfoy)
        btn = QPushButton("⟳ Yenile")
        btn.clicked.connect(self.yenile)
        ust.addWidget(btn)
        duzen.addLayout(ust)

        # Özet kartları
        kartlar = QHBoxLayout()
        k1, self.lbl_deger, self.lbl_deger_alt = kart("Toplam Portföy Değeri")
        k2, self.lbl_gunluk, self.lbl_gunluk_alt = kart("Günlük Değişim")
        k3, self.lbl_kz, self.lbl_kz_alt = kart("Gerçekleşmemiş Kâr/Zarar")
        k4, self.lbl_butce, self.lbl_butce_alt = kart("Bu Ay Kalan Bütçe")
        for k in (k1, k2, k3, k4):
            kartlar.addWidget(k)
        duzen.addLayout(kartlar)

        izgara = QGridLayout()
        # Varlık dağılımı
        grp_dagilim = QGroupBox("Varlık Dağılımı")
        g1 = QVBoxLayout(grp_dagilim)
        self.tbl_dagilim = tablo_olustur(["Varlık Türü", "Değer", "Oran"])
        g1.addWidget(self.tbl_dagilim)
        # Değer grafiği
        grp_grafik = QGroupBox("Portföy Değeri (Son 4 Ay)")
        g2 = QVBoxLayout(grp_grafik)
        self.grafik = CubukGrafik()
        g2.addWidget(self.grafik)
        # Uyarılar
        grp_uyari = QGroupBox("Uyarılar")
        g3 = QVBoxLayout(grp_uyari)
        self.lst_uyari = QListWidget()
        g3.addWidget(self.lst_uyari)
        # Graham AI yorumu
        grp_ai = QGroupBox("🤖 Graham AI Portföy Yorumu")
        g4 = QVBoxLayout(grp_ai)
        self.txt_ai = QTextBrowser()
        self.btn_ai = QPushButton("Yorumu Yenile")
        self.btn_ai.clicked.connect(lambda: self.yenile(ai_yenile=True))
        g4.addWidget(self.txt_ai)
        g4.addWidget(self.btn_ai)

        izgara.addWidget(grp_dagilim, 0, 0)
        izgara.addWidget(grp_grafik, 0, 1)
        izgara.addWidget(grp_uyari, 1, 0)
        izgara.addWidget(grp_ai, 1, 1)
        duzen.addLayout(izgara, 1)

        not_ = QLabel("⚠️ Sunulan bilgiler eğitim amaçlıdır, yatırım tavsiyesi değildir.")
        not_.setObjectName("bilgiNotu")
        duzen.addWidget(not_)

    def _portfoy_secildi(self):
        self.portfoy_id = self.cmb_portfoy.currentData()
        self.yenile()

    def yenile(self, ai_yenile=False):
        self.btn_ai.setEnabled(False)
        arka_planda(
            lambda: api.get("/dashboard", portfolio_id=self.portfoy_id,
                            refresh_ai="true" if ai_yenile else None),
            self._goster,
        )

    def _goster(self, d):
        self.btn_ai.setEnabled(True)
        ps, bs = d["portfolio_summary"], d["budget_summary"]
        pb = ps.get("base_currency", "TRY")

        self.cmb_portfoy.clear()
        for p in ps["portfolios"]:
            self.cmb_portfoy.addItem(p["name"], p["id"])
        self.cmb_portfoy.setCurrentIndex(max(0, self.cmb_portfoy.findData(ps["portfolio"]["id"])))

        self.lbl_deger.setText(para(ps["total_value"], pb))
        self.lbl_deger_alt.setText(f"Maliyet: {para(ps['total_cost'], pb)}")
        self.lbl_gunluk.setText(para(ps["daily_change"], pb))
        self.lbl_gunluk_alt.setText(yuzde(ps["daily_change_pct"]))
        self.lbl_gunluk_alt.setStyleSheet(f"color: {renk(ps['daily_change'])}")
        self.lbl_kz.setText(para(ps["unrealized_pl"], pb))
        self.lbl_kz_alt.setText(yuzde(ps["unrealized_pl_pct"]))
        self.lbl_kz_alt.setStyleSheet(f"color: {renk(ps['unrealized_pl'])}")
        self.lbl_butce.setText(para(bs["remaining_budget"]))
        self.lbl_butce_alt.setText(f"Bütçe kullanımı: %{bs['budget_used_pct']:.0f}")

        tablo_doldur(self.tbl_dagilim, [
            [TUR_ADLARI.get(a["key"], a["key"]), para(a["value"], pb), f"%{a['pct']:.1f}"]
            for a in ps["allocation_by_type"]
        ])
        seri = d.get("value_series", [])
        self.grafik.veri_ayarla([s["label"] for s in seri],
                                [("Portföy Değeri", "#2563eb", [s["value"] for s in seri])])

        self.lst_uyari.clear()
        simgeler = {"WARNING": "⚠️", "POSITIVE": "✅", "DANGER": "⛔", "INFO": "ℹ️"}
        for u in d.get("alerts", []):
            self.lst_uyari.addItem(f"{simgeler.get(u['level'], '•')}  {u['message_tr']}")
        if not d.get("alerts"):
            self.lst_uyari.addItem("Şu anda bir uyarı bulunmuyor.")

        ai = d.get("ai_insight") or {}
        if ai.get("locked"):
            self.txt_ai.setHtml("🔒 <b>Graham AI portföy yorumu mevcut planınızda kilitli.</b><br>"
                                "Abonelik Planları sayfasından High veya üzeri bir plana geçebilirsiniz.")
            self.btn_ai.setEnabled(False)
        else:
            icerik = (ai.get("content") or "").replace("\n", "<br>")
            self.txt_ai.setHtml(f"{icerik}<br><br><small style='color:#64748b'>"
                                f"{ai.get('assistant_name', 'Graham AI')} · {ai.get('created_at', '')}</small>")
