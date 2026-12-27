"""Uygulamanin gorunumu (Qt Style Sheet - QSS)."""

STIL = """
* {
    font-family: 'Segoe UI';
    font-size: 10pt;
}

QMainWindow, QDialog {
    background: #f4f6f9;
    color: #0f172a;
}

QScrollArea {
    border: none;
    background: transparent;
}

/* Sol navigasyon menusu */
#solPanel {
    background: #0f172a;
}
#logo {
    background: #0f172a;
    color: #ffffff;
    font-size: 19pt;
    font-weight: bold;
    padding: 20px 18px 2px 18px;
}
#logoAlt {
    background: #0f172a;
    color: #94a3b8;
    font-size: 8.5pt;
    padding: 0 18px 14px 18px;
}
#solAyirici {
    background: #1e293b;
    max-height: 1px;
    margin: 0 14px 6px 14px;
}
#yanMenu {
    background: #0f172a;
    border: none;
    color: #cbd5e1;
    padding: 4px 0;
    outline: 0;
    font-size: 10pt;
}
#yanMenu::item {
    padding: 10px 16px;
    border-radius: 7px;
    margin: 2px 10px;
}
#yanMenu::item:selected {
    background: #2563eb;
    color: #ffffff;
    font-weight: bold;
}
#yanMenu::item:hover:!selected {
    background: #1e293b;
    color: #f8fafc;
}
#kullaniciKutusu {
    background: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px 12px;
    margin: 8px 12px 8px 12px;
    font-size: 9pt;
}
QPushButton#cikisBtn {
    background: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: bold;
    margin: 0 12px 14px 12px;
}
QPushButton#cikisBtn:hover {
    background: #dc2626;
    color: #ffffff;
    border-color: #dc2626;
}

/* Sayfa basliklari */
#sayfaBaslik {
    font-size: 17pt;
    font-weight: bold;
    color: #0f172a;
    margin-bottom: 2px;
}

/* KPI Kartlari */
#kart {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}
#kartBaslik {
    color: #64748b;
    font-size: 9pt;
    font-weight: bold;
}
#kartDeger {
    color: #0f172a;
    font-size: 18pt;
    font-weight: bold;
}
#kartAlt {
    color: #475569;
    font-size: 9pt;
}

/* Grup kutulari (kart gorunumlu) */
QGroupBox {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    margin-top: 16px;
    padding: 14px 12px 12px 12px;
    font-weight: bold;
    font-size: 10pt;
    color: #0f172a;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 0 6px;
    color: #1e293b;
}

/* Butonlar */
QPushButton {
    background: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 6px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background: #f8fafc;
    border-color: #94a3b8;
}
QPushButton:pressed {
    background: #f1f5f9;
}
QPushButton#birincil {
    background: #2563eb;
    color: #ffffff;
    border: 1px solid #2563eb;
    font-weight: bold;
}
QPushButton#birincil:hover {
    background: #1d4ed8;
    border-color: #1d4ed8;
}
QPushButton#aiBtn {
    background: #eef2ff;
    color: #4338ca;
    border: 1px solid #c7d2fe;
    font-weight: bold;
}
QPushButton#aiBtn:hover {
    background: #e0e7ff;
    border-color: #a5b4fc;
}
QPushButton#tehlike {
    background: #fef2f2;
    color: #b91c1c;
    border: 1px solid #fecaca;
    font-weight: bold;
}
QPushButton#tehlike:hover {
    background: #fee2e2;
    border-color: #fca5a5;
}
QPushButton:disabled {
    color: #94a3b8;
    background: #f1f5f9;
    border-color: #e2e8f0;
}

/* Giris ve secim alanlari */
QLineEdit, QComboBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {
    background: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 6px 10px;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QTextEdit:focus {
    border: 1px solid #2563eb;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    selection-background-color: #eff6ff;
    selection-color: #1d4ed8;
    outline: 0;
}

/* Tablolar */
QTableWidget {
    background: #ffffff;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    gridline-color: #f1f5f9;
    alternate-background-color: #f8fafc;
    selection-background-color: #eff6ff;
    selection-color: #0f172a;
    outline: 0;
}
QTableWidget::item {
    padding: 4px 8px;
    border-bottom: 1px solid #f1f5f9;
}
QHeaderView::section {
    background: #f8fafc;
    color: #475569;
    border: none;
    border-bottom: 1px solid #e2e8f0;
    padding: 8px 8px;
    font-weight: bold;
    font-size: 9pt;
}

/* Listeler ve metin alanlari */
QListWidget {
    background: #ffffff;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    outline: 0;
}
QListWidget::item {
    padding: 8px 10px;
    border-bottom: 1px solid #f1f5f9;
}
QListWidget::item:selected {
    background: #eff6ff;
    color: #0f172a;
}
QTextBrowser {
    background: #ffffff;
    color: #1e293b;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 10px;
}

/* Sekmeler */
QTabWidget::pane {
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    background: #ffffff;
    top: -1px;
}
QTabBar::tab {
    background: #e2e8f0;
    color: #475569;
    padding: 7px 16px;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    margin-right: 4px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #2563eb;
    font-weight: bold;
    border: 1px solid #e2e8f0;
    border-bottom: 1px solid #ffffff;
}

/* Ilerleme cubugu */
QProgressBar {
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    text-align: center;
    background: #f1f5f9;
    color: #0f172a;
    height: 16px;
    font-size: 8.5pt;
}
QProgressBar::chunk {
    background: #2563eb;
    border-radius: 5px;
}

/* Sade scrollbar tasarimi */
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #cbd5e1;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    height: 0px;
}
QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #cbd5e1;
    border-radius: 4px;
    min-width: 28px;
}
QScrollBar::handle:horizontal:hover {
    background: #94a3b8;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
    width: 0px;
}

/* Uyari ve bilgi kutulari */
#uyariKutusu {
    background: #fef3c7;
    border: 1px solid #fde68a;
    border-radius: 8px;
    padding: 10px 12px;
    color: #92400e;
}
#bilgiNotu {
    color: #64748b;
    font-size: 8.5pt;
}
"""