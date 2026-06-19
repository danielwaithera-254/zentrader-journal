import sys
import os
import sqlite3
import json
import calendar
import random
from datetime import datetime, timedelta, date

import pandas as pd
import numpy as np
import math

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QStackedWidget, QLabel,
    QTableWidget, QTableWidgetItem, QFormLayout, QLineEdit,
    QDateEdit, QDoubleSpinBox, QComboBox, QTextEdit, QFileDialog, QMessageBox,
    QDialog, QDialogButtonBox, QSizePolicy, QHeaderView, QFrame,
    QScrollArea, QColorDialog, QGridLayout, QCheckBox, QSpinBox
)
from PySide6.QtCore import Qt, QDate, QRectF, QPointF, QSize
from PySide6.QtGui import (
    QColor, QFont, QPainter, QPen, QBrush,
    QPainterPath, QFontDatabase, QPalette
)

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

DB_NAME = "zenjournal.db"
SETTINGS_FILE = "zenjournal_settings.json"
MT5_CONFIG_FILE = "mt5_config.json"

# ========== SETTINGS ==========
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {
        'theme': 'dark',
        'bg_color': '#0F1115',
        'graph_color': '#3B82F6',
        'chart_palette': ['#22C55E', '#3B82F6', '#EF4444', '#FACC15']
    }

def save_settings(settings):
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings, f, indent=2)

# ========== MT5 CONFIG ==========
def load_mt5_config():
    if os.path.exists(MT5_CONFIG_FILE):
        try:
            with open(MT5_CONFIG_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {'login': '', 'password': '', 'server': '', 'enabled': False}

def save_mt5_config(cfg):
    with open(MT5_CONFIG_FILE, 'w') as f:
        json.dump(cfg, f, indent=2)

# ========== THEME ==========
class Theme:
    DARK = {
        'name': 'dark',
        'bg': '#0F1115',
        'surface': '#161A22',
        'surface_dim': '#0F1115',
        'surface_bright': '#1C2230',
        'container_lowest': '#111827',
        'container_low': '#1C2230',
        'container': '#1C2230',
        'container_high': '#2A3242',
        'container_highest': '#374151',
        'border': '#2A3242',
        'on_surface': '#E6E8EC',
        'on_surface_variant': '#A7AFBE',
        'on_surface_muted': '#6B7280',
        'primary': '#3B82F6',
        'on_primary': '#ffffff',
        'primary_container': '#3B82F6',
        'profit': '#22C55E',
        'loss': '#EF4444',
        'warning': '#FACC15',
        'violet': '#A855F7',
        'chart_bg': '#161A22',
        'chart_grid': '#2A3242',
        'sidebar_bg': '#111827',
        'card_bg': '#1C2230',
        'gauge_bg': '#2A3242',
        'cal_bg': '#1C2230',
        'cal_win_bg': '#14532D',
        'cal_loss_bg': '#3F1D1D',
        'cal_neutral_bg': '#374151',
        'cal_win_text': '#22C55E',
        'cal_loss_text': '#EF4444',
        'cal_neutral_text': '#6B7280',
        'btn_bg': '#1C2230',
        'btn_hover': '#2563EB',
        'btn_text': '#E6E8EC',
        'input_bg': '#1C2230',
        'input_border': '#2A3242',
        'tag_bg': 'rgba(34,197,94,0.10)',
        'table_header_bg': '#2A3242',
        'table_header_text': '#A7AFBE',
        'table_grid': '#2A3242',
        'topbar_bg': '#161A22',
        'topbar_border': '#2A3242',
    }

    LIGHT = {
        'name': 'light',
        'bg': '#f0f2f5',
        'surface': '#ffffff',
        'surface_dim': '#e8eaed',
        'surface_bright': '#fafafa',
        'container_lowest': '#ffffff',
        'container_low': '#f5f5f5',
        'container': '#ffffff',
        'container_high': '#eeeeee',
        'container_highest': '#e0e0e0',
        'border': '#d0d0d0',
        'on_surface': '#1a1a1a',
        'on_surface_variant': '#555555',
        'on_surface_muted': '#888888',
        'primary': '#00b894',
        'on_primary': '#ffffff',
        'primary_container': '#00b894',
        'profit': '#00b894',
        'loss': '#e74c3c',
        'violet': '#6366F1',
        'chart_bg': '#ffffff',
        'chart_grid': '#e0e0e0',
        'sidebar_bg': '#ffffff',
        'card_bg': '#ffffff',
        'gauge_bg': '#e0e0e0',
        'cal_bg': '#ffffff',
        'cal_win_bg': '#d4edda',
        'cal_loss_bg': '#f8d7da',
        'cal_neutral_bg': '#f5f5f5',
        'cal_win_text': '#155724',
        'cal_loss_text': '#721c24',
        'cal_neutral_text': '#999999',
        'btn_bg': '#ffffff',
        'btn_hover': '#f0f0f0',
        'btn_text': '#555555',
        'input_bg': '#ffffff',
        'tag_bg': '#e8f5e9',
    }

    def __init__(self):
        self.settings = load_settings()
        self.mode = self.settings.get('theme', 'dark')
        self.c = dict(self.DARK if self.mode == 'dark' else self.LIGHT)
        self._apply_custom()

    def _apply_custom(self):
        bg = self.settings.get('bg_color')
        gr = self.settings.get('graph_color')
        if bg and len(bg) == 7 and bg[0] == '#':
            self.c['bg'] = bg
        if gr and len(gr) == 7 and gr[0] == '#':
            self.c['primary'] = gr

    def toggle(self):
        self.mode = 'light' if self.mode == 'dark' else 'dark'
        self.c = dict(self.LIGHT if self.mode == 'light' else self.DARK)
        self._apply_custom()
        self.settings['theme'] = self.mode
        save_settings(self.settings)
        return self.c

    def set_custom_color(self, key, value):
        self.c[key] = value
        self.settings[key] = value
        save_settings(self.settings)

# ========== DATABASE ==========
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL, symbol TEXT NOT NULL, direction TEXT NOT NULL,
        entry_price REAL, exit_price REAL, quantity REAL NOT NULL,
        pnl REAL NOT NULL, commission REAL DEFAULT 0, strategy TEXT,
        tags TEXT, emotions TEXT, notes TEXT, screenshot_path TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS strategies (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, description TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS playbooks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL,
        conditions TEXT, trade_ids TEXT)''')
    conn.commit()
    conn.close()

if os.path.exists(DB_NAME):
    os.remove(DB_NAME)
init_db()

# ========== UTILITY ==========
def get_trades_df():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM trades ORDER BY date", conn)
    conn.close()
    if df.empty:
        return df
    df['date'] = pd.to_datetime(df['date'])
    df['pnl'] = df['pnl'].astype(float)
    return df

def get_daily_stats(df):
    if df.empty:
        return {}
    daily = df.groupby(df['date'].dt.date).agg(total_pnl=('pnl','sum'), trade_count=('pnl','count')).to_dict('index')
    return daily

def gen_demo_data(count=50):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    syms = ['EURUSD','GBPUSD','USDJPY','BTCUSD','ETHUSD','XAUUSD','AAPL','TSLA','SPY','QQQ']
    strats = ['Breakout','Scalping','Swing','Trend Following','Mean Reversion']
    emotions = ['Confident','Neutral','Anxious','Focused','Tired']
    base = date.today() - timedelta(days=120)
    for i in range(count):
        d = base + timedelta(days=random.randint(0,119))
        sym = random.choice(syms)
        direction = random.choice(['Long','Short'])
        entry = round(random.uniform(50,500),2)
        ex = round(entry * (1 + random.uniform(-0.05,0.08)),2)
        qty = random.randint(1,100)
        pnl = round((ex - entry) * qty * (-1 if direction == 'Short' else 1) - random.uniform(0,10), 2)
        comm = round(random.uniform(0.5,5),2)
        strat = random.choice(strats)
        emotion = random.choice(emotions)
        c.execute('''INSERT INTO trades (date,symbol,direction,entry_price,exit_price,quantity,pnl,commission,strategy,tags,emotions,notes)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
            (d.isoformat(),sym,direction,entry,ex,qty,pnl,comm,strat,'demo',emotion,'Demo trade'))
    conn.commit()
    conn.close()

# ========== FONT HELPERS ==========
FONT_UI = 'Segoe UI'
FONT_MONO = 'Consolas'

def font_ui(size=13, weight=QFont.Normal):
    f = QFont(FONT_UI, size, weight)
    return f

def font_mono(size=12, weight=QFont.Normal):
    f = QFont(FONT_MONO, size, weight)
    return f

# ========== CUSTOM WIDGETS ==========

