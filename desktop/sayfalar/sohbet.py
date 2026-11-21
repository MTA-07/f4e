"""Ekran 9 - Graham AI Finans Asistanı (sohbet)."""
import html

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QPushButton, QTextBrowser, QVBoxLayout, QWidget)

from api_client import api
from yardimcilar import arka_planda, hata_goster, sayfa_basligi

ORNEK_SORULAR = [
    "Portföyümün risk durumu nedir?",
    "Bu ay en çok nereye harcama yaptım?",
    "En çok kazandıran varlığım hangisi?",
]


class SohbetSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.oturum_id = None
        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(24, 20, 24, 20)

        ust = QHBoxLayout()
        ust.addWidget(sayfa_basligi("🤖 Graham AI Finans Asistanı"))
        ust.addStretch()
        self.lbl_hak = QLabel("")
        ust.addWidget(self.lbl_hak)
        duzen.addLayout(ust)

        self.lbl_kilit = QLabel("🔒 Graham AI, Ücretsiz planda kilitlidir. Sohbeti kullanmak için "
                                "'Abonelik Planları' sayfasından Basic veya üzeri bir plana geçin.")
        self.lbl_kilit.setObjectName("uyariKutusu")
        self.lbl_kilit.setWordWrap(True)
        self.lbl_kilit.hide()
        duzen.addWidget(self.lbl_kilit)

        govde = QHBoxLayout()
        grp_oturum = QGroupBox("Sohbetler")
        go = QVBoxLayout(grp_oturum)
        btn_yeni = QPushButton("+ Yeni Sohbet")
        btn_yeni.clicked.connect(self.yeni_oturum)
        go.addWidget(btn_yeni)
        self.lst_oturum = QListWidget()
        self.lst_oturum.itemClicked.connect(self._oturum_secildi)
        go.addWidget(self.lst_oturum)
        grp_oturum.setFixedWidth(250)

        sag = QVBoxLayout()
        self.txt_sohbet = QTextBrowser()
        sag.addWidget(self.txt_sohbet, 1)
        ornekler = QHBoxLayout()
        for soru in ORNEK_SORULAR:
            b = QPushButton(soru)
            b.clicked.connect(lambda _, s=soru: self._soru_gonder(s))
            ornekler.addWidget(b)
        sag.addLayout(ornekler)
        giris = QHBoxLayout()
        self.txt_soru = QLineEdit(placeholderText="Graham AI'ya portföyünüz veya bütçeniz hakkında bir soru sorun...")
        self.txt_soru.returnPressed.connect(lambda: self._soru_gonder(self.txt_soru.text()))
        self.btn_gonder = QPushButton("Gönder")
        self.btn_gonder.setObjectName("birincil")
        self.btn_gonder.clicked.connect(lambda: self._soru_gonder(self.txt_soru.text()))
        giris.addWidget(self.txt_soru)
        giris.addWidget(self.btn_gonder)
        sag.addLayout(giris)
        not_ = QLabel("Graham AI eğitim amaçlıdır; yanıtlar yatırım tavsiyesi değildir.")
        not_.setObjectName("bilgiNotu")
        sag.addWidget(not_)

        govde.addWidget(grp_oturum)
        govde.addLayout(sag, 1)
        duzen.addLayout(govde, 1)

    def yenile(self):
        arka_planda(lambda: api.get("/chat", session_id=self.oturum_id), self._goster)

    def _goster(self, d):
        kilitli = d.get("ai_locked", False)
        self.lbl_kilit.setVisible(kilitli)
        for w in (self.txt_soru, self.btn_gonder):
            w.setEnabled(not kilitli)
        kaynak = f"OpenRouter ({d.get('openrouter_model')})" if d.get("openrouter_connected") else "Yerleşik motor"
        self.lbl_hak.setText(f"Plan: {d['current_plan']['name_tr']} · Kalan soru: "
                             f"{d.get('remaining_questions', 0)}/{d.get('daily_limit', 0)} · {kaynak}")

        self.lst_oturum.clear()
        for s in d.get("sessions", []):
            item = QListWidgetItem(f"{s['title']}\n{s['created_at']}")
            item.setData(Qt.UserRole, s["id"])
            self.lst_oturum.addItem(item)
        aktif = d.get("active_session")
        self.oturum_id = aktif["id"] if aktif else None
        for i in range(self.lst_oturum.count()):
            if self.lst_oturum.item(i).data(Qt.UserRole) == self.oturum_id:
                self.lst_oturum.setCurrentRow(i)
        self._mesajlari_yaz(d.get("messages", []))

    def _mesajlari_yaz(self, mesajlar):
        parcalar = []
        for m in mesajlar:
            icerik = html.escape(m["content"]).replace("\n", "<br>")
            if m["role"] == "user":
                parcalar.append(
                    f"<table width='100%'><tr><td align='right'><div style='background:#dbeafe;'>"
                    f"<b>Siz</b> <small>{m.get('created_at', '')}</small><br>{icerik}</div></td></tr></table>")
            else:
                araclar = "".join(f"<br><small style='color:#64748b'>{html.escape(t)}</small>"
                                  for t in m.get("tools", []))
                parcalar.append(
                    f"<table width='100%'><tr><td><div style='background:#f1f5f9;'>"
                    f"<b style='color:#2563eb'>Graham AI</b> <small>{m.get('created_at', '')}</small>"
                    f"<br>{icerik}{araclar}</div></td></tr></table>")
        if not parcalar:
            parcalar.append("<p style='color:#64748b'>Merhaba! Ben Graham AI. Portföyünüz, "
                            "harcamalarınız veya piyasalar hakkında soru sorabilirsiniz.</p>")
        self.txt_sohbet.setHtml("<hr style='border:0'>".join(parcalar))
        self.txt_sohbet.verticalScrollBar().setValue(self.txt_sohbet.verticalScrollBar().maximum())

    def _oturum_secildi(self, item):
        self.oturum_id = item.data(Qt.UserRole)
        self.yenile()

    def yeni_oturum(self):
        try:
            s = api.post("/chat/sessions")
            self.oturum_id = s["id"]
            self.yenile()
        except Exception as e:  # noqa: BLE001
            hata_goster(str(e))

    def _soru_gonder(self, soru):
        soru = (soru or "").strip()
        if not soru or not self.txt_soru.isEnabled():
            return
        self.txt_soru.clear()
        self.btn_gonder.setEnabled(False)
        self.btn_gonder.setText("Düşünüyor...")

        def bitti(sonuc):
            self.btn_gonder.setEnabled(True)
            self.btn_gonder.setText("Gönder")
            if isinstance(sonuc, dict) and sonuc.get("session_id"):
                self.oturum_id = sonuc["session_id"]
            self.yenile()

        def hata(mesaj):
            self.btn_gonder.setEnabled(True)
            self.btn_gonder.setText("Gönder")
            hata_goster(mesaj)

        oturum = self.oturum_id
        arka_planda(lambda: api.post("/chat/ask", {"question": soru, "session_id": oturum}), bitti, hata)
