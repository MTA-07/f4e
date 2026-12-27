"""
Grafik widget'ları (ek kütüphane gerektirmez, QPainter ile çizilir).
- CizgiGrafik: Varlık fiyat geçmişi
- CubukGrafik: Portföy değeri / aylık gelir-gider
"""
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QWidget


def _kisa_sayi(deger):
    """Eksen ve çubuk üstü etiketleri için okunaklı kısa sayı biçimi."""
    v = float(deger)
    if abs(v) >= 1_000_000:
        return f"{v / 1_000_000:.1f}M"
    if abs(v) >= 10_000:
        return f"{v / 1_000:.0f}B"
    return f"{v:,.0f}".replace(",", ".")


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
        p.fillRect(self.rect(), QColor("#ffffff"))

        if len(self.degerler) < 2:
            p.setPen(QColor("#64748b"))
            p.drawText(self.rect(), Qt.AlignCenter, "Grafik verisi yok")
            return

        sol, ust, sag, alt = 68, 18, 18, 30
        w, h = self.width() - sol - sag, self.height() - ust - alt
        if w <= 20 or h <= 20:
            return

        mn, mx = min(self.degerler), max(self.degerler)
        if mx == mn:
            mx = mn + 1
        n = len(self.degerler)

        def nokta(i, v):
            return QPointF(sol + w * i / (n - 1), ust + h * (1 - (v - mn) / (mx - mn)))

        p.setFont(QFont("Segoe UI", 8))
        izgara_kalem = QPen(QColor("#e2e8f0"), 1, Qt.DashLine)
        for k in range(5):
            y = ust + h * k / 4
            p.setPen(izgara_kalem)
            p.drawLine(sol, int(y), sol + w, int(y))
            p.setPen(QColor("#64748b"))
            val = mx - (mx - mn) * k / 4
            p.drawText(QRectF(4, y - 8, sol - 10, 16), Qt.AlignRight | Qt.AlignVCenter,
                       f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

        yukselis = self.degerler[-1] >= self.degerler[0]
        cizgi_rengi = QColor("#15803d" if yukselis else "#dc2626")

        alan = QPainterPath()
        ilk = nokta(0, self.degerler[0])
        alan.moveTo(ilk.x(), ust + h)
        alan.lineTo(ilk)
        for i, v in enumerate(self.degerler[1:], start=1):
            alan.lineTo(nokta(i, v))
        son = nokta(n - 1, self.degerler[-1])
        alan.lineTo(son.x(), ust + h)
        alan.closeSubpath()

        grad = QLinearGradient(0, ust, 0, ust + h)
        ust_renk = QColor(cizgi_rengi)
        ust_renk.setAlpha(38)
        alt_renk = QColor(cizgi_rengi)
        alt_renk.setAlpha(0)
        grad.setColorAt(0.0, ust_renk)
        grad.setColorAt(1.0, alt_renk)
        p.fillPath(alan, QBrush(grad))

        yol = QPainterPath(ilk)
        for i, v in enumerate(self.degerler[1:], start=1):
            yol.lineTo(nokta(i, v))
        p.setPen(QPen(cizgi_rengi, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(yol)

        p.setBrush(QBrush(cizgi_rengi))
        p.setPen(QPen(QColor("#ffffff"), 1))
        p.drawEllipse(son, 4.0, 4.0)

        p.setPen(QColor("#64748b"))
        adim = max(1, n // 6)
        for i in range(0, n, adim):
            x = sol + w * i / (n - 1)
            p.drawText(QRectF(x - 32, ust + h + 6, 64, 16), Qt.AlignCenter, str(self.etiketler[i]))


class CubukGrafik(QWidget):
    """Bir veya iki seri destekler (ör. portföy değeri veya aylık gelir-gider)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.etiketler, self.seriler = [], []
        self.setMinimumHeight(220)

    def veri_ayarla(self, etiketler, seriler):
        """seriler: [(ad, renk, [değerler]), ...]"""
        self.etiketler, self.seriler = list(etiketler), seriler
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#ffffff"))

        if not self.etiketler or not self.seriler:
            p.setPen(QColor("#64748b"))
            p.drawText(self.rect(), Qt.AlignCenter, "Grafik verisi yok")
            return

        sol, ust, sag, alt = 54, 34, 16, 30
        w, h = self.width() - sol - sag, self.height() - ust - alt
        if w <= 24 or h <= 24:
            return

        mx = max(max(s[2]) for s in self.seriler if s[2]) or 1
        mx_tavan = mx * 1.14

        p.setFont(QFont("Segoe UI", 8))
        izgara_kalem = QPen(QColor("#e2e8f0"), 1, Qt.DashLine)
        for k in range(5):
            y = ust + h * k / 4
            p.setPen(izgara_kalem)
            p.drawLine(sol, int(y), sol + w, int(y))
            p.setPen(QColor("#64748b"))
            p.drawText(QRectF(2, y - 8, sol - 8, 16), Qt.AlignRight | Qt.AlignVCenter,
                       _kisa_sayi(mx_tavan * (1 - k / 4)))

        grup_sayisi = len(self.etiketler)
        grup_genislik = w / grup_sayisi
        seri_sayisi = len(self.seriler)
        ic_bosluk = min(5.0, grup_genislik * 0.08) if seri_sayisi > 1 else 0.0
        toplam_cubuk_alani = min(grup_genislik * 0.72, 60.0 * seri_sayisi)
        cubuk_g = max(2.0, (toplam_cubuk_alani - ic_bosluk * (seri_sayisi - 1)) / seri_sayisi)
        deger_etiketi_goster = cubuk_g >= 28 and grup_genislik >= 52
        etiket_adimi = 1 if grup_genislik >= 34 else 2

        for i, etiket in enumerate(self.etiketler):
            gx = sol + grup_genislik * i + (grup_genislik - toplam_cubuk_alani) / 2
            for j, (_, renk_kodu, degerler) in enumerate(self.seriler):
                v = float(degerler[i]) if i < len(degerler) else 0.0
                ch = max(2.0, h * v / mx_tavan) if v > 0 else 0.0
                bx = gx + j * (cubuk_g + ic_bosluk)
                by = ust + h - ch

                if ch > 0:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QBrush(QColor(renk_kodu)))
                    yaricap = min(4.0, cubuk_g / 2.5, ch / 2)
                    p.drawRoundedRect(QRectF(bx, by, cubuk_g, ch), yaricap, yaricap)

                if deger_etiketi_goster and v > 0:
                    p.setPen(QColor("#475569"))
                    p.setFont(QFont("Segoe UI", 8))
                    p.drawText(QRectF(bx - 12, by - 16, cubuk_g + 24, 14),
                               Qt.AlignCenter, _kisa_sayi(v))

            if i % etiket_adimi == 0:
                p.setPen(QColor("#475569"))
                p.setFont(QFont("Segoe UI", 8))
                p.drawText(QRectF(sol + grup_genislik * i - 4, ust + h + 6, grup_genislik + 8, 18),
                           Qt.AlignCenter, str(etiket))

        # Dinamik aralıklı üst lejant
        x = sol
        lejant_font = QFont("Segoe UI", 8)
        p.setFont(lejant_font)
        fm = QFontMetrics(lejant_font)
        for ad, renk_kodu, _ in self.seriler:
            metin_w = fm.horizontalAdvance(ad) + 8
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(renk_kodu)))
            p.drawRoundedRect(QRectF(x, 8, 10, 10), 3, 3)
            p.setPen(QColor("#334155"))
            p.drawText(QRectF(x + 15, 4, metin_w, 18), Qt.AlignLeft | Qt.AlignVCenter, ad)
            x += 15 + metin_w + 14