"""
Basit grafik widget'ları (ek kütüphane gerektirmez, QPainter ile çizilir).
- CizgiGrafik: Varlık fiyat geçmişi
- CubukGrafik: Portföy değeri / aylık gelir-gider
"""
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QWidget


class CizgiGrafik(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.etiketler, self.degerler = [], []
        self.setMinimumHeight(220)

    def veri_ayarla(self, etiketler, degerler):
        self.etiketler, self.degerler = list(etiketler), [float(d) for d in degerler]
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        if len(self.degerler) < 2:
            p.drawText(self.rect(), Qt.AlignCenter, "Grafik verisi yok")
            return
        sol, ust, sag, alt = 60, 15, 15, 30
        w, h = self.width() - sol - sag, self.height() - ust - alt
        mn, mx = min(self.degerler), max(self.degerler)
        if mx == mn:
            mx = mn + 1
        n = len(self.degerler)

        def nokta(i, v):
            return QPointF(sol + w * i / (n - 1), ust + h * (1 - (v - mn) / (mx - mn)))

        # Izgara ve eksen değerleri
        p.setFont(QFont("Segoe UI", 8))
        for k in range(5):
            y = ust + h * k / 4
            p.setPen(QPen(QColor("#e2e8f0")))
            p.drawLine(sol, int(y), sol + w, int(y))
            p.setPen(QColor("#64748b"))
            p.drawText(QRectF(0, y - 8, sol - 6, 16), Qt.AlignRight | Qt.AlignVCenter,
                       f"{mx - (mx - mn) * k / 4:,.2f}")
        # Çizgi
        yukselis = self.degerler[-1] >= self.degerler[0]
        cizgi_rengi = QColor("#16a34a" if yukselis else "#dc2626")
        yol = QPainterPath(nokta(0, self.degerler[0]))
        for i, v in enumerate(self.degerler[1:], start=1):
            yol.lineTo(nokta(i, v))
        p.setPen(QPen(cizgi_rengi, 2))
        p.drawPath(yol)
        # X etiketleri (en fazla 6 tane)
        p.setPen(QColor("#64748b"))
        adim = max(1, n // 6)
        for i in range(0, n, adim):
            x = sol + w * i / (n - 1)
            p.drawText(QRectF(x - 30, ust + h + 6, 60, 16), Qt.AlignCenter, str(self.etiketler[i]))


class CubukGrafik(QWidget):
    """Bir veya iki seri destekler (ör. gelir ve gider)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.etiketler, self.seriler = [], []
        self.setMinimumHeight(200)

    def veri_ayarla(self, etiketler, seriler):
        """seriler: [(ad, renk, [değerler]), ...]"""
        self.etiketler, self.seriler = list(etiketler), seriler
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("white"))
        if not self.etiketler or not self.seriler:
            p.drawText(self.rect(), Qt.AlignCenter, "Grafik verisi yok")
            return
        sol, ust, sag, alt = 70, 25, 15, 28
        w, h = self.width() - sol - sag, self.height() - ust - alt
        mx = max(max(s[2]) for s in self.seriler if s[2]) or 1
        p.setFont(QFont("Segoe UI", 8))
        for k in range(5):
            y = ust + h * k / 4
            p.setPen(QPen(QColor("#e2e8f0")))
            p.drawLine(sol, int(y), sol + w, int(y))
            p.setPen(QColor("#64748b"))
            p.drawText(QRectF(0, y - 8, sol - 6, 16), Qt.AlignRight | Qt.AlignVCenter,
                       f"{mx * (1 - k / 4):,.0f}")
        grup_genislik = w / len(self.etiketler)
        cubuk = grup_genislik * 0.7 / len(self.seriler)
        for i, etiket in enumerate(self.etiketler):
            gx = sol + grup_genislik * i + grup_genislik * 0.15
            for j, (_, renk_kodu, degerler) in enumerate(self.seriler):
                v = degerler[i] if i < len(degerler) else 0
                ch = h * v / mx
                p.fillRect(QRectF(gx + j * cubuk, ust + h - ch, cubuk - 2, ch), QColor(renk_kodu))
            p.setPen(QColor("#475569"))
            p.drawText(QRectF(sol + grup_genislik * i, ust + h + 6, grup_genislik, 16),
                       Qt.AlignCenter, str(etiket))
        # Lejant
        x = sol
        for ad, renk_kodu, _ in self.seriler:
            p.fillRect(QRectF(x, 6, 10, 10), QColor(renk_kodu))
            p.setPen(QColor("#334155"))
            p.drawText(QRectF(x + 14, 2, 100, 18), Qt.AlignLeft | Qt.AlignVCenter, ad)
            x += 110