class MetricCard(QFrame):
    def __init__(self, title="", value="-", subtitle="", color="#22C55E", theme=None, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._color = color
        self.setObjectName("card")
        self.setFixedHeight(88)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(2)

        self.title_lbl = QLabel(title.upper())
        self.title_lbl.setFont(font_mono(10, QFont.Bold))

        val_row = QHBoxLayout()
        val_row.setSpacing(8)
        self.value_lbl = QLabel(value)
        self.value_lbl.setFont(font_ui(28, QFont.Bold))
        val_row.addWidget(self.value_lbl)
        val_row.addStretch()
        self.badge_lbl = QLabel("")
        self.badge_lbl.setFont(font_mono(10, QFont.Bold))
        val_row.addWidget(self.badge_lbl)

        layout.addWidget(self.title_lbl)
        layout.addLayout(val_row)
        if subtitle:
            self.sub_lbl = QLabel(subtitle)
            self.sub_lbl.setFont(font_mono(10))
            layout.addWidget(self.sub_lbl)

        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c if theme else Theme.DARK
        self.setStyleSheet(f"QFrame#card {{ background-color: {c['container']}; border-radius: 6px; border: 1px solid {c['border']}; }}")
        self.title_lbl.setStyleSheet(f"color: {c['on_surface_muted']}; background: transparent; letter-spacing: 1px;")
        self.value_lbl.setStyleSheet(f"color: {self._color}; background: transparent;")
        self.badge_lbl.setStyleSheet(f"color: {self._color}; background: transparent;")

    def update_value(self, value, color=None, badge=None):
        if color:
            self._color = color
        self.value_lbl.setText(str(value))
        if badge is not None:
            self.badge_lbl.setText(badge)
        c = self._theme.c if self._theme else Theme.DARK
        self.value_lbl.setStyleSheet(f"color: {self._color}; background: transparent;")


class GaugeArc(QWidget):
    def __init__(self, value=0, max_val=100, label="", unit="%", color="#22C55E", theme=None, parent=None):
        super().__init__(parent)
        self._value = value
        self._max = max_val
        self._label = label
        self._unit = unit
        self._color = color
        self._theme = theme
        self.setMinimumSize(110, 76)

    def set_value(self, v):
        self._value = v
        self.update()

    def set_theme(self, theme):
        self._theme = theme
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self._theme.c if self._theme else Theme.DARK
        w, h = self.width(), self.height()
        cx, cy = w/2, h*0.66
        r = min(w*0.40, h*0.72)
        t = max(3, r*0.20)

        pen = QPen(QColor(c['gauge_bg']), t, Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        rect = QRectF(cx-r, cy-r, r*2, r*2)
        p.drawArc(rect, 210*16, -240*16)

        if self._max > 0:
            frac = min(1.0, max(0.0, self._value/self._max))
            span = int(-240*16*frac)
            if span != 0:
                pen2 = QPen(QColor(self._color), t, Qt.SolidLine, Qt.RoundCap)
                p.setPen(pen2)
                p.drawArc(rect, 210*16, span)

        val_s = f"{self._value:.1f}{self._unit}"
        fnt = font_ui(int(r*0.26), QFont.Bold)
        p.setFont(fnt)
        p.setPen(QColor(c['on_surface']))
        p.drawText(QRectF(0, cy-r*0.3, w, r*0.5), Qt.AlignCenter, val_s)

        fnt2 = font_mono(max(6, int(r*0.14)))
        p.setFont(fnt2)
        p.setPen(QColor(c['on_surface_muted']))
        p.drawText(QRectF(0, h*0.76, w, h*0.24), Qt.AlignCenter, self._label.upper())


class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=3, dpi=100, theme=None):
        self._theme = theme
        bg = theme.c['chart_bg'] if theme else '#151921'
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor=bg)
        super().__init__(self.fig)
        self.setParent(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.updateGeometry()
        self.fig.subplots_adjust(left=0.06, right=0.97, top=0.92, bottom=0.12)

    def set_theme(self, theme):
        self._theme = theme
        self.fig.patch.set_facecolor(theme.c['chart_bg'])

    def clear(self):
        self.fig.clear()


class RadarChartWidget(QWidget):
    def __init__(self, labels=None, scores=None, theme=None, parent=None):
        super().__init__(parent)
        self._labels = labels or []
        self._scores = scores or []
        self._theme = theme
        self.setMinimumSize(220, 220)

    def set_data(self, labels, scores):
        self._labels = labels
        self._scores = scores
        self.update()

    def paintEvent(self, event):
        if not self._labels or not self._scores:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self._theme.c if self._theme else Theme.DARK
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        radius = min(w, h) * 0.35
        n = len(self._labels)
        angles = [i * 2 * math.pi / n - math.pi / 2 for i in range(n)]

        # Grid circles
        for level in [0.25, 0.5, 0.75, 1.0]:
            r = radius * level
            path = QPainterPath()
            for i, a in enumerate(angles):
                x = cx + r * math.cos(a)
                y = cy + r * math.sin(a)
                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            path.closeSubpath()
            p.setPen(QPen(QColor(c['chart_grid']), 1))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

        # Axes lines
        for a in angles:
            p.setPen(QPen(QColor(c['chart_grid']), 1))
            p.drawLine(int(cx), int(cy), int(cx + radius * math.cos(a)), int(cy + radius * math.sin(a)))

        # Data polygon
        data_path = QPainterPath()
        for i, (a, s) in enumerate(zip(angles, self._scores)):
            r = radius * min(s / 100, 1.0)
            x = cx + r * math.cos(a)
            y = cy + r * math.sin(a)
            if i == 0:
                data_path.moveTo(x, y)
            else:
                data_path.lineTo(x, y)
        data_path.closeSubpath()
        p.setBrush(QBrush(QColor(59, 130, 246, 50)))
        p.setPen(QPen(QColor('#3B82F6'), 2))
        p.drawPath(data_path)

        # Data points
        for a, s in zip(angles, self._scores):
            r = radius * min(s / 100, 1.0)
            x = cx + r * math.cos(a)
            y = cy + r * math.sin(a)
            p.setBrush(QBrush(QColor('#3B82F6')))
            p.setPen(Qt.NoPen)
            p.drawEllipse(int(x - 3), int(y - 3), 6, 6)

        # Labels
        fnt = font_mono(8)
        p.setFont(fnt)
        for i, (a, lbl) in enumerate(zip(angles, self._labels)):
            lx = cx + (radius + 25) * math.cos(a)
            ly = cy + (radius + 25) * math.sin(a)
            p.setPen(QColor(c['on_surface_variant']))
            p.drawText(QRectF(int(lx - 40), int(ly - 10), 80, 20), Qt.AlignCenter, lbl)
            # Score near point
            sx = cx + (radius * min(self._scores[i] / 100, 1.0) + 10) * math.cos(a)
            sy = cy + (radius * min(self._scores[i] / 100, 1.0) + 10) * math.sin(a)
            p.setPen(QColor(c['on_surface_muted']))
            p.setFont(font_mono(7))
            p.drawText(QRectF(int(sx - 15), int(sy - 8), 30, 16), Qt.AlignCenter, f"{self._scores[i]:.0f}")

    def set_theme(self, theme):
        self._theme = theme
        self.update()


# ========== SIDEBAR WIDGET ==========
class SidebarWidget(QWidget):
    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self.setObjectName("sidebar")
        self.setFixedWidth(200)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(2)

        self.logo = QLabel("ZENTRADER")
        self.logo.setObjectName("logo")
        layout.addWidget(self.logo)

        self.tabs = ["Dashboard", "Entry", "Log", "Playbooks", "Import/Export", "Calendar"]
        self.buttons = []
        for text in self.tabs:
            btn = QPushButton(f"  {text}")
            btn.setObjectName("nav_btn")
            btn.setCursor(Qt.PointingHandCursor)
            layout.addWidget(btn)
            self.buttons.append(btn)

        layout.addStretch()
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['sidebar_bg']}; border-right: 1px solid {c['border']};")
        self.logo.setStyleSheet(f"color: {c['primary']}; font-size: 14px; font-weight: bold; padding: 8px 16px 20px 16px; letter-spacing: 3px;")

        for btn in self.buttons:
            btn.setStyleSheet(f"""
                QPushButton {{
                    text-align: left; padding: 9px 16px; font-size: 12px;
                    color: {c['on_surface_muted']}; border: none; background: transparent;
                    border-radius: 0px; font-family: '{FONT_UI}';
                }}
                QPushButton:hover {{
                    background-color: {c['container_low']}; color: {c['on_surface']};
                    border-left: 2px solid {c['primary']};
                }}
                QPushButton#active {{
                    background-color: {c['container_low']}; color: {c['on_surface']};
                    border-left: 2px solid {c['primary']};
                }}
            """)



    def highlight_tab(self, name):
        for btn in self.buttons:
            btn.setObjectName("")
        for btn in self.buttons:
            if btn.text().strip() == name:
                btn.setObjectName("active")
                break
        c = self._theme.c
        for btn in self.buttons:
            extra = ""
            if btn.objectName() == "active":
                extra = f"background-color: {c['container_low']}; color: {c['on_surface']}; border-left: 2px solid {c['primary']};"
            btn.setStyleSheet(f"""
                QPushButton {{
                    text-align: left; padding: 9px 16px; font-size: 12px;
                    color: {c['on_surface_muted']}; border: none; background: transparent;
                    border-radius: 0px; font-family: '{FONT_UI}';
                    {extra}
                }}
                QPushButton:hover {{
                    background-color: {c['container_low']}; color: {c['on_surface']};
                    border-left: 2px solid {c['primary']};
                }}
            """)


