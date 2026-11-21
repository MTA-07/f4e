"""Ekran 8 - Haberler: günlük canlı finans haberleri, özet, etki analizi ve Graham AI yorumu."""
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (QCheckBox, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QPushButton, QTextBrowser, QVBoxLayout, QWidget)
from PyQt5.QtCore import Qt

from api_client import api
from yardimcilar import ETKI_ADLARI, arka_planda, sayfa_basligi


class HaberlerSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.haberler, self.secili, self.portfoy_sembolleri = {}, None, []
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("Haberler"))
        ust.addStretch()
        self.chk_portfoy = QCheckBox("Sadece portföyümle ilgili")
        self.chk_portfoy.stateChanged.connect(self._listeyi_doldur)
        ust.addWidget(self.chk_portfoy)
        self.txt_ara = QLineEdit(placeholderText="Haberlerde ara...")
        self.txt_ara.returnPressed.connect(lambda: self.yenile())
        ust.addWidget(self.txt_ara)
        self.btn_cek = QPushButton("🔄 Güncel Haberleri Çek")
        self.btn_cek.setObjectName("birincil")
        self.btn_cek.clicked.connect(lambda: self.yenile(canli=True))
        ust.addWidget(self.btn_cek)
        duzen.addLayout(ust)

        govde = QHBoxLayout()
        grp_liste = QGroupBox("Haber Akışı")
        gl = QVBoxLayout(grp_liste)
        self.lst_haber = QListWidget()
        self.lst_haber.setWordWrap(True)
        self.lst_haber.currentItemChanged.connect(self._haber_secildi)
        gl.addWidget(self.lst_haber)
        self.lbl_guncelleme = QLabel("")
        self.lbl_guncelleme.setObjectName("bilgiNotu")
        gl.addWidget(self.lbl_guncelleme)

        grp_detay = QGroupBox("Haber Detayı")
        gd = QVBoxLayout(grp_detay)
        self.txt_detay = QTextBrowser()
        gd.addWidget(self.txt_detay, 2)
        butonlar = QHBoxLayout()
        self.btn_ac = QPushButton("🌐 Haberi Tarayıcıda Aç")
        self.btn_ac.clicked.connect(self._tarayicida_ac)
        self.btn_ai = QPushButton("✨ Graham AI ile Analiz Et")
        self.btn_ai.clicked.connect(self._ai_analiz)
        butonlar.addWidget(self.btn_ac)
        butonlar.addWidget(self.btn_ai)
        gd.addLayout(butonlar)
        self.txt_ai = QTextBrowser()
        self.txt_ai.setPlaceholderText("Graham AI analizi burada görünecek.")
        gd.addWidget(self.txt_ai, 1)

        govde.addWidget(grp_liste, 2)
        govde.addWidget(grp_detay, 3)
        duzen.addLayout(govde, 1)

    def yenile(self, canli=False):
        self.btn_cek.setEnabled(False)
        self.btn_cek.setText("Haberler çekiliyor...")
        arka_planda(lambda: api.get("/news", q=self.txt_ara.text().strip(),
                                    refresh="true" if canli else None),
                    self._goster, self._hata)

    def _hata(self, mesaj):
        self.btn_cek.setEnabled(True)
        self.btn_cek.setText("🔄 Güncel Haberleri Çek")
        from yardimcilar import hata_goster
        hata_goster(mesaj)

    def _goster(self, d):
        self.btn_cek.setEnabled(True)
        self.btn_cek.setText("🔄 Güncel Haberleri Çek")
        self.haberler = {a["id"]: a for a in d.get("articles", [])}
        self.portfoy_sembolleri = [s.replace(".IS", "") for s in d.get("portfolio_symbols", [])]
        self.lbl_guncelleme.setText(f"{len(self.haberler)} haber · Son güncelleme: {d.get('updated_at', '-')}")
        self._listeyi_doldur()

    def _listeyi_doldur(self):
        self.lst_haber.clear()
        for a in self.haberler.values():
            if self.chk_portfoy.isChecked() and not set(a.get("symbols", [])) & set(self.portfoy_sembolleri):
                continue
            etiket = ", ".join(a.get("symbols", [])[:3])
            item = QListWidgetItem(f"{a['title']}\n{a['source']} · {a['published_at']}"
                                   + (f" · {etiket}" if etiket else ""))
            item.setData(Qt.UserRole, a["id"])
            self.lst_haber.addItem(item)
        if self.lst_haber.count():
            self.lst_haber.setCurrentRow(0)
        else:
            self.txt_detay.setHtml("Gösterilecek haber yok.")

    def _haber_secildi(self, item):
        if not item:
            return
        a = self.haberler.get(item.data(Qt.UserRole))
        self.secili = a
        self.txt_ai.clear()
        ozet = (a.get("summary") or "").replace("\n", "<br>")
        self.txt_detay.setHtml(
            f"<h3>{a['title']}</h3>"
            f"<p style='color:#64748b'>{a['source']} · {a['published_at']}</p>"
            f"<p><b>Etki:</b> {ETKI_ADLARI.get(a.get('impact'), a.get('impact'))} &nbsp; "
            f"<b>İlgili semboller:</b> {', '.join(a.get('symbols', [])) or '-'}</p>"
            f"<p><b>Özet:</b><br>{ozet}</p>"
        )

    def _tarayicida_ac(self):
        if self.secili and self.secili.get("url"):
            QDesktopServices.openUrl(QUrl(self.secili["url"]))

    def _ai_analiz(self):
        if not self.secili:
            return
        self.btn_ai.setEnabled(False)
        self.txt_ai.setHtml("<i>Graham AI haberi analiz ediyor...</i>")
        haber_id = self.secili["id"]

        def bitti(sonuc):
            self.btn_ai.setEnabled(True)
            if sonuc.get("locked"):
                self.txt_ai.setHtml("🔒 Haber analizi mevcut planınızda kilitli. "
                                    "Abonelik Planları sayfasından planınızı yükseltebilirsiniz.")
            else:
                self.txt_ai.setHtml((sonuc.get("content") or sonuc.get("analysis") or str(sonuc)).replace("\n", "<br>"))

        def hata(mesaj):
            self.btn_ai.setEnabled(True)
            self.txt_ai.setHtml(f"<span style='color:#dc2626'>{mesaj}</span>")

        arka_planda(lambda: api.post(f"/news/{haber_id}/analyze"), bitti, hata)
