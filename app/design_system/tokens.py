"""Tokens e estilos compartilhados da identidade da Central de DGs."""

COLORS = {
    "background": "#10131C",
    "sidebar": "#151A25",
    "surface": "#1A2030",
    "surface_hover": "#252E40",
    "border": "#354056",
    "primary": "#E9BC82",
    "primary_hover": "#F4D5AB",
    "gold": "#E9BC82",
    "text": "#F3F5F9",
    "muted": "#ACB7CB",
}

# A Central tem identidade fixa; configurações de opacidade só atingem DGs.
BASE_QSS = """
QWidget#dashboard, QDialog#settingsDialog {
    background: #10131C; color: #F3F5F9;
    font-family: 'Segoe UI'; font-size: 13px;
}
QFrame#topBar { background: #151A25; border-bottom: 1px solid #354056; }
QLabel#brandMark { color: #10131C; background: #E9BC82; border-radius: 9px; font-size: 17px; font-weight: 800; }
QLabel#brand { color: #F3F5F9; font-size: 18px; font-weight: 700; }
QLabel#heading { color: #F3F5F9; font-size: 30px; font-weight: 700; }
QLabel#sectionHeading { color: #F3F5F9; font-size: 19px; font-weight: 700; }
QLabel#subheading, QLabel#cardDetail, QLabel#resultsCount { color: #ACB7CB; font-size: 12px; }
QLabel#cardTitle { color: #F3F5F9; font-size: 17px; font-weight: 700; }
QLabel#cardCode { color: #ACB7CB; font-size: 11px; font-weight: 700; }
QFrame#dungeonCard { background: #1A2030; border: 1px solid #354056; border-radius: 12px; }
QFrame#dungeonCard:hover { border-color: #64748D; }
QLineEdit, QComboBox, QTableWidget { background: #1A2030; border: 1px solid #354056; border-radius: 8px; padding: 8px; color: #F3F5F9; }
QLineEdit:focus, QComboBox:focus { border-color: #E9BC82; }
QPushButton { background: #252E40; border: 1px solid #43516B; border-radius: 8px; padding: 8px 13px; color: #F3F5F9; font-size: 12px; font-weight: 600; }
QPushButton:hover { background: #34415A; border-color: #8494B0; }
QPushButton:focus { border: 1px solid #E9BC82; }
QPushButton:disabled { background: #202633; color: #8993A4; border-color: #354056; }
QPushButton#primaryAction, QPushButton#saveSettings { background: #E9BC82; color: #211A12; border-color: #E9BC82; }
QPushButton#primaryAction:hover, QPushButton#saveSettings:hover { background: #F4D5AB; }
QPushButton#filter { background: transparent; border-color: #354056; }
QPushButton#filter:checked { background: #E9BC82; border-color: #E9BC82; color: #211A12; }
QPushButton#filter:hover:!checked { background: #252E40; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 9px; margin: 3px 0; }
QScrollBar::handle:vertical { background: #52617B; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #8291A9; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QLabel#emptyState { background: #1A2030; border: 1px solid #354056; border-radius: 12px; color: #ACB7CB; padding: 24px; font-size: 14px; }
"""

SETTINGS_QSS = BASE_QSS + """
QDialog#settingsDialog QLabel, QCheckBox { color: #DCE3EF; }
QDialog#settingsDialog QLabel#subheading { color: #ACB7CB; }
QFrame#settingsSection { background: #151A25; border: 1px solid #354056; border-radius: 10px; }
QLabel#sectionHeading { color: #E9BC82; font-weight: 700; font-size: 15px; }
QLabel#artPreview { background: #10131C; border: 1px solid #354056; border-radius: 7px; }
QComboBox QAbstractItemView { background: #1A2030; color: #F3F5F9; selection-background-color: #475675; }
QCheckBox { spacing: 8px; padding: 5px 0; }
QTableWidget { gridline-color: #354056; alternate-background-color: #151A25; }
QHeaderView::section { background: #252E40; color: #E6EAF3; border: none; border-bottom: 1px solid #43516B; padding: 9px; }
QTabWidget::pane { border: 1px solid #354056; border-radius: 8px; background: #10131C; }
QTabBar::tab { background: transparent; color: #ACB7CB; padding: 12px 22px; border-bottom: 2px solid transparent; }
QTabBar::tab:selected { color: #E9BC82; border-bottom: 2px solid #E9BC82; font-weight: 700; }
QSlider::groove:horizontal { height: 5px; background: #354056; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #E9BC82; border-radius: 2px; }
QSlider::handle:horizontal { width: 15px; background: #F4D5AB; border-radius: 7px; margin: -5px 0; }
QPushButton:checked { border-color: #E9BC82; color: #E9BC82; }
"""