# ========== TOP BAR ==========
class TopBar(QWidget):
    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self.setFixedHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 4, 20, 4)
        layout.setSpacing(8)

        self.last_import = QLabel("Last import: -")
        layout.addWidget(self.last_import)
        layout.addStretch()

        self.filter_btn = QPushButton("FILTERS")
        self.daterange_btn = QPushButton("DATE RANGE")
        self.demo_btn = QPushButton("DEMO DATA")
        for btn in [self.filter_btn, self.daterange_btn, self.demo_btn]:
            btn.setObjectName("tb_btn")
            btn.setCursor(Qt.PointingHandCursor)
            layout.addWidget(btn)

        self.ai_btn = QPushButton("ASK ZELLA AI")
        self.ai_btn.setObjectName("ai_btn")
        self.ai_btn.setCursor(Qt.PointingHandCursor)
        layout.addWidget(self.ai_btn)

        self.share_btn = QPushButton("SHARE")
        self.share_btn.setObjectName("share_btn")
        self.share_btn.setCursor(Qt.PointingHandCursor)
        layout.addWidget(self.share_btn)

        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['surface']}; border-bottom: 1px solid {c['border']};")
        self.last_import.setStyleSheet(f"color: {c['on_surface_muted']}; font-size: 11px; font-family: '{FONT_UI}';")
        btn_s = f"""
            QPushButton {{
                background-color: {c['btn_bg']}; color: {c['btn_text']};
                border: 1px solid {c['border']}; border-radius: 4px;
                padding: 3px 12px; font-size: 10px; letter-spacing: 1px;
                font-family: '{FONT_MONO}'; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {c['btn_hover']}; color: {c['on_surface']}; }}
        """
        for btn in [self.filter_btn, self.daterange_btn, self.demo_btn]:
            btn.setStyleSheet(btn_s)
        self.ai_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent; color: {c['primary']};
                border: 1px solid {c['primary']}; border-radius: 4px;
                padding: 3px 12px; font-size: 10px; letter-spacing: 1px;
                font-family: '{FONT_MONO}'; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {c['primary']}; color: {c['on_primary']}; }}
        """)
        self.share_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {c['primary']}; color: {c['on_primary']};
                border: none; border-radius: 4px;
                padding: 3px 14px; font-size: 10px; letter-spacing: 1px;
                font-family: '{FONT_MONO}'; font-weight: bold;
            }}
            QPushButton:hover {{ opacity: 0.85; }}
        """)

    def set_last_import(self, text):
        self.last_import.setText(f"Last import: {text}")


