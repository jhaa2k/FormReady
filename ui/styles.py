# SPDX-License-Identifier: AGPL-3.0-or-later
"""Modern and dark QSS theme. Utility interface with compact, readable controls."""
from pathlib import Path

def stylesheet(dark=False):
    """Return the full palette and widget rules."""
    bg="#111827" if dark else "#F4F6F9"
    panel="#182335" if dark else "#FFFFFF"
    edge="#344155" if dark else "#E2E8F0"
    text="#F1F5F9" if dark else "#142033"
    mute="#A6B5C9" if dark else "#64748B"
    field="#202D42" if dark else "#FFFFFF"
    assets=(Path(__file__).resolve().parents[1]/"assets").as_posix()
    theme="dark" if dark else "light"
    return f"""
    QWidget {{font-family:'Segoe UI','Nirmala UI',sans-serif; font-size:13px; color:{text};}}
    QMainWindow, QWidget#workspace, QScrollArea, QScrollArea>QWidget>QWidget {{background:{bg};}}
    QFrame#sidebar {{background:#0F172A; border:none;}}
    QFrame#sidebar QLabel {{color:#E2E8F0;}}
    QLabel#brand {{font-size:20px; font-weight:700; color:white;}}
    QLabel#sidebarSecondary {{color:#94A3B8; font-size:12px;}}
    QPushButton#nav {{background:transparent; color:#CBD5E1; border:0; text-align:left; padding:11px 14px; border-radius:8px; font-weight:600;}}
    QPushButton#nav:hover {{background:#1E293B; color:white;}}
    QPushButton#nav:checked {{background:#2563EB; color:white;}}
    QFrame#card {{background:{panel}; border:1px solid {edge}; border-radius:12px;}}
    QLabel#heading {{font-size:25px; font-weight:700; color:{text};}}
    QLabel#section {{font-size:15px; font-weight:700;}}
    QLabel#muted {{color:{mute}; font-size:12px;}}
    QLabel#metric {{font-size:18px; font-weight:700; color:#2563EB;}}
    QPushButton {{border:1px solid {edge}; background:{panel}; border-radius:8px; padding:8px 12px; min-height:18px;}}
    QPushButton:hover {{border-color:#2563EB;}}
    QPushButton#primary {{background:#2563EB; color:white; border:0; font-weight:700; padding:11px 16px;}}
    QPushButton#primary:hover {{background:#1D4ED8;}}
    QPushButton:disabled {{color:{mute}; background:{bg};}}
    QLineEdit,QSpinBox,QComboBox,QListWidget,QTextEdit,QPlainTextEdit {{background:{field}; color:{text}; border:1px solid {edge}; border-radius:8px; padding:7px; selection-background-color:#2563EB; selection-color:white;}}
    QComboBox QAbstractItemView {{background:{field}; color:{text}; selection-background-color:#2563EB;}}
    QListWidget::item {{padding:6px; border-radius:5px; color:{text};}}
    QListWidget::item:selected {{background:#2563EB; color:white;}}
    QListWidget::item:selected:!active {{background:#DCE8FE; color:#142033;}}
    QComboBox::drop-down {{subcontrol-origin:padding; subcontrol-position:top right; width:24px; border:none;}}
    QComboBox::down-arrow {{image:url("{assets}/down_{theme}.png"); width:12px; height:8px;}}
    QSpinBox::up-button {{subcontrol-origin:border; subcontrol-position:top right; width:20px; border:none;}}
    QSpinBox::down-button {{subcontrol-origin:border; subcontrol-position:bottom right; width:20px; border:none;}}
    QSpinBox::up-arrow {{image:url("{assets}/up_{theme}.png"); width:12px; height:8px;}}
    QSpinBox::down-arrow {{image:url("{assets}/down_{theme}.png"); width:12px; height:8px;}}
    QLineEdit:focus,QSpinBox:focus,QComboBox:focus {{border:1px solid #2563EB;}}
    QProgressBar {{background:{edge}; border:0; border-radius:5px; min-height:10px; color:{text}; text-align:center;}}
    QProgressBar::chunk {{background:#2563EB; border-radius:5px;}}
    QScrollBar:vertical {{background:transparent; width:9px;}}
    QScrollBar::handle:vertical {{background:#94A3B8; min-height:28px; border-radius:4px;}}
    QScrollBar::add-line,QScrollBar::sub-line {{height:0; width:0;}}
    QToolTip {{background:{panel}; color:{text}; border:1px solid {edge};}}
    """
MODERN_STYLE=stylesheet()
