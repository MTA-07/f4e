from PyQt5.QtCore import Qt
"""
F4E Masaüstü Uygulaması (PyQt5) - Başlangıç noktası.

Çalıştırma:  python desktop/main.py   (veya kök klasördeki "F4E_Baslat.bat")

1. Python FastAPI backend'i (port 8000) arka planda otomatik başlatılır.
2. Giriş penceresi açılır.
3. Başarılı girişten sonra ana pencere gösterilir.
"""
import os
import socket
import sys
import threading
import time

from PyQt5.QtWidgets import QApplication, QMessageBox

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(KOK, "backend")
sys.path.insert(0, BACKEND)                       # backend'deki "app" paketi için
sys.path.insert(0, os.path.dirname(__file__))     # desktop modülleri için


def port_acik_mi(port=8000):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def backend_baslat():
    """Backend zaten çalışmıyorsa uvicorn'u ayrı bir iş parçacığında başlatır."""
    if port_acik_mi():
        return True
    import uvicorn
    from app.main import app

    sunucu = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000, log_level="warning"))
    threading.Thread(target=sunucu.run, daemon=True).start()
    for _ in range(60):  # en fazla ~30 sn bekle
        if port_acik_mi():
            return True
        time.sleep(0.5)
    return False


def main():
    QApplication.setAttribute(Qt.AA_DisableWindowContextHelpButton, True)
    uygulama = QApplication(sys.argv)
    from stil import STIL
    uygulama.setStyleSheet(STIL)

    if not backend_baslat():
        QMessageBox.critical(None, "F4E", "Backend sunucusu başlatılamadı (port 8000).")
        return 1

    from ana_pencere import AnaPencere
    from api_client import api
    from giris_penceresi import GirisPenceresi

    pencereler = {}

    def giris_goster():
        if "ana" in pencereler:
            pencereler.pop("ana").close()
        api.cikis_yap()
        giris = GirisPenceresi()
        if giris.exec_() != GirisPenceresi.Accepted:
            uygulama.quit()
            return
        ana = AnaPencere()
        ana.cikis_istendi.connect(giris_goster)
        pencereler["ana"] = ana
        ana.show()

    giris_goster()
    if "ana" not in pencereler:
        return 0
    return uygulama.exec_()


if __name__ == "__main__":
    sys.exit(main())