# ========== DASHBOARD PAGE ==========
class DashboardPage(QWidget):
    def __init__(self, theme):
        super().__init__()
        self._theme = theme
        self._filter_symbol = None
        self._filter_strategy = None
        self._filter_from = None
        self._filter_to = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.topbar = TopBar(theme)
        self.topbar.demo_btn.clicked.connect(self._gen_demo)
        self.topbar.filter_btn.clicked.connect(self._show_filter)
        self.topbar.daterange_btn.clicked.connect(self._show_daterange)
        outer.addWidget(self.topbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setObjectName("dash_scroll")
        outer.addWidget(scroll)

        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 16, 20, 20)
        bl.setSpacing(14)

        # Row 1: 5 metric cards
        r1 = QHBoxLayout()
        r1.setSpacing(10)
        self.net_pnl_card = MetricCard("Net P&L", "$0.00", color="#22C55E", theme=theme)
        self.win_pct_card = MetricCard("Trade Win %", "0%", color="#22C55E", theme=theme)
        self.pf_card = MetricCard("Profit Factor", "0.00", color="#22C55E", theme=theme)
        self.day_win_card = MetricCard("Day Win %", "0%", color="#22C55E", theme=theme)
        self.avgwl_card = MetricCard("Avg Win/Loss", "$0.00", color="#22C55E", theme=theme)
        for w in [self.net_pnl_card, self.win_pct_card, self.pf_card, self.day_win_card, self.avgwl_card]:
            r1.addWidget(w, 1)
        bl.addLayout(r1)

        # Row 2: Zella Score section
        self.zella_widget = ZellaScoreWidget(theme)
        bl.addWidget(self.zella_widget)

        # Row 3: Two charts side by side
        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        self.canvas_cum = MplCanvas(self, width=5, height=3.5, dpi=90, theme=theme)
        self.canvas_cum.setMinimumHeight(260)
        cum_wrap = self._canvas_wrap(self.canvas_cum, "CUMULATIVE P&L")
        charts_row.addWidget(cum_wrap, 3)

        self.canvas_daily = MplCanvas(self, width=3.5, height=3.5, dpi=90, theme=theme)
        self.canvas_daily.setMinimumHeight(260)
        daily_wrap = self._canvas_wrap(self.canvas_daily, "NET DAILY P&L")
        charts_row.addWidget(daily_wrap, 2)

        bl.addLayout(charts_row)

        # Row 4: Tables row
        tables_row = QHBoxLayout()
        tables_row.setSpacing(12)

        self.recent_table = TradeTableWidget("RECENT TRADES", ["Close Date", "Symbol", "Direction", "P&L", "Status"], theme)
        tables_row.addWidget(self.recent_table, 3)

        self.open_table = TradeTableWidget("OPEN POSITIONS", ["Symbol", "Direction", "Size", "Open Price", "Current P&L"], theme)
        tables_row.addWidget(self.open_table, 2)

        bl.addLayout(tables_row)

        # Footer date range
        ftr = QHBoxLayout()
        ftr.setSpacing(20)
        self.start_lbl = QLabel("Start date: -")
        self.end_lbl = QLabel("End date: -")
        self.ftr_lbls = [self.start_lbl, self.end_lbl]
        ftr.addWidget(self.start_lbl)
        ftr.addWidget(self.end_lbl)
        ftr.addStretch()
        bl.addLayout(ftr)

        scroll.setWidget(body)
        self.apply_theme(theme)
        self.refresh()

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        self.topbar.apply_theme(theme)
        for card in [self.net_pnl_card, self.win_pct_card, self.pf_card, self.day_win_card, self.avgwl_card]:
            card.apply_theme(theme)
        self.zella_widget.apply_theme(theme)
        for cnv in [self.canvas_cum, self.canvas_daily]:
            cnv.set_theme(theme)
        self.recent_table.apply_theme(theme)
        self.open_table.apply_theme(theme)
        for lbl in self.ftr_lbls:
            lbl.setStyleSheet(f"color: {c['on_surface_muted']}; font-size: 10px; font-family: '{FONT_UI}';")
        scroll_area = self.findChild(QScrollArea, "dash_scroll")
        if scroll_area:
            scroll_area.setStyleSheet(f"""
                QScrollArea {{ border: none; background-color: {c['bg']}; }}
                QScrollBar:vertical {{ background: {c['surface']}; width: 6px; }}
                QScrollBar::handle:vertical {{ background: {c['container_highest']}; border-radius: 3px; }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
            """)

    def apply_filter(self, symbol=None, strategy=None, from_date=None, to_date=None):
        self._filter_symbol = symbol if symbol and symbol != 'All' else None
        self._filter_strategy = strategy if strategy and strategy != 'All' else None
        self._filter_from = from_date
        self._filter_to = to_date
        self.refresh()

    def _card_wrap(self, widget, title=""):
        c = self._theme.c
        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(f"QFrame#card {{ background-color: {c['container']}; border-radius: 6px; border: 1px solid {c['border']}; }}")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(2)
        if title:
            lbl = QLabel(title)
            lbl.setFont(font_mono(9, QFont.Bold))
            lbl.setStyleSheet(f"color: {c['on_surface_muted']}; background: transparent; letter-spacing: 1px;")
            lay.addWidget(lbl)
        lay.addWidget(widget, 0, Qt.AlignCenter)
        return card

    def _canvas_wrap(self, canvas, title=""):
        c = self._theme.c
        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(f"QFrame#card {{ background-color: {c['container']}; border-radius: 8px; border: 1px solid {c['border']}; }}")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)
        if title:
            lbl = QLabel(title)
            lbl.setFont(font_mono(11, QFont.Bold))
            lbl.setStyleSheet(f"color: {c['on_surface_variant']}; background: transparent; letter-spacing: 1px;")
            lay.addWidget(lbl)
        lay.addWidget(canvas)
        return card

    def _get_df(self):
        df = get_trades_df()
        if df.empty:
            return df
        if self._filter_symbol:
            df = df[df['symbol'] == self._filter_symbol]
        if self._filter_strategy:
            df = df[df['strategy'] == self._filter_strategy]
        if self._filter_from:
            df = df[df['date'].dt.date >= self._filter_from]
        if self._filter_to:
            df = df[df['date'].dt.date <= self._filter_to]
        return df

    def _gen_demo(self):
        reply = QMessageBox.question(self, "Demo Data", "Replace all trades with demo data?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            conn = sqlite3.connect(DB_NAME)
            conn.execute("DELETE FROM trades")
            conn.commit()
            conn.close()
            gen_demo_data(50)
            self.refresh()

    def _show_filter(self):
        from PySide6.QtWidgets import QInputDialog
        symbols = ['All','EURUSD','GBPUSD','USDJPY','BTCUSD','ETHUSD','XAUUSD','AAPL','TSLA','SPY','QQQ']
        sym, ok = QInputDialog.getItem(self, "Filter", "Symbol:", symbols, 0, False)
        if ok:
            self._filter_symbol = sym if sym and sym != 'All' else None
            self.refresh()

    def _show_daterange(self):
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, "Date Range", "From-To (YYYY-MM-DD,YYYY-MM-DD):")
        if ok and ',' in text:
            parts = text.split(',')
            try:
                self._filter_from = datetime.strptime(parts[0].strip(), '%Y-%m-%d').date()
                self._filter_to = datetime.strptime(parts[1].strip(), '%Y-%m-%d').date()
                self.refresh()
            except ValueError:
                QMessageBox.warning(self, "Invalid", "Use YYYY-MM-DD format.")

    def refresh(self):
        df = self._get_df()
        self._update_top(df)
        self._update_metrics(df)
        self._update_charts(df)
        self._update_tables(df)

    def _update_top(self, df):
        if not df.empty:
            self.topbar.set_last_import(df['date'].max().strftime("%b %d, %Y"))
        else:
            self.topbar.set_last_import("-")

    def _compute_metrics(self, df):
        if df.empty:
            return {'net_pnl': 0, 'win_pct': 0, 'profit_factor': 0, 'day_win_pct': 0, 'avg_wl': 0}
        total = df['pnl'].sum()
        wins = df[df['pnl'] > 0]
        losses = df[df['pnl'] < 0]
        win_pct = len(wins) / len(df) * 100 if len(df) > 0 else 0
        gross_profit = wins['pnl'].sum() if not wins.empty else 0
        gross_loss = abs(losses['pnl'].sum()) if not losses.empty else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else (gross_profit if gross_profit > 0 else 0)
        daily = df.groupby(df['date'].dt.date)['pnl'].sum()
        day_win = (daily > 0).sum()
        day_win_pct = day_win / len(daily) * 100 if len(daily) > 0 else 0
        avg_wl = df['pnl'].mean() if len(df) > 0 else 0
        return {'net_pnl': total, 'win_pct': win_pct, 'profit_factor': profit_factor, 'day_win_pct': day_win_pct, 'avg_wl': avg_wl}

    def _compute_zella(self, df, metrics):
        if df.empty or len(df) < 2:
            return 0, [0]*6
        m = metrics
        wins = df[df['pnl'] > 0]
        losses = df[df['pnl'] < 0]
        # Consistency: lower std dev = better, scale 0-100
        std = df['pnl'].std()
        consistency = max(0, 100 - min(std * 2, 100))
        # Profit factor score
        pf_score = min(m['profit_factor'] * 20, 100) if m['profit_factor'] > 0 else 0
        # Max drawdown score
        eq = df.sort_values('date')['pnl'].cumsum()
        running_max = eq.cummax()
        drawdown = (eq - running_max).min()
        dd_score = max(0, 100 - min(abs(drawdown) * 2, 100)) if drawdown < 0 else 100
        # Win % score
        wp_score = min(m['win_pct'] * 1.2, 100)
        # Recovery factor: net / abs(max dd)
        rf = abs(m['net_pnl'] / drawdown) if drawdown < 0 and m['net_pnl'] != 0 else (2 if m['net_pnl'] > 0 else 0)
        rf_score = min(rf * 25, 100)
        # Avg drawdown score
        avg_loss = losses['pnl'].mean() if not losses.empty else 0
        ad_score = max(0, 100 - min(abs(avg_loss) * 2, 100))
        scores = [consistency, pf_score, dd_score, wp_score, rf_score, ad_score]
        overall = sum(scores) / len(scores)
        return overall, scores

    def _update_metrics(self, df):
        c = self._theme.c
        m = self._compute_metrics(df)
        net_col = c['profit'] if m['net_pnl'] >= 0 else c['loss']
        self.net_pnl_card.update_value(f"${m['net_pnl']:+,.2f}", net_col)
        wp_col = c['profit'] if m['win_pct'] >= 50 else c['loss']
        self.win_pct_card.update_value(f"{m['win_pct']:.0f}%", wp_col)
        pf_col = c['profit'] if m['profit_factor'] >= 1.5 else c['loss']
        self.pf_card.update_value(f"{m['profit_factor']:.2f}", pf_col)
        dw_col = c['profit'] if m['day_win_pct'] >= 50 else c['loss']
        self.day_win_card.update_value(f"{m['day_win_pct']:.0f}%", dw_col)
        awl_col = c['profit'] if m['avg_wl'] >= 0 else c['loss']
        self.avgwl_card.update_value(f"${m['avg_wl']:+,.2f}", awl_col)
        # Zella score
        overall, radar_scores = self._compute_zella(df, m)
        self.zella_widget.set_score(overall, radar_scores)

    def _update_charts(self, df):
        c = self._theme.c

        # Cumulative P&L area chart
        self.canvas_cum.fig.clear()
        self.canvas_cum.fig.patch.set_facecolor(c['chart_bg'])
        ax = self.canvas_cum.fig.add_subplot(111)
        ax.set_facecolor(c['chart_bg'])
        ax.tick_params(colors=c['on_surface_muted'], labelsize=8)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.grid(True, color=c['chart_grid'], linewidth=0.5, axis='y')
        if not df.empty:
            ds = df.sort_values('date')
            eq = ds['pnl'].cumsum()
            ax.plot(ds['date'], eq, linewidth=1.8, color=c['primary'])
            ax.fill_between(ds['date'], 0, eq, where=(eq>=0), alpha=0.12, color=c['profit'])
            ax.fill_between(ds['date'], 0, eq, where=(eq<0), alpha=0.12, color=c['loss'])
        else:
            ax.text(0.5, 0.5, 'No data', ha='center', va='center', color=c['on_surface_muted'], transform=ax.transAxes, fontsize=10)
        ax.set_ylabel('P&L ($)', color=c['on_surface_muted'], fontsize=8)
        ax.xaxis.set_tick_params(rotation=30)
        self.canvas_cum.fig.subplots_adjust(left=0.06, right=0.97, top=0.92, bottom=0.12)
        self.canvas_cum.draw()

        # Net Daily P&L bar chart
        self.canvas_daily.fig.clear()
        self.canvas_daily.fig.patch.set_facecolor(c['chart_bg'])
        ax2 = self.canvas_daily.fig.add_subplot(111)
        ax2.set_facecolor(c['chart_bg'])
        ax2.tick_params(colors=c['on_surface_muted'], labelsize=8)
        for s in ax2.spines.values():
            s.set_visible(False)
        ax2.grid(True, color=c['chart_grid'], linewidth=0.5, axis='y')
        if not df.empty:
            daily = df.groupby(df['date'].dt.date)['pnl'].sum().reset_index()
            daily.columns = ['date', 'pnl']
            daily = daily.sort_values('date')
            colors = [c['profit'] if v >= 0 else c['loss'] for v in daily['pnl']]
            ax2.bar(range(len(daily)), daily['pnl'], color=colors, width=0.7)
            ax2.set_xticks(range(len(daily)))
            ax2.set_xticklabels([d.strftime('%m/%d') for d in daily['date']], rotation=45, ha='right', fontsize=6)
        else:
            ax2.text(0.5, 0.5, 'No data', ha='center', va='center', color=c['on_surface_muted'], transform=ax2.transAxes, fontsize=10)
        ax2.set_ylabel('P&L ($)', color=c['on_surface_muted'], fontsize=8)
        self.canvas_daily.fig.subplots_adjust(left=0.10, right=0.97, top=0.92, bottom=0.22)
        self.canvas_daily.draw()

    def _update_tables(self, df):
        c = self._theme.c
        # Recent Trades: last 5
        if not df.empty:
            recent = df.sort_values('date', ascending=False).head(5)
            rows = []
            for _, r in recent.iterrows():
                pnl = r['pnl']
                col = c['profit'] if pnl >= 0 else c['loss']
                direction = r.get('direction', 'Long')
                rows.append([r['date'].strftime('%m/%d/%Y'), r['symbol'], direction, f"${pnl:+,.2f}", 'WIN' if pnl >= 0 else ('LOSS' if pnl < 0 else '')])
            self.recent_table.set_data(rows)
        else:
            self.recent_table.set_data([])
        # Open Positions: nothing in demo
        self.open_table.set_data([])
        if not df.empty:
            self.start_lbl.setText(f"Start: {df['date'].min().strftime('%b %d, %Y')}")
            self.end_lbl.setText(f"End: {df['date'].max().strftime('%b %d, %Y')}")


