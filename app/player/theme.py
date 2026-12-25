from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPainterPath, QPen, QPixmap, QTextLayout, QTextOption
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QLabel, QPushButton, QSizePolicy, QStyle, QStyledItemDelegate,
    QStyleOptionComboBox, QToolButton,
)

from app import theme as app_theme, ui as app_ui


COLORS = {
    "chrome": "#141414", "panel": "#232323", "field": "#262626", "hover": "#343434",
    "menu": "#2d2d2d", "line": "#3f3f3f", "divider": "#2e2e2e", "track": "#383838",
    "text": "#f5f5f2", "muted": "#999790", "faint": "#6e6c67",
    "accent": "#d97757", "accent_hover": "#d9704c", "ink": "#ffffff", "matte": "#0e1015",
    "warning": "#dcaa4f", "error": "#eb6263", "selection": "#382a25", "black": "#000000",
    "on_stage": "#f5f5f2", "on_stage_muted": "#c2c1ba", "transport": "#0b0b0c",
}


def sync_colors():
    """将播放器语义色动态同步到主应用 app.theme.P（深浅色 / OLED 实时一致）。"""
    p = app_theme.P
    dark = app_theme.is_dark()
    COLORS.update({
        "chrome": p["sidebar"],
        "panel": p["surface"],
        "field": p["field"],
        "hover": p["menu_hover"],
        "menu": p["menu"],
        "line": p["border_strong"],
        "divider": p["border"],
        "track": p["track"],
        "text": p["text"],
        "muted": p["text3"],
        "faint": p["text4"],
        "accent": p["brand"],
        "accent_hover": p["accent_hover"],
        "ink": p["on_accent"],
        "matte": "#0e1015" if dark else "#18181b",
        "warning": p["warn"],
        "error": p["err"],
        "selection": p["tint_accent"],
        "black": "#000000",
        "on_stage": "#f5f5f2",
        "on_stage_muted": "#c2c1ba",
        "transport": "#0b0b0c",
    })
    return COLORS


def _controls_style():
    p = app_theme.P
    ic = app_theme.icon_paths()
    data = dict(COLORS)
    data.update({
        "border_focus": p["border_focus"],
        "press": p["press"],
        "tint_err": p["tint_err"],
        "check_icon": ic["check_on_accent"],
        "check_menu": ic["check_menu"],
        "chevron_right": ic["chevron_right"],
    })
    return ("""
QWidget { color: %(text)s; font-family: "VDSans", "Microsoft YaHei UI", "Segoe UI"; font-size: 14px; }
QLabel[role="muted"], QLabel[role="hint"] { color: %(muted)s; font-size: 12px; }
QLabel[role="value"] { color: %(accent)s; font-size: 12px; font-weight: 500; }
QToolButton, QPushButton, QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {
    border: 1px solid %(divider)s; border-radius: 6px; background: %(field)s; color: %(text)s;
    padding: 0 10px; min-height: 30px; font-size: 14px; outline: none;
}
QToolButton[plain="true"], QPushButton[plain="true"] {
    background: transparent; border: 1px solid transparent; padding: 0 8px;
}
QPushButton[variant="accent"] {
    background: %(accent)s; color: %(ink)s; border: none; font-weight: 600; padding: 0 16px; min-height: 32px;
}
QToolButton:hover, QPushButton:hover, QComboBox:hover, QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {
    background: %(hover)s; border-color: %(line)s;
}
QPushButton[variant="accent"]:hover { background: %(accent_hover)s; }
QToolButton[plain="true"]:hover, QPushButton[plain="true"]:hover { background: %(hover)s; border-color: transparent; }
QToolButton:checked, QPushButton:checked {
    background: %(selection)s; color: %(accent)s; border-color: %(accent)s;
}
QToolButton[plain="true"]:checked, QPushButton[plain="true"]:checked {
    background: %(selection)s; color: %(accent)s; border-color: transparent;
}
QToolButton:pressed, QPushButton:pressed { background: %(press)s; }
QToolButton:focus, QPushButton:focus, QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QCheckBox:focus, QToolButton[plain="true"]:focus, QPushButton[plain="true"]:focus {
    border: 2px solid %(border_focus)s;
}
QLineEdit[error="true"] { border: 1px solid %(error)s; background: %(tint_err)s; }
QPushButton:disabled, QToolButton:disabled, QLineEdit:disabled, QComboBox:disabled, QCheckBox:disabled {
    color: %(faint)s; background: transparent; border-color: %(divider)s;
}
QCheckBox {
    spacing: 8px; border: 1px solid transparent; border-radius: 4px; padding: 4px 2px;
    color: %(text)s; background: transparent; font-size: 14px;
}
QCheckBox::indicator {
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid %(line)s; background: %(field)s;
}
QCheckBox::indicator:hover { border-color: %(accent)s; }
QCheckBox::indicator:checked {
    border: 1px solid %(accent)s; background: %(accent)s; image: url(%(check_icon)s);
}
QCheckBox::indicator:disabled { border-color: %(divider)s; background: transparent; }
QMenu {
    background: %(menu)s; color: %(text)s; border: 1px solid %(line)s; border-radius: 8px; padding: 4px;
}
QMenu::item { min-height: 28px; padding: 4px 24px 4px 10px; border-radius: 4px; color: %(text)s; }
QMenu::item:selected { background: %(hover)s; color: %(text)s; }
QMenu::item:disabled { color: %(faint)s; }
QMenu::separator { height: 1px; background: %(divider)s; margin: 4px 8px; }
QMenu::indicator { width: 14px; height: 14px; padding-left: 6px; }
QMenu::indicator:checked { image: url(%(check_menu)s); }
QMenu::right-arrow { image: url(%(chevron_right)s); width: 12px; height: 12px; padding-right: 6px; }
QToolTip {
    background: %(menu)s; color: %(text)s; border: 1px solid %(line)s; border-radius: 6px;
    padding: 4px 8px; font-size: 12px;
}
""") % data


