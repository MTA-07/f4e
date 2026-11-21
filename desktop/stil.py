"""Uygulamanın görünümü (Qt Style Sheet - CSS benzeri)."""

STIL = """
* { font-family: 'Segoe UI'; font-size: 10pt; }
QMainWindow, QDialog { background: #f1f5f9; }

/* Sol menü */
#yanMenu { background: #0f172a; border: none; color: #cbd5e1; padding-top: 8px; outline: 0; }
#yanMenu::item { padding: 11px 16px; border-radius: 6px; margin: 2px 8px; }
#yanMenu::item:selected { background: #2563eb; color: white; }
#yanMenu::item:hover:!selected { background: #1e293b; }
#logo { background: #0f172a; color: white; font-size: 18pt; font-weight: bold; padding: 16px; }
#logoAlt { background: #0f172a; color: #94a3b8; font-size: 8pt; padding: 0 16px 10px 16px; }
#kullaniciKutusu { background: #0f172a; color: #e2e8f0; padding: 12px 16px; }

#sayfaBaslik { font-size: 16pt; font-weight: bold; color: #0f172a; margin-bottom: 4px; }

/* Kartlar */
#kart { background: white; border: 1px solid #e2e8f0; border-radius: 10px; }
#kartBaslik { color: #64748b; font-size: 9pt; }
#kartDeger { color: #0f172a; font-size: 15pt; font-weight: bold; }
#kartAlt { font-size: 9pt; }

QGroupBox { background: white; border: 1px solid #e2e8f0; border-radius: 10px;
            margin-top: 14px; padding: 12px 8px 8px 8px; font-weight: bold; color: #0f172a; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; }

QPushButton { background: white; border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 14px; }
QPushButton:hover { background: #f8fafc; border-color: #94a3b8; }
QPushButton#birincil { background: #2563eb; color: white; border: none; font-weight: bold; }
QPushButton#birincil:hover { background: #1d4ed8; }
QPushButton#tehlike { background: #fee2e2; color: #b91c1c; border: 1px solid #fecaca; }
QPushButton:disabled { color: #94a3b8; background: #f1f5f9; }

QLineEdit, QComboBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {
    background: white; border: 1px solid #cbd5e1; border-radius: 6px; padding: 5px; }
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QDateEdit:focus { border-color: #2563eb; }

QTableWidget { background: white; border: 1px solid #e2e8f0; border-radius: 8px;
               gridline-color: #f1f5f9; alternate-background-color: #f8fafc;
               selection-background-color: #dbeafe; selection-color: #0f172a; }
QHeaderView::section { background: #f8fafc; color: #475569; border: none;
                       border-bottom: 1px solid #e2e8f0; padding: 6px; font-weight: bold; }
QListWidget { background: white; border: 1px solid #e2e8f0; border-radius: 8px; }
QListWidget::item { padding: 6px; }
QListWidget::item:selected { background: #dbeafe; color: #0f172a; }
QTextBrowser { background: white; border: 1px solid #e2e8f0; border-radius: 8px; padding: 6px; }
QTabWidget::pane { border: none; }
QProgressBar { border: 1px solid #e2e8f0; border-radius: 5px; text-align: center; background: #f8fafc; height: 14px; }
QProgressBar::chunk { background: #2563eb; border-radius: 4px; }
#uyariKutusu { background: #fef3c7; border: 1px solid #fde68a; border-radius: 8px; padding: 10px; color: #92400e; }
#bilgiNotu { color: #64748b; font-size: 8pt; }
"""