class ZellaScoreWidget(QWidget):
    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._score = 0
        self._radar_scores = [0]*6
        labels = ["Consistency", "Profit Factor", "Max Drawdown", "Win %", "Recovery Factor", "Avg Drawdown"]
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        # Radar chart section
        radar_container = QWidget()
        radar_container.setObjectName("zella_card")
        rl = QVBoxLayout(radar_container)
        rl.setContentsMargins(16, 12, 16, 12)
        rl.setSpacing(6)
        title = QLabel("ZELLA SCORE")
        title.setFont(font_mono(11, QFont.Bold))
        rl.addWidget(title)
        radar_row = QHBoxLayout()
        self.radar_widget = RadarChartWidget(labels=labels, scores=self._radar_scores, theme=theme)
        self.radar_widget.setMinimumSize(200, 200)
        radar_row.addWidget(self.radar_widget, 1)
        self.score_lbl = QLabel("0.0")
        self.score_lbl.setAlignment(Qt.AlignCenter)
        radar_row.addWidget(self.score_lbl, 0)
        rl.addLayout(radar_row)
        outer.addWidget(radar_container, 1)
        # Apply styling
        self.apply_theme(theme)

    def set_score(self, score, radar_scores):
        self._score = score
        self._radar_scores = radar_scores
        self.score_lbl.setText(f"{score:.1f}")
        self.radar_widget.set_data(
            ["Consistency", "Profit Factor", "Max Drawdown", "Win %", "Recovery Factor", "Avg Drawdown"],
            radar_scores
        )

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        bg_color = c['container']
        self.score_lbl.setStyleSheet(f"""
            font-size: 48px; font-weight: bold; color: {c['primary']};
            background: transparent; padding-right: 20px;
            font-family: '{FONT_MONO}';
        """)
        for w in self.findChildren(QWidget):
            o = w.objectName()
            if o == 'zella_card':
                w.setStyleSheet(f"QWidget#zella_card {{ background-color: {bg_color}; border-radius: 8px; border: 1px solid {c['border']}; }}")
        # Find title label
        for w in self.findChildren(QLabel):
            txt = w.text()
            if txt == "ZELLA SCORE":
                w.setStyleSheet(f"color: {c['on_surface_variant']}; background: transparent; letter-spacing: 1px;")
        self.radar_widget.set_theme(theme)