def build_base_style():
    """构建与主应用当前主题完全同步的播放器样式表。"""
    sync_colors()
    return (_controls_style() + """
QWidget#PlayerPage, QWidget#playerStage, QWidget#canvas { background: %(black)s; }
QFrame#transport { background: %(transport)s; border-top: 1px solid #1f2228; }
QWidget#blank { background: %(matte)s; }
QWidget#blank QLabel { color: %(on_stage)s; }
QWidget#blank QLabel[role="muted"] { color: %(on_stage_muted)s; }
QFrame#panel { background: %(panel)s; border: none; border-left: 1px solid %(divider)s; }
QFrame#panel[flyout="true"] { border: 1px solid %(line)s; border-radius: 8px; }
QWidget#panelPage, QScrollArea, QScrollArea > QWidget > QWidget { background: %(panel)s; }
QLabel[role="title"] { font-size: 16px; font-weight: 600; color: %(text)s; }
QLabel[role="emptyTitle"] { font-size: 24px; font-weight: 600; color: %(on_stage)s; }
QLabel[role="warning"] { color: %(warning)s; font-size: 12px; }
QLabel[role="section"] { font-size: 14px; font-weight: 600; color: %(text)s; }
QLabel[role="time"] { font-size: 12px; color: %(on_stage_muted)s; }
QFrame[role="divider"] { background: %(divider)s; }
QToolButton#sideGrip { background: rgba(20, 20, 22, 0.72); border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 6px; padding: 0; }
QToolButton#sideGrip:hover { background: rgba(40, 40, 44, 0.90); }
QComboBox { padding-right: 26px; }
QComboBox::drop-down { background: transparent; border: 0; width: 24px; }
QComboBox::down-arrow { width: 0; height: 0; }
QFrame#volumeFlyout { background: %(menu)s; border: 1px solid %(line)s; border-radius: 8px; }
QFrame#volumeFlyout QLabel[role="time"] { color: %(muted)s; }
QFrame#transport QToolButton[plain="true"], QFrame#transport QPushButton[plain="true"] { color: %(on_stage)s; padding: 0; }
QFrame#transport QToolButton[plain="true"]:hover, QFrame#transport QPushButton[plain="true"]:hover { background: rgba(255, 255, 255, 0.12); }
QFrame#transport QToolButton[plain="true"]:checked { background: transparent; color: %(accent)s; }
QFrame#transport QToolButton[plain="true"]:checked:hover { background: rgba(255, 255, 255, 0.12); }
QTabWidget::pane { border: 0; border-top: 1px solid %(divider)s; background: %(panel)s; }
QTabWidget::tab-bar { left: 8px; }
QTabBar::tab {
    color: %(muted)s; padding: 6px 8px; margin: 8px 2px; font-size: 13px;
    border: 1px solid transparent; border-radius: 6px; font-weight: 500;
}
QTabBar::tab:hover { color: %(text)s; background: %(hover)s; }
QTabBar::tab:selected { color: %(accent)s; background: %(selection)s; font-weight: 600; }
QTabBar::tab:focus { border-color: %(accent)s; }
QScrollArea { border: 0; }
QScrollBar:vertical { width: 6px; background: transparent; border: 0; }
QScrollBar::handle:vertical { background: %(line)s; min-height: 24px; border-radius: 3px; }
QScrollBar::handle:vertical:hover { background: %(faint)s; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; border: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QTableView, QListWidget {
    background: %(field)s; alternate-background-color: %(panel)s; border: none;
    border-radius: 8px; selection-background-color: %(selection)s; selection-color: %(text)s;
    gridline-color: %(divider)s; outline: 0; padding: 4px;
}
QTableView:focus, QListWidget:focus { border: 1px solid %(accent)s; }
QComboBox QAbstractItemView {
    background: %(menu)s; color: %(text)s; selection-background-color: %(hover)s; selection-color: %(text)s;
    border: 1px solid %(line)s; border-radius: 8px; padding: 4px; outline: 0;
}
QComboBox QAbstractItemView::item { min-height: 30px; padding: 0 10px; border-radius: 4px; }
QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected { background: %(hover)s; }
QTableView::item, QListWidget::item { padding: 6px 8px; border-radius: 4px; }
QHeaderView::section {
    color: %(muted)s; background: %(panel)s; border: none; border-bottom: 1px solid %(divider)s;
    padding: 6px 6px; font-size: 12px;
}
QFrame#playerTopBar { background: %(chrome)s; border: none; border-bottom: 1px solid %(divider)s; }
QListWidget#queue { background: %(panel)s; border: 0; padding: 0; }
""") % COLORS


