"""Ekran 2 - Ana Panel: portföy özeti, bütçe durumu, uyarılar ve Graham AI yorumu."""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                             QListWidget, QListWidgetItem, QPushButton, QScrollArea,
                             QTextBrowser, QVBoxLayout, QWidget)

from api_client import api
from grafikler import CubukGrafik
from yardimcilar import (TUR_ADLARI, arka_planda, kart, para, renk, sayfa_basligi,
                         tablo_doldur, tablo_olustur, yuzde)


class AnaPanelSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.portfoy_id = None

        dis_duzen = QVBoxLayout(self)
        dis_duzen.setContentsMargins(0, 0, 0, 0)

        kaydirma = QScrollArea()
        kaydirma.setWidgetResizable(True)
        kaydirma.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        dis_duzen.addWidget(kaydirma)

        icerik = QWidget()
        kaydirma.setWidget(icerik)

        duzen = QVBoxLayout(icerik)
        duzen.setContentsMargins(24, 20, 24, 20)
        duzen.setSpacing(16)

        # Başlık + portföy seçimi
        ust = QHBoxLayout()
        ust.setSpacing(10)
        ust.addWidget(sayfa_basligi("Ana Panel"))
        ust.addStretch()
        lbl_pf = QLabel("Portföy:")
        lbl_pf.setStyleSheet("color: #475569; font-weight: bold;")
        ust.addWidget(lbl_pf)
        self.cmb_portfoy = QComboBox()
        self.cmb_portfoy.setMinimumWidth(190)
        self.cmb_portfoy.activated.connect(self._portfoy_secildi)
        ust.addWidget(self.cmb_portfoy)
        btn = QPushButton("Yenile")
        btn.clicked.connect(self.yenile)
        ust.addWidget(btn)
        duzen.addLayout(ust)

        # Özet KPI kartları
        kartlar = QHBoxLayout()
        kartlar.setSpacing(14)
        k1, self.lbl_deger, self.lbl_deger_alt = kart("Toplam Portföy Değeri")
        k2, self.lbl_gunluk, self.lbl_gunluk_alt = kart("Günlük Değişim")
        k3, self.lbl_kz, self.lbl_kz_alt = kart("Gerçekleşmemiş Kâr/Zarar")
        k4, self.lbl_butce, self.lbl_butce_alt = kart("Bu Ay Kalan Bütçe")
        for k in (k1, k2, k3, k4):
            kartlar.addWidget(k, 1)
        duzen.addLayout(kartlar)

        # Ana 2x2 içerik ızgarası (sol 5 : sağ 7 oranlı)
        izgara = QGridLayout()
        izgara.setHorizontalSpacing(16)
        izgara.setVerticalSpacing(16)

        # Varlık dağılımı
        grp_dagilim = QGroupBox("Varlık Dağılımı")
        g1 = QVBoxLayout(grp_dagilim)
        g1.setContentsMargins(10, 12, 10, 10)
        self.tbl_dagilim = tablo_olustur(["Varlık Türü", "Değer", "Oran"])
        self.tbl_dagilim.setMinimumHeight(210)
        g1.addWidget(self.tbl_dagilim)

        # Değer grafiği
        grp_grafik = QGroupBox("Portföy Değeri (Son 4 Ay)")
        g2 = QVBoxLayout(grp_grafik)
        g2.setContentsMargins(10, 12, 10, 10)
        self.grafik = CubukGrafik()
        self.grafik.setMinimumHeight(220)
        g2.addWidget(self.grafik)

        # Uyarılar
        grp_uyari = QGroupBox("Uyarılar")
        g3 = QVBoxLayout(grp_uyari)
        g3.setContentsMargins(10, 12, 10, 10)
        self.lst_uyari = QListWidget()
        self.lst_uyari.setWordWrap(True)
        self.lst_uyari.setMinimumHeight(180)
        g3.addWidget(self.lst_uyari)

        # Graham AI yorumu
        grp_ai = QGroupBox("Graham AI Portföy Yorumu")
        g4 = QVBoxLayout(grp_ai)
        g4.setContentsMargins(10, 12, 10, 10)
        g4.setSpacing(10)
        self.txt_ai = QTextBrowser()
        self.txt_ai.setMinimumHeight(165)
        ai_alt = QHBoxLayout()
        self.lbl_ai_meta = QLabel("")
        self.lbl_ai_meta.setObjectName("bilgiNotu")
        self.btn_ai = QPushButton("Yorumu Yenile")
        self.btn_ai.setObjectName("aiBtn")
        self.btn_ai.clicked.connect(lambda: self.yenile(ai_yenile=True))
        ai_alt.addWidget(self.lbl_ai_meta)
        ai_alt.addStretch()
        ai_alt.addWidget(self.btn_ai)
        g4.addWidget(self.txt_ai, 1)
        g4.addLayout(ai_alt)

        izgara.addWidget(grp_dagilim, 0, 0)
        izgara.addWidget(grp_grafik, 0, 1)
        izgara.addWidget(grp_uyari, 1, 0)
        izgara.addWidget(grp_ai, 1, 1)
        izgara.setColumnStretch(0, 5)
        izgara.setColumnStretch(1, 7)
        izgara.setRowStretch(0, 5)
        izgara.setRowStretch(1, 4)
        duzen.addLayout(izgara, 1)

        not_ = QLabel("Sunulan bilgiler eğitim amaçlıdır, yatırım tavsiyesi değildir.")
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
        self.lbl_gunluk_alt.setStyleSheet(f"color: {renk(ps['daily_change'])}; font-weight: bold;")
        self.lbl_kz.setText(para(ps["unrealized_pl"], pb))
        self.lbl_kz_alt.setText(yuzde(ps["unrealized_pl_pct"]))
        self.lbl_kz_alt.setStyleSheet(f"color: {renk(ps['unrealized_pl'])}; font-weight: bold;")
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
        etiketler = {"WARNING": "[Uyarı]", "POSITIVE": "[Olumlu]", "DANGER": "[Kritik]", "CRITICAL": "[Kritik]", "INFO": "[Bilgi]"}
        renkler = {"WARNING": "#b45309", "POSITIVE": "#15803d", "DANGER": "#b91c1c", "CRITICAL": "#b91c1c", "INFO": "#334155"}
        for u in d.get("alerts", []):
            lvl = u.get("level", "INFO")
            item = QListWidgetItem(f"{etiketler.get(lvl, '[Bilgi]')}  {u['message_tr']}")
            item.setForeground(QColor(renkler.get(lvl, "#334155")))
            self.lst_uyari.addItem(item)
        if not d.get("alerts"):
            bos = QListWidgetItem("Şu anda aktif bir uyarı bulunmuyor.")
            bos.setForeground(QColor("#64748b"))
            self.lst_uyari.addItem(bos)

        ai = d.get("ai_insight") or {}
        if ai.get("locked"):
            self.txt_ai.setHtml(
                "<p style='margin:0;color:#1e293b'><b>Graham AI portföy yorumu mevcut planınızda kilitli.</b></p>"
                "<p style='margin-top:6px;color:#64748b'>Abonelik Planları sayfasından High veya üzeri bir plana geçebilirsiniz.</p>"
            )
            self.lbl_ai_meta.setText("Plan yükseltmesi gerekli")
            self.btn_ai.setEnabled(False)
        else:
            icerik = (ai.get("content") or "").replace("\n", "<br>")
            self.txt_ai.setHtml(f"<div style='line-height:1.5;color:#1e293b'>{icerik}</div>")
            asistan = ai.get("assistant_name", "Graham AI")
            tarih = ai.get("created_at", "")
            self.lbl_ai_meta.setText(f"{asistan}  ·  {tarih}" if tarih else asistan)