class TradeTableWidget(QWidget):
    def __init__(self, title, columns, theme, parent=None):
        super().__init__(parent)
        self._theme = theme
        self._title = title
        self._columns = columns
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.card = QFrame()
        self.card.setObjectName("tt_card")
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(6)
        hdr = QLabel(title)
        hdr.setFont(font_mono(11, QFont.Bold))
        lay.addWidget(hdr)
        self.table = QTableWidget()
        self.table.setColumnCount(len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setMinimumHeight(160)
        lay.addWidget(self.table)
        outer.addWidget(self.card)
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.card.setStyleSheet(f"QFrame#tt_card {{ background-color: {c['container']}; border-radius: 8px; border: 1px solid {c['border']}; }}")
        for w in self.findChildren(QLabel):
            if w.text() == self._title:
                w.setStyleSheet(f"color: {c['on_surface_variant']}; background: transparent; letter-spacing: 1px;")
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: transparent; color: {c['on_surface']};
                gridline-color: {c['border']}; border: none; border-radius: 4px;
                font-family: '{FONT_UI}'; font-size: 12px;
            }}
            QHeaderView::section {{
                background-color: transparent; color: {c['on_surface_muted']};
                padding: 4px; border: none; border-bottom: 1px solid {c['border']};
                font-family: '{FONT_MONO}'; font-size: 9px; font-weight: bold;
            }}
            QTableWidget::item {{ padding: 4px; border-bottom: 1px solid {c['border']}; }}
        """)

    def set_data(self, rows):
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignCenter)
                if '$' in str(val) or '+' in str(val) or '-' in str(val):
                    item.setForeground(QColor(self._theme.c['profit']) if '+' in str(val) or str(val).startswith('$0') else QColor(self._theme.c['loss']))
                self.table.setItem(r, c, item)


# ========== CALENDAR PAGE ==========
class CalendarPage(QWidget):
    def __init__(self, theme):
        super().__init__()
        self._theme = theme
        self._current_date = date.today()
        self.setObjectName("page")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 16, 20, 20)
        bl.setSpacing(12)

        cal_header = QHBoxLayout()
        self.month_lbl = QLabel("June 2024")
        self.month_lbl.setFont(font_ui(22, QFont.Bold))
        cal_header.addWidget(self.month_lbl)
        cal_header.addStretch()

        self.win_badge = QLabel("0d UP")
        self.loss_badge = QLabel("0d DOWN")
        cal_header.addWidget(self.win_badge)
        cal_header.addWidget(self.loss_badge)
        cal_header.addSpacing(12)

        self.prev_btn = QPushButton("<")
        self.prev_btn.setFixedSize(30, 30)
        self.prev_btn.setCursor(Qt.PointingHandCursor)
        self.prev_btn.clicked.connect(self._prev)
        self.next_btn = QPushButton(">")
        self.next_btn.setFixedSize(30, 30)
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.clicked.connect(self._next)
        cal_header.addWidget(self.prev_btn)
        cal_header.addWidget(self.next_btn)
        bl.addLayout(cal_header)

        cal_body = QHBoxLayout()
        cal_body.setSpacing(6)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["Sun","Mon","Tue","Wed","Thu","Fri","Sat"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        cal_body.addWidget(self.table, 7)

        self.wk_widget = QWidget()
        self.wk_layout = QVBoxLayout(self.wk_widget)
        self.wk_layout.setContentsMargins(0, 28, 0, 0)
        self.wk_layout.setSpacing(0)
        self.wk_layout.setAlignment(Qt.AlignTop)
        cal_body.addWidget(self.wk_widget, 1)

        bl.addLayout(cal_body)

        self.summary_lbl = QLabel("")
        self.summary_lbl.setAlignment(Qt.AlignCenter)
        self.summary_lbl.setFont(font_mono(11))
        bl.addWidget(self.summary_lbl)
        bl.addStretch()

        scroll.setWidget(body)
        self.apply_theme(theme)
        self.refresh()

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        self.month_lbl.setStyleSheet(f"color: {c['on_surface']}; background: transparent;")
        self.win_badge.setStyleSheet(f"background-color: {c['cal_win_bg']}; color: {c['cal_win_text']}; font-size: 10px; border-radius: 4px; padding: 3px 10px; font-family: '{FONT_MONO}'; font-weight: bold;")
        self.loss_badge.setStyleSheet(f"background-color: {c['cal_loss_bg']}; color: {c['cal_loss_text']}; font-size: 10px; border-radius: 4px; padding: 3px 10px; font-family: '{FONT_MONO}'; font-weight: bold;")
        self.summary_lbl.setStyleSheet(f"color: {c['on_surface_variant']}; background: transparent;")
        for btn in [self.prev_btn, self.next_btn]:
            btn.setStyleSheet(f"background: {c['container_low']}; color: {c['on_surface_variant']}; border: 1px solid {c['border']}; border-radius: 4px; font-size: 14px; font-family: '{FONT_MONO}';")
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {c['cal_bg']}; gridline-color: {c['border']};
                color: {c['on_surface']}; font-size: 12px; border: none; border-radius: 6px;
                font-family: '{FONT_UI}';
            }}
            QTableWidget::item {{ padding: 4px; }}
            QHeaderView::section {{
                background-color: {c['container_low']}; color: {c['on_surface_muted']};
                padding: 4px; font-size: 10px; border: none; border-bottom: 1px solid {c['border']};
                font-family: '{FONT_MONO}'; font-weight: bold; letter-spacing: 1px;
            }}
        """)

    def refresh(self):
        self._update(get_trades_df())

    def _update(self, df):
        c = self._theme.c
        stats = get_daily_stats(df)
        y, m = self._current_date.year, self._current_date.month
        self.month_lbl.setText(f"{calendar.month_name[m]} {y}")

        fwd = date(y, m, 1).weekday()
        sc = (fwd + 1) % 7
        nd = calendar.monthrange(y, m)[1]
        rows = (sc + nd + 6) // 7

        screen = QApplication.primaryScreen()
        ah = screen.availableGeometry().height() if screen else 800
        rh = max(56, min(90, (ah-250)//max(rows,1)))

        self.table.setRowCount(rows)
        mt, wd, ld = 0.0, 0, 0
        wts = []
        day = 1
        for r in range(rows):
            wt = 0.0
            self.table.setRowHeight(r, rh)
            for col in range(7):
                if (r == 0 and col < sc) or day > nd:
                    item = QTableWidgetItem("")
                    item.setBackground(QColor(c['bg']))
                    self.table.setItem(r, col, item)
                else:
                    obj = date(y, m, day)
                    s = stats.get(obj, {'total_pnl':0.0, 'trade_count':0})
                    pnl, cnt = s['total_pnl'], s['trade_count']
                    mt += pnl; wt += pnl
                    if pnl > 0: wd += 1; bg = QColor(c['cal_win_bg']); fg = QColor(c['cal_win_text'])
                    elif pnl < 0: ld += 1; bg = QColor(c['cal_loss_bg']); fg = QColor(c['cal_loss_text'])
                    else: bg = QColor(c['cal_neutral_bg']); fg = QColor(c['cal_neutral_text'])
                    lines = [str(day)]
                    if pnl != 0: lines.append(f"${pnl:+,.2f}")
                    if cnt > 0: lines.append(f"{cnt} trade{'s' if cnt!=1 else ''}")
                    item = QTableWidgetItem("\n".join(lines))
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setBackground(bg); item.setForeground(fg)
                    f = font_ui(10, QFont.Bold); item.setFont(f)
                    self.table.setItem(r, col, item)
                    day += 1
            wts.append(wt)

        while self.wk_layout.count():
            i = self.wk_layout.takeAt(0)
            if i.widget(): i.widget().deleteLater()
        for wt in wts:
            ww = QWidget(); ww.setFixedHeight(rh); ww.setStyleSheet("background:transparent;")
            wl = QVBoxLayout(ww); wl.setContentsMargins(2,4,2,4); wl.setSpacing(1)
            lbl = QLabel("WEEK"); lbl.setFont(font_mono(8)); lbl.setStyleSheet(f"color:{c['on_surface_muted']};background:transparent;"); lbl.setAlignment(Qt.AlignCenter)
            col = c['profit'] if wt >= 0 else c['loss']
            vl = QLabel(f"${wt:+,.2f}"); vl.setFont(font_mono(10, QFont.Bold)); vl.setStyleSheet(f"color:{col};background:transparent;"); vl.setAlignment(Qt.AlignCenter)
            wl.addWidget(lbl); wl.addWidget(vl); self.wk_layout.addWidget(ww)
        self.wk_layout.addStretch()

        self.win_badge.setText(f"{wd}d UP")
        self.loss_badge.setText(f"{ld}d DOWN")
        td = wd + ld
        wp = (wd/td*100) if td > 0 else 0
        col = c['profit'] if mt >= 0 else c['loss']
        self.summary_lbl.setText(
            f"<span style='color:{col};font-weight:bold;'>${mt:+,.2f}</span>"
            f"  |  Win days: {wd} ({wp:.0f}%)  |  Loss days: {ld}")

    def _prev(self):
        if self._current_date.month == 1:
            self._current_date = date(self._current_date.year-1, 12, 1)
        else:
            self._current_date = date(self._current_date.year, self._current_date.month-1, 1)
        self._update(get_trades_df())

    def _next(self):
        if self._current_date.month == 12:
            self._current_date = date(self._current_date.year+1, 1, 1)
        else:
            self._current_date = date(self._current_date.year, self._current_date.month+1, 1)
        self._update(get_trades_df())


# ========== TRADE ENTRY ==========
# ========== TRADE LOG ==========
class TradeLogPage(QWidget):
    def __init__(self, theme):
        super().__init__()
        self._theme = theme
        self.setObjectName("page")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(20, 16, 20, 20)
        bl.setSpacing(12)

        hdr = QLabel("TRADE HISTORY")
        hdr.setFont(font_mono(14, QFont.Bold))
        bl.addWidget(hdr)

        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        bl.addWidget(self.table)
        scroll.setWidget(body)
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        self.table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {c['container']}; color: {c['on_surface']};
                gridline-color: {c['border']}; border: 1px solid {c['border']}; border-radius: 6px;
                font-family: '{FONT_UI}'; font-size: 13px;
            }}
            QHeaderView::section {{
                background-color: {c['container_low']}; color: {c['on_surface_variant']};
                padding: 8px; border: none; border-bottom: 1px solid {c['border']};
                font-family: '{FONT_MONO}'; font-size: 10px; font-weight: bold; letter-spacing: 1px;
            }}
            QTableWidget::item {{ padding: 6px; border-bottom: 1px solid {c['border']}; }}
            QTableWidget::item:alternate {{ background-color: {c['container_lowest']}; }}
        """)

    def load_trades(self):
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT date,symbol,direction,entry_price,exit_price,quantity,pnl,strategy,tags,emotions FROM trades ORDER BY date DESC")
        rows = cur.fetchall()
        conn.close()
        self.table.setRowCount(len(rows))
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels(["Date","Symbol","Direction","Entry","Exit","Qty","P&L","Strategy","Tags","Emotions"])
        c = self._theme.c
        for r, row in enumerate(rows):
            for col, val in enumerate(row):
                item = QTableWidgetItem(str(val) if val is not None else "")
                item.setFont(font_ui(13))
                if col == 6:
                    fv = float(val) if val else 0
                    item.setForeground(QColor(c['profit']) if fv>0 else QColor(c['loss']))
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(r, col, item)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)


# ========== PLAYBOOKS ==========
# ========== IMPORT/EXPORT ==========
class ImportExportPage(QWidget):
    def __init__(self, theme):
        super().__init__()
        self._theme = theme
        self.setObjectName("page")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)

        hdr = QLabel("IMPORT / EXPORT")
        hdr.setFont(font_mono(14, QFont.Bold))
        outer.addWidget(hdr)

        self.mt5_btn = QPushButton("IMPORT FROM MT5")
        self.mt5_btn.setCursor(Qt.PointingHandCursor)
        self.mt5_btn.clicked.connect(self._mt5)
        self.csv_btn = QPushButton("IMPORT FROM CSV")
        self.csv_btn.setCursor(Qt.PointingHandCursor)
        self.csv_btn.clicked.connect(self._csv_in)
        self.export_btn = QPushButton("EXPORT TO CSV")
        self.export_btn.setCursor(Qt.PointingHandCursor)
        self.export_btn.clicked.connect(self._csv_out)

        for btn in [self.mt5_btn, self.csv_btn, self.export_btn]:
            btn.setMinimumHeight(44)
            outer.addWidget(btn)

        # Saved MT5 Account (read-only)
        outer.addSpacing(16)
        acct_hdr = QLabel("SAVED ACCOUNT")
        acct_hdr.setFont(font_mono(14, QFont.Bold))
        outer.addWidget(acct_hdr)

        cfg = load_mt5_config()
        self.saved_login = QLabel(f"Login:  {cfg['login'] or '—'}")
        self.saved_server = QLabel(f"Server: {cfg['server'] or '—'}")
        pw_display = '••••••••' if cfg['password'] else '—'
        self.saved_pw = QLabel(f"Password: {pw_display}")
        for lbl in [self.saved_login, self.saved_server, self.saved_pw]:
            lbl.setFont(font_mono(11))
            outer.addWidget(lbl)

        note = QLabel("Credentials are set via the IMPORT FROM MT5 button above.")
        note.setFont(font_mono(9))
        outer.addWidget(note)
        outer.addStretch()
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        h = self.findChild(QLabel)
        if h: h.setStyleSheet(f"color: {c['on_surface']}; padding-bottom: 8px;")
        prim_s = f"""
            QPushButton {{ background-color: {c['primary']}; color: {c['on_primary']}; padding: 10px;
                border: none; border-radius: 4px; font-weight: bold; font-size: 11px;
                letter-spacing: 1px; font-family: '{FONT_MONO}'; }}
            QPushButton:hover {{ opacity: 0.85; }}
        """
        sec_s = f"""
            QPushButton {{ background-color: {c['container']}; color: {c['on_surface']}; padding: 10px;
                border: 1px solid {c['border']}; border-radius: 4px; font-size: 11px;
                letter-spacing: 1px; font-family: '{FONT_MONO}'; font-weight: bold; }}
            QPushButton:hover {{ background-color: {c['container_high']}; }}
        """
        self.mt5_btn.setStyleSheet(prim_s)
        self.csv_btn.setStyleSheet(sec_s)
        self.export_btn.setStyleSheet(sec_s)
        for lbl in [getattr(self, 'saved_login', None), getattr(self, 'saved_server', None), getattr(self, 'saved_pw', None)]:
            if lbl:
                lbl.setStyleSheet(f"color: {c['on_surface_variant']}; background: transparent; padding: 2px 0;")

    def _csv_in(self):
        fp, _ = QFileDialog.getOpenFileName(self, "Open CSV", "", "CSV (*.csv)")
        if not fp: return
        try:
            df = pd.read_csv(fp)
            missing = [c for c in ['date','symbol','direction','pnl'] if c not in df.columns]
            if missing:
                QMessageBox.warning(self, "Invalid", f"Missing: {', '.join(missing)}"); return
            conn = sqlite3.connect(DB_NAME)
            conn.execute("DELETE FROM trades")
            cnt = 0
            for _, r in df.iterrows():
                conn.execute('''INSERT INTO trades (date,symbol,direction,entry_price,exit_price,quantity,pnl,commission,strategy,tags,emotions,notes)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (r.get('date'),r.get('symbol'),r.get('direction','Long'),r.get('entry_price'),
                     r.get('exit_price'),r.get('quantity',1),r.get('pnl'),r.get('commission',0),
                     r.get('strategy',''),r.get('tags',''),r.get('emotions',''),r.get('notes','')))
                cnt += 1
            conn.commit(); conn.close()
            QMessageBox.information(self, "Done", f"Imported {cnt} trades.")
            mw = self.window()
            if hasattr(mw, 'dashboard_page'): mw.dashboard_page.refresh()
            if hasattr(mw, 'trade_log_page'): mw.trade_log_page.load_trades()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _csv_out(self):
        fp, _ = QFileDialog.getSaveFileName(self, "Export CSV", "trades.csv", "CSV (*.csv)")
        if not fp: return
        df = get_trades_df()
        if df.empty: QMessageBox.warning(self, "No Data", "Nothing to export."); return
        df.to_csv(fp, index=False)
        QMessageBox.information(self, "Done", f"Exported {len(df)} trades.")

    def _mt5(self):
        d = QDialog(self); d.setWindowTitle("MT5 Connection")
        fm = QFormLayout(d)
        login_ed = QLineEdit(); pw_ed = QLineEdit(); pw_ed.setEchoMode(QLineEdit.Password); sv_ed = QLineEdit(); sv_ed.setPlaceholderText("e.g. IC Markets-Demo")
        fm.addRow("Login:", login_ed); fm.addRow("Password:", pw_ed); fm.addRow("Server:", sv_ed)
        btns = QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        btns.accepted.connect(d.accept); btns.rejected.connect(d.reject); fm.addRow(btns)
        if d.exec() != QDialog.Accepted: return
        try:
            from mt5_connector import MT5Connector
        except ImportError:
            QMessageBox.critical(self, "Missing", "mt5_connector.py not found."); return
        mt5 = MT5Connector(int(login_ed.text()), pw_ed.text(), sv_ed.text())
        if not mt5.connect(): QMessageBox.critical(self, "Failed", "Could not connect."); return
        tdf = mt5.get_closed_trades(days_back=3650)
        if tdf.empty: QMessageBox.warning(self, "Empty", "No closed trades."); mt5.disconnect(); return
        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("DELETE FROM trades")
        cnt = 0
        for _, t in tdf.iterrows():
            try:
                direction = "Long" if t.get('type',0)==0 else "Short"
                td = datetime.fromtimestamp(t['time']).date().isoformat() if isinstance(t['time'],(int,float)) else pd.to_datetime(t['time']).date().isoformat()
                cur.execute('''INSERT INTO trades (date,symbol,direction,exit_price,quantity,pnl,commission,notes) VALUES(?,?,?,?,?,?,?,?)''',
                    (td,t['symbol'],direction,t['price'],t['volume'],t['profit'],t.get('commission',0),f"MT5 import. Comment: {t.get('comment','')}"))
                cnt += 1
            except Exception as e:
                print(f"Error: {e}")
        conn.commit(); conn.close(); mt5.disconnect()
        QMessageBox.information(self, "Done", f"Imported {cnt} trades.")
        mw = self.window()
        if hasattr(mw, 'dashboard_page'): mw.dashboard_page.refresh()
        if hasattr(mw, 'trade_log_page'): mw.trade_log_page.load_trades()


# ========== CUSTOMIZE ==========
class CustomizePage(QWidget):
    def __init__(self, theme, main_win):
        super().__init__()
        self._theme = theme
        self._mw = main_win
        self.setObjectName("page")

        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        outer = QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.addWidget(scroll)

        body = QWidget(); bl = QVBoxLayout(body); bl.setContentsMargins(24,20,24,20); bl.setSpacing(16)
        hdr = QLabel("CUSTOMIZE")
        hdr.setFont(font_mono(14, QFont.Bold))
        bl.addWidget(hdr)

        # Background
        bg_sec = self._make_section("Dashboard Background", [
            ("Color:", self._color_picker_row(theme, 'bg_color', theme.c['bg'], self._pick_bg, self._reset_bg))
        ])
        bl.addWidget(bg_sec)

        # Graph
        gr_sec = self._make_section("Graph & Accent Color", [
            ("Color:", self._color_picker_row(theme, 'graph_color', theme.c['primary'], self._pick_gr, self._reset_gr))
        ])
        bl.addWidget(gr_sec)

        # Palette
        pal = self._theme.settings.get('chart_palette', ['#22C55E','#3B82F6','#EF4444','#FACC15'])
        pal_rows = []
        self._pal_widgets = []
        for i in range(4):
            idx = i
            preview = QFrame(); preview.setFixedSize(28,24)
            lbl = QLabel(pal[i]); lbl.setFont(font_ui(12))
            btn = QPushButton("CHANGE"); btn.setFixedWidth(80); btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked, x=idx: self._pick_pal(x))
            pal_rows.append((f"{i+1}.", self._h([preview, lbl, btn])))
            self._pal_widgets.append((preview, lbl))
        pal_sec = self._make_section("Chart Color Palette", pal_rows)
        bl.addWidget(pal_sec)
        bl.addStretch()
        scroll.setWidget(body)
        self.apply_theme(theme)

    def _h(self, widgets):
        row = QHBoxLayout(); row.setSpacing(8)
        for w in widgets: row.addWidget(w)
        row.addStretch(); return row

    def _make_section(self, title, rows):
        sec = QFrame(); sec.setObjectName("section_card")
        sl = QVBoxLayout(sec); sl.setContentsMargins(16,12,16,12); sl.setSpacing(10)
        t = QLabel(title); t.setFont(font_ui(13, QFont.Bold)); sl.addWidget(t)
        for label, widget_row in rows:
            r = QHBoxLayout()
            lbl = QLabel(label); lbl.setFont(font_ui(12))
            r.addWidget(lbl); r.addLayout(widget_row); r.addStretch(); sl.addLayout(r)
        return sec

    def _color_picker_row(self, theme, key, default, pick_fn, reset_fn):
        preview = QFrame(); preview.setFixedSize(32,24)
        lbl = QLabel(default); lbl.setFont(font_mono(11))
        pick = QPushButton("CHOOSE"); pick.setFixedWidth(90); pick.setCursor(Qt.PointingHandCursor); pick.clicked.connect(pick_fn)
        reset = QPushButton("RESET"); reset.setFixedWidth(70); reset.setCursor(Qt.PointingHandCursor); reset.clicked.connect(reset_fn)
        self._cp_preview = preview
        self._cp_label = lbl
        return self._h([preview, lbl, pick, reset])

    def apply_theme(self, theme):
        self._theme = theme; c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        for card in self.findChildren(QFrame, "section_card"):
            card.setStyleSheet(f"QFrame#section_card {{ background-color: {c['container']}; border-radius: 6px; border: 1px solid {c['border']}; }}")
        h = self.findChild(QLabel)
        if h: h.setStyleSheet(f"color: {c['on_surface']}; padding-bottom: 8px;")
        if hasattr(self, '_cp_preview'):
            self._cp_preview.setStyleSheet(f"background-color: {c['bg']}; border-radius: 3px; border: 1px solid {c['border']};")

    def _pick_bg(self):
        col = QColorDialog.getColor(QColor(self._theme.c['bg']), self)
        if col.isValid():
            self._theme.set_custom_color('bg_color', col.name())
            self._theme._apply_custom()
            self._mw.apply_theme(self._theme)

    def _reset_bg(self):
        default = '#f5f7fa' if self._theme.mode == 'dark' else '#f0f2f5'
        self._theme.settings['bg_color'] = default
        save_settings(self._theme.settings)
        self._theme._apply_custom()
        self._mw.apply_theme(self._theme)

    def _pick_gr(self):
        col = QColorDialog.getColor(QColor(self._theme.c['primary']), self)
        if col.isValid():
            self._theme.set_custom_color('graph_color', col.name())
            self._theme._apply_custom()
            self._mw.apply_theme(self._theme)

    def _reset_gr(self):
        default = '#3B82F6' if self._theme.mode == 'dark' else '#00b894'
        self._theme.settings['graph_color'] = default
        save_settings(self._theme.settings)
        self._theme._apply_custom()
        self._mw.apply_theme(self._theme)

    def _pick_pal(self, idx):
        pal = self._theme.settings.get('chart_palette', ['#22C55E','#3B82F6','#EF4444','#FACC15'])
        col = QColorDialog.getColor(QColor(pal[idx] if idx < len(pal) else '#ffffff'), self)
        if col.isValid():
            pal[idx] = col.name()
            self._theme.settings['chart_palette'] = pal
            save_settings(self._theme.settings)
            if idx < len(self._pal_widgets):
                pv, pl = self._pal_widgets[idx]
                pv.setStyleSheet(f"background-color: {col.name()}; border-radius: 3px; border: 1px solid #444;")
                pl.setText(col.name())


# ========== TRADE ENTRY ==========
class TradeEntryPage(QWidget):
    def __init__(self, theme):
        super().__init__()
        self._theme = theme
        self.setObjectName("page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)
        hdr = QLabel("TRADE ENTRY")
        hdr.setFont(font_mono(14, QFont.Bold))
        outer.addWidget(hdr)
        form = QFormLayout()
        form.setSpacing(10)
        self.sym_cb = QComboBox(); self.sym_cb.addItems(['EURUSD','GBPUSD','USDJPY','BTCUSD','ETHUSD','XAUUSD','AAPL','TSLA','SPY','QQQ'])
        self.dir_cb = QComboBox(); self.dir_cb.addItems(['Long','Short'])
        self.entry_ed = QLineEdit(); self.entry_ed.setPlaceholderText("Entry price")
        self.exit_ed = QLineEdit(); self.exit_ed.setPlaceholderText("Exit price")
        self.qty_ed = QDoubleSpinBox(); self.qty_ed.setRange(0.01, 1000); self.qty_ed.setValue(1.0)
        self.pnl_ed = QLineEdit(); self.pnl_ed.setPlaceholderText("P&L")
        self.save_btn = QPushButton("SAVE TRADE")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(self._save)
        for lbl, w in [("Symbol:", self.sym_cb), ("Direction:", self.dir_cb), ("Entry:", self.entry_ed), ("Exit:", self.exit_ed), ("Qty:", self.qty_ed), ("P&L:", self.pnl_ed)]:
            form.addRow(lbl, w)
        outer.addLayout(form)
        outer.addWidget(self.save_btn)
        outer.addStretch()
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        h = self.findChild(QLabel)
        if h: h.setStyleSheet(f"color: {c['on_surface']}; padding-bottom: 8px;")
        inp_s = f"padding:6px; background-color:{c['input_bg']}; color:{c['on_surface']}; border:1px solid {c['border']}; border-radius:4px;"
        self.save_btn.setStyleSheet(f"background-color:{c['primary']}; color:{c['on_primary']}; padding:10px; border:none; border-radius:4px; font-weight:bold;")

    def _save(self):
        QMessageBox.information(self, "Saved", "Trade saved (demo).")

# ========== PLAYBOOKS ==========
class PlaybooksPage(QWidget):
    def __init__(self, theme):
        super().__init__()
        self._theme = theme
        self.setObjectName("page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)
        hdr = QLabel("PLAYBOOKS")
        hdr.setFont(font_mono(14, QFont.Bold))
        outer.addWidget(hdr)
        lbl = QLabel("Trading playbooks & rules coming soon.")
        lbl.setFont(font_ui(13))
        outer.addWidget(lbl)
        outer.addStretch()
        self.apply_theme(theme)

    def apply_theme(self, theme):
        self._theme = theme
        c = theme.c
        self.setStyleSheet(f"background-color: {c['bg']};")
        h = self.findChild(QLabel)
        if h: h.setStyleSheet(f"color: {c['on_surface']}; padding-bottom: 8px;")
        for w in self.findChildren(QLabel):
            if w.text() == "Trading playbooks & rules coming soon.":
                w.setStyleSheet(f"color: {c['on_surface_variant']}; background: transparent;")


# ========== MAIN WINDOW ==========
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ZenTrader Journal")
        self.setMinimumSize(1100, 700)

        self.theme = Theme()

        central = QWidget()
        self.setCentralWidget(central)
        ml = QHBoxLayout(central)
        ml.setContentsMargins(0,0,0,0)
        ml.setSpacing(0)

        # Sidebar
        self.sidebar = SidebarWidget(self.theme)
        ml.addWidget(self.sidebar)

        # Pages
        self.stack = QStackedWidget()
        self.dashboard_page = DashboardPage(self.theme)
        self.trade_entry_page = TradeEntryPage(self.theme)
        self.trade_log_page = TradeLogPage(self.theme)
        self.playbooks_page = PlaybooksPage(self.theme)
        self.import_export_page = ImportExportPage(self.theme)
        self.calendar_page = CalendarPage(self.theme)
        self.customize_page = CustomizePage(self.theme, self)

        pages = [self.dashboard_page, self.trade_entry_page, self.trade_log_page,
                 self.playbooks_page, self.import_export_page, self.calendar_page,
                 self.customize_page]
        for p in pages:
            self.stack.addWidget(p)

        ml.addWidget(self.stack, 1)

        # Connect sidebar buttons
        page_map = {
            "Dashboard": self.dashboard_page,
            "Entry": self.trade_entry_page,
            "Log": self.trade_log_page,
            "Playbooks": self.playbooks_page,
            "Import/Export": self.import_export_page,
            "Calendar": self.calendar_page,
        }
        for btn, name in zip(self.sidebar.buttons, self.sidebar.tabs):
            page = page_map[name]
            btn.clicked.connect(lambda checked, n=name, p=page: self._switch(n, p))

        self.apply_theme(self.theme)
        self._switch("Dashboard", self.dashboard_page)

    def apply_theme(self, theme):
        self.theme = theme
        self.sidebar.apply_theme(theme)
        self.dashboard_page.apply_theme(theme)
        self.trade_entry_page.apply_theme(theme)
        self.trade_log_page.apply_theme(theme)
        self.playbooks_page.apply_theme(theme)
        self.import_export_page.apply_theme(theme)
        self.calendar_page.apply_theme(theme)
        self.customize_page.apply_theme(theme)

    def _switch(self, name, page):
        self.stack.setCurrentWidget(page)
        self.sidebar.highlight_tab(name)
        if name == "Dashboard":
            self.dashboard_page.refresh()
        elif name == "Calendar":
            self.calendar_page.refresh()
        elif name == "Log":
            self.trade_log_page.load_trades()
        elif name == "Customize":
            self.customize_page.apply_theme(self.theme)


# ========== ENTRY ==========
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    pal = QPalette()
    pal.setColor(QPalette.Window, QColor("#0F1115"))
    pal.setColor(QPalette.WindowText, QColor("#E6E8EC"))
    pal.setColor(QPalette.Base, QColor("#1C2230"))
    pal.setColor(QPalette.Text, QColor("#E6E8EC"))
    pal.setColor(QPalette.Button, QColor("#1C2230"))
    pal.setColor(QPalette.ButtonText, QColor("#E6E8EC"))
    pal.setColor(QPalette.Highlight, QColor("#3B82F6"))
    app.setPalette(pal)

    w = MainWindow()
    w.show()
    sys.exit(app.exec())