BASE_STYLE = build_base_style()
CONTROLS_STYLE = _controls_style()
CHROME_STYLE = BASE_STYLE


def label(text="", role=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    if role:
        widget.setProperty("role", role)
    return widget


def primary(text):
    button = QPushButton(text)
    button.setProperty("variant", "accent")
    return button


def checkbox(text):
    widget = QCheckBox(text)
    return widget


class PlayerComboBox(QComboBox):
    def __init__(self):
        super().__init__()
        self.setItemDelegate(QStyledItemDelegate(self))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(32)
        self._arrow = make_icon("chevron-down", 14, "muted")

    def showPopup(self):
        v = self.view()
        bar = v.verticalScrollBar().sizeHint().width() if self.count() > self.maxVisibleItems() else 0
        v.setMinimumWidth(min(360, max(self.width(), v.sizeHintForColumn(0) + 20 + bar)))
        app_ui.style_combo_popup(self)
        super().showPopup()
        popup = v.window()
        if popup is not None and popup is not self.window():
            pos = popup.pos()
            scr = self.screen().availableGeometry() if self.screen() else None
            new_y = pos.y() + 4
            if scr is not None and new_y + popup.height() > scr.bottom():
                new_y = pos.y() - 4
            popup.move(pos.x(), new_y)

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        rect = self.style().subControlRect(
            QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxArrow, self,
        )
        self._arrow = make_icon("chevron-down", 14, "muted")
        painter = QPainter(self)
        self._arrow.paint(painter, rect, mode=QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled)
        painter.end()


def title_lines(text, font, width, *, wrap=False):
    metrics = QFontMetrics(font)
    if not wrap or metrics.horizontalAdvance(text) <= width or width <= 0:
        return (metrics.elidedText(text, Qt.TextElideMode.ElideRight, max(0, width)),)
    layout = QTextLayout(text, font)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layout.setTextOption(option)
    layout.beginLayout()
    line = layout.createLine()
    line.setLineWidth(width)
    layout.endLayout()
    encoded = text.encode("utf-16-le", "replace")
    split = 2 * line.textLength()
    first = encoded[:split].decode("utf-16-le", "replace").rstrip()
    remaining = encoded[split:].decode("utf-16-le", "replace").lstrip()
    return first, metrics.elidedText(remaining, Qt.TextElideMode.ElideRight, width)


class ElidedLabel(QLabel):
    def __init__(self, role="", *, wrap=False):
        super().__init__()
        self._caption = ""
        self._wrap = wrap
        self.setProperty("role", role)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def setCaption(self, text, detail=""):
        self._caption = " ".join(text.splitlines())
        self.setAccessibleName(text)
        self.setToolTip(detail or text)
        self._refreshText()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refreshText()

    def _refreshText(self):
        self.setText("\n".join(title_lines(self._caption, self.font(), self.width(), wrap=self._wrap)))


def make_icon(name, size=22, color="text"):
    result = QIcon()
    for mode, tone in ((QIcon.Mode.Normal, color), (QIcon.Mode.Disabled, "faint")):
        pixmap = QPixmap(size * 2, size * 2)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 24, size / 24)
        pen = QPen(QColor(COLORS[tone]), 1.55, Qt.PenStyle.SolidLine,
                   Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        def line(*points):
            path = QPainterPath(QPointF(*points[0]))
            for point in points[1:]:
                path.lineTo(*point)
            painter.drawPath(path)

        if name == "play":
            painter.setBrush(QColor(COLORS[tone]))
            line((8, 5), (19, 12), (8, 19), (8, 5))
        elif name == "pause":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(COLORS[tone]))
            for offset in (6, 14):
                painter.drawRoundedRect(QRectF(offset, 5, 4, 14), 1, 1)
        elif name == "queue":
            line((4, 6), (19, 6))
            line((4, 12), (13, 12))
            line((4, 18), (12, 18))
            line((16, 11), (21, 15), (16, 19), (16, 11))
        elif name in ("sound", "mute"):
            line((3, 9), (7, 9), (12, 5), (12, 19), (7, 15), (3, 15), (3, 9))
            if name == "sound":
                painter.drawArc(QRectF(9, 7, 12, 10), -66 * 16, 132 * 16)
                painter.drawArc(QRectF(8, 4, 15, 16), -58 * 16, 116 * 16)
            else:
                line((16, 9), (21, 15))
                line((21, 9), (16, 15))
        elif name in ("full", "restore"):
            inset = 4 if name == "full" else 8
            direction = 5 if name == "full" else -5
            for horiz, vert in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                xx, yy = 12 - horiz * (12 - inset), 12 - vert * (12 - inset)
                line((xx + horiz * direction, yy), (xx, yy), (xx, yy + vert * direction))
        elif name == "screen":
            painter.drawRoundedRect(QRectF(3, 4, 18, 15), 2, 2)
            line((10, 8), (15, 11.5), (10, 15), (10, 8))
        elif name in ("danmaku", "danmaku-off"):
            painter.drawRoundedRect(QRectF(3.5, 5, 17, 14), 3, 3)
            if name == "danmaku":
                line((7, 10), (14, 10))
                line((10, 14), (17, 14))
            else:
                line((6, 6), (18, 18))
        elif name == "panel":
            painter.drawRoundedRect(QRectF(3, 5, 18, 14), 2, 2)
            line((15, 5), (15, 19))
        elif name == "adjust":
            line((4, 8), (9, 8))
            line((13, 8), (20, 8))
            painter.drawEllipse(QPointF(11, 8), 2, 2)
            line((4, 16), (13, 16))
            line((17, 16), (20, 16))
            painter.drawEllipse(QPointF(15, 16), 2, 2)
        elif name == "folder":
            line((3, 18), (3, 6), (9, 6), (11, 8), (20, 8), (20, 18), (3, 18))
        elif name == "import":
            line((12, 3), (12, 14))
            line((8, 10), (12, 14), (16, 10))
            line((5, 15), (5, 20), (19, 20), (19, 15))
        elif name == "back":
            line((10, 6), (4, 12), (10, 18))
            line((4, 12), (20, 12))
        elif name in ("chevron-left", "chevron-right"):
            if name == "chevron-left":
                painter.translate(24, 0)
                painter.scale(-1, 1)
            line((9, 6), (15, 12), (9, 18))
        elif name == "chevron-down":
            line((6, 9), (12, 15), (18, 9))
        elif name == "more":
            painter.setBrush(QColor(COLORS[tone]))
            for cx in (5, 12, 19):
                painter.drawEllipse(QPointF(cx, 12), .85, .85)
        painter.end()
        result.addPixmap(pixmap, mode)
    return result


def icon_button(name, description, *, checkable=False):
    button = QToolButton()
    button.setProperty("plain", True)
    button.setIcon(make_icon(name))
    button.setIconSize(QSize(20, 20))
    button.setToolTip(description)
    button.setAccessibleName(description)
    button.setCheckable(checkable)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setFixedSize(32, 32)
    return button
