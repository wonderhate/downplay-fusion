"""界面主题：向 Claude 应用看齐的暖色调浅色 / 深色主题。

- 颜色全部是「令牌」（P['text']、P['surface'] …），样式表和自绘控件都从这里取色，切换深浅色只要重新 apply()。
- 中文用微软雅黑；英文正文 VDSans、标题 VDSerif（程序自带的开源字体，最接近 Claude 的字体）。
- 带透明度的颜色写成 Qt 的 #AARRGGBB，样式表和 QColor 都认。
"""
import os
import re
import sys
import tempfile

from PySide6.QtCore import QObject, QPointF, Qt, Signal
from PySide6.QtGui import QColor, QFontDatabase, QGuiApplication, QImage, QPainter, QPainterPath, QPalette, QPen


def _a(hex_rgb, alpha):
    """'#rrggbb' + 不透明度(0~1) → Qt 的 '#AARRGGBB'"""
    return f'#{round(alpha * 255):02x}{hex_rgb[1:]}'


# 颜色参照 Claude 官方应用的新版（v2）配色（官方桌面 App 的界面文件里的颜色变量）。
# panel：设置面板这类浮在页面上的大面板（深色下比页面亮一档，和官方一样）。
LIGHT = {
    # 4 级语义海拔：sidebar(Sunken) #f3f2ee → bg(Default) #faf9f6 → surface(Raised) #ffffff → panel/menu(Overlay) #ffffff
    'bg': '#faf9f6', 'sidebar': '#f3f2ee', 'surface': '#ffffff', 'field': '#ffffff', 'menu': '#ffffff', 'panel': '#ffffff',
    'subtle': '#f1f0ec', 'chip': '#f5f4f0',
    'hover': _a('#1e1e1d', 0.06), 'press': _a('#1e1e1d', 0.10), 'selected': '#eae8e2', 'menu_hover': '#f1f0ec',
    'border': _a('#1e1e1d', 0.08), 'border_strong': _a('#1e1e1d', 0.15), 'border_hover': _a('#1e1e1d', 0.24),
    'border_focus': '#c6613f',
    'text': '#131313', 'text2': '#383835', 'text3': '#696762', 'text4': '#9a9890',
    'brand': '#d97757', 'accent': '#c6613f', 'accent_hover': '#b45636', 'accent_press': '#9f4b2f',
    'accent_off': '#e9b9a7', 'on_accent': '#ffffff', 'tint_accent': _a('#d97757', 0.13),
    'primary': '#131313', 'primary_hover': '#2c2c2a', 'primary_press': '#3d3d3a', 'on_primary': '#f9f9f7', 'primary_off': '#d2d1c7',
    'ok': '#3f7a2e', 'tint_ok': _a('#4f8a3a', 0.14), 'err': '#c0392f', 'tint_err': _a('#d03b3b', 0.11),
    'warn': '#9a6a12', 'info': '#256abf', 'tint_info': _a('#2370cd', 0.12),
    'track': '#e7e6e1', 'scroll': _a('#1e1e1d', 0.18), 'scroll_hover': _a('#1e1e1d', 0.32),
    'side_scroll': _a('#1e1e1d', 0.35), 'side_scroll_hover': _a('#1e1e1d', 0.47), 'side_scroll_press': _a('#1e1e1d', 0.58),
    'scrim': _a('#131313', 0.32), 'shadow': _a('#20201f', 0.12), 'selection': _a('#d97757', 0.24),
    'tooltip': '#131313', 'on_tooltip': '#f9f9f7', 'avatar': '#c6613f',
}

# 4 级语义海拔（深色每升一级提亮 4%~8%）：
# sidebar(Sunken) #141414 → bg(Default) #1a1a1a → surface(Raised) #232323 → field #262626 → panel/menu(Overlay) #2d2d2d
DARK = {
    'bg': '#1a1a1a', 'sidebar': '#141414', 'surface': '#232323', 'field': '#262626', 'menu': '#2d2d2d', 'panel': '#2d2d2d',
    'subtle': '#202020', 'chip': '#232323',
    'hover': _a('#ffffff', 0.08), 'press': _a('#ffffff', 0.12), 'selected': '#383838', 'menu_hover': '#3a3a3a',
    'border': _a('#ffffff', 0.08), 'border_strong': _a('#ffffff', 0.14), 'border_hover': _a('#ffffff', 0.24),
    'border_focus': '#d97757',
    'text': '#f5f5f2', 'text2': '#c6c5bc', 'text3': '#999790', 'text4': '#6e6c67',
    'brand': '#d97757', 'accent': '#c6613f', 'accent_hover': '#d9704c', 'accent_press': '#b45636',
    'accent_off': '#5a3628', 'on_accent': '#ffffff', 'tint_accent': _a('#d97757', 0.18),
    'primary': '#f5f5f2', 'primary_hover': '#e1e0d9', 'primary_press': '#cecdc4', 'on_primary': '#141414', 'primary_off': '#454442',
    'ok': '#8cc26a', 'tint_ok': _a('#4f8a3a', 0.28), 'err': '#eb6263', 'tint_err': _a('#d03b3b', 0.22),
    'warn': '#dcaa4f', 'info': '#5598e7', 'tint_info': _a('#2370cd', 0.24),
    'track': '#323232', 'scroll': _a('#ffffff', 0.16), 'scroll_hover': _a('#ffffff', 0.30),
    'side_scroll': _a('#e0e0e0', 0.35), 'side_scroll_hover': _a('#e0e0e0', 0.47), 'side_scroll_press': _a('#e0e0e0', 0.58),
    'scrim': _a('#000000', 0.55), 'shadow': _a('#000000', 0.48), 'selection': _a('#d97757', 0.34),
    'tooltip': '#f5f5f2', 'on_tooltip': '#141414', 'avatar': '#c6613f',
}

# 纯黑（OLED）：Sunken #000000 → Default #0b0b0b → Raised #161616 → field #1a1a1a → Overlay #222222
OLED = {
    'bg': '#0b0b0b', 'sidebar': '#000000', 'surface': '#161616', 'field': '#1a1a1a', 'menu': '#222222', 'panel': '#222222',
    'subtle': '#121212', 'chip': '#161616',
    'hover': _a('#ffffff', 0.08), 'press': _a('#ffffff', 0.12), 'selected': '#2a2a2a', 'menu_hover': '#2f2f2f',
    'border': _a('#ffffff', 0.10), 'border_strong': _a('#ffffff', 0.16), 'border_hover': _a('#ffffff', 0.26),
    'border_focus': '#d97757',
    'text': '#e2e1dc', 'text2': '#b5b3ab', 'text3': '#8f8d86', 'text4': '#64625d',
    'brand': '#d97757', 'accent': '#c6613f', 'accent_hover': '#d26e4c', 'accent_press': '#b45636',
    'accent_off': '#4d2f24', 'on_accent': '#f4f3ef', 'tint_accent': _a('#d97757', 0.16),
    'primary': '#d9d8d2', 'primary_hover': '#e6e5e0', 'primary_press': '#c6c5be', 'on_primary': '#121212', 'primary_off': '#3a3936',
    'ok': '#93b885', 'tint_ok': _a('#4f8a3a', 0.22), 'err': '#e07a72', 'tint_err': _a('#d03b3b', 0.20),
    'warn': '#d6ad62', 'info': '#86aee0', 'tint_info': _a('#2370cd', 0.20),
    'track': '#282828', 'scroll': _a('#ffffff', 0.14), 'scroll_hover': _a('#ffffff', 0.26),
    'side_scroll': _a('#e0e0e0', 0.35), 'side_scroll_hover': _a('#e0e0e0', 0.47), 'side_scroll_press': _a('#e0e0e0', 0.58),
    'scrim': _a('#000000', 0.72), 'shadow': _a('#000000', 0.62), 'selection': _a('#d97757', 0.34),
    'tooltip': '#e2e1dc', 'on_tooltip': '#121212', 'avatar': '#c6613f',
}

P = dict(LIGHT)          # 当前主题的颜色
MODES = {'system': '跟随系统', 'light': '浅色', 'dark': '深色'}

PLATFORM_COLORS = {
    'B站': '#fb7299', 'B站番剧': '#fb7299', '抖音': '#4b4b52', '快手': '#ff5000', 'YouTube': '#ff0033',
    'X': '#6b7280', 'TikTok': '#fe2c55', '微博': '#e6162d', '小红书': '#ff2442', 'Instagram': '#c13584',
    'Vimeo': '#1ab7ea', 'Facebook': '#1877f2', 'Twitch': '#9146ff', '西瓜视频': '#ff3b30',
    '百度网盘': '#06a7ff', '夸克网盘': '#4f6bf6', '123云盘': '#5a7cfa', 'Mega': '#d9272e', 'Telegram': '#2aabee',
    'UC网盘': '#f47a22', '迅雷云盘': '#2885ee',
    'BT 种子': '#3fa34d', 'PikPak': '#478dff', '视频号': '#fa9d3b', '汽水音乐': '#12a870',
}

# 任务状态 → 颜色令牌
STATUS_ROLE = {'running': 'brand', 'merging': 'info', 'done': 'ok', 'exists': 'ok', 'failed': 'err',
               'paused': 'text3', 'canceled': 'text4', 'queued': 'text3'}

# 字体和 Claude 应用一样：中文一律用系统黑体（微软雅黑），英文正文用 VDSans、标题用 VDSerif（最接近 Claude 的开源字体）。
# Claude 的「周一快乐，Moyer」就是中文黑体 + 英文衬线。
SERIF = 'VDSerif'
LATIN = 'VDSans'
DEFAULT_SANS = SANS = 'Microsoft YaHei UI'
MONO = 'Consolas'

# 字体设置（设置 → 字体）：整体字号、侧边栏字号（在整体的基础上再调）、自选字体。启动时由 set_font_prefs 设好，改了要重启。
FONT = {'scale': 1.0, 'side': 1.0, 'latin': '', 'cjk': '', 'serif': ''}
# 这些样式规则属于侧边栏，字号用侧边栏的比例
_SIDE_SELECTORS = ('brandName', '#sidebar', 'sideHint', 'accountName', 'accountSub')


def set_font_prefs(scale=100, side=100, latin='', cjk='', serif=''):
    """scale / side 是百分比（80～160）；latin / cjk / serif 是字体名，空 = 用默认（VDSans / 微软雅黑 / VDSerif）。"""
    FONT['scale'] = min(1.6, max(0.8, (scale or 100) / 100))
    FONT['side'] = min(1.6, max(0.8, (side or 100) / 100))
    FONT.update(latin=latin or '', cjk=cjk or '', serif=serif or '')


def font_factor(area='main'):
    return FONT['scale'] * (FONT['side'] if area == 'side' else 1.0)


def fs(px, area='main'):
    """按字体设置缩放后的像素字号"""
    return max(8, round(px * font_factor(area)))


def _scale_qss(qss):
    """样式表里的 font-size: Npx 按字号设置缩放；侧边栏的规则用侧边栏的比例"""
    if FONT['scale'] == 1.0 and FONT['side'] == 1.0:
        return qss

    def rule(m):
        area = 'side' if any(k in m.group(1) for k in _SIDE_SELECTORS) else 'main'
        body = re.sub(r'font-size:\s*(\d+)px', lambda f: f'font-size: {fs(int(f.group(1)), area)}px', m.group(2))
        return m.group(1) + '{' + body + '}'
    return re.sub(r'([^{}]+)\{([^{}]*)\}', rule, qss)


class _Signals(QObject):
    changed = Signal()


signals = _Signals()
_state = {'mode': 'system', 'dark': False, 'oled': False, 'fonts': False}


def c(role, alpha=None):
    """取当前主题颜色（QColor）。alpha 可覆盖不透明度（0~1）。"""
    col = QColor(P.get(role, role))
    if alpha is not None:
        col.setAlphaF(alpha)
    return col


def status_color(status):
    return c(STATUS_ROLE.get(status, 'text3'))


def is_dark():
    return _state['dark']


def mode():
    return _state['mode']


def _system_dark():
    try:
        return QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:  # noqa: BLE001 - 旧版 Qt 没有这个接口
        return False


def font_dirs():
    base = os.path.dirname(os.path.abspath(__file__))
    return [os.path.join(base, 'fonts'), os.path.join(getattr(sys, '_MEIPASS', base), 'app', 'fonts')]


def load_fonts():
    """注册自带的英文字体（VDSans / VDSerif）；万一没找到，英文退回 Segoe UI / Georgia。"""
    global SERIF, LATIN
    if _state['fonts']:
        return
    _state['fonts'] = True
    fams = set()
    for d in font_dirs():
        if os.path.isdir(d):
            for name in sorted(os.listdir(d)):
                if name.lower().endswith(('.ttf', '.otf')):
                    fid = QFontDatabase.addApplicationFont(os.path.join(d, name))
                    fams.update(QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else [])
            if fams:
                break
    if 'VDSerif' not in fams:
        SERIF = 'Georgia'
    if 'VDSans' not in fams:
        LATIN = 'Segoe UI'
    # 设置里选了电脑上装的字体（比如自己装的 Anthropic Sans）：装了才用，卸掉了就退回默认
    global SANS
    installed = set(QFontDatabase.families())
    if FONT['latin'] in installed:
        LATIN = FONT['latin']
    if FONT['serif'] in installed:
        SERIF = FONT['serif']
    if FONT['cjk'] in installed:
        SANS = FONT['cjk']


def ui_families():
    return [LATIN, SANS]


def is_oled():
    """现在是不是纯黑（OLED）配色"""
    return _state['dark'] and _state['oled']


def apply(app, new_mode=None, oled=None):
    """应用主题（new_mode: system / light / dark；oled：深色时用纯黑）。系统深浅色变化时再调用一次即可。"""
    if new_mode:
        _state['mode'] = new_mode if new_mode in MODES else 'system'
    if oled is not None:
        _state['oled'] = bool(oled)
    m = _state['mode']
    dark = _system_dark() if m == 'system' else m == 'dark'
    _state['dark'] = dark
    colors = (OLED if _state['oled'] else DARK) if dark else LIGHT
    if P == colors and app.styleSheet():
        return      # 颜色没变（浅色时开关「纯黑」、系统是浅色时从「跟随系统」换成「浅色」）：不用把整个界面重画一遍
    P.clear()
    P.update(colors)
    load_fonts()
    app.setPalette(_palette())
    qss = stylesheet()
    if app.styleSheet():
        # 已经有样式表时直接换新的，Qt 会把每个控件按它嵌套的层数重复套好几遍样式（界面上卡片多时切换要 1～2 秒）；
        # 先清空再设置走的是「换整个样式」的路子，每个控件只套一遍（和程序启动时第一次设样式表一样），快 6～7 倍：
        # 12-11 实测 40 张解析卡片 + 打开设置面板，2.1 秒 → 0.35 秒，画出来逐像素一样。两步之间不处理事件，不会闪
        app.setStyleSheet('')
    app.setStyleSheet(qss)
    signals.changed.emit()


def _palette():
    pal = QPalette()
    for group in (QPalette.Active, QPalette.Inactive, QPalette.Disabled):
        pal.setColor(group, QPalette.Window, c('bg'))
        pal.setColor(group, QPalette.Base, c('field'))
        pal.setColor(group, QPalette.AlternateBase, c('subtle'))
        pal.setColor(group, QPalette.Button, c('surface'))
        pal.setColor(group, QPalette.ToolTipBase, c('tooltip'))
        pal.setColor(group, QPalette.ToolTipText, c('on_tooltip'))
        pal.setColor(group, QPalette.Highlight, c('selection'))
        pal.setColor(group, QPalette.HighlightedText, c('text'))
        pal.setColor(group, QPalette.PlaceholderText, c('text4'))
        pal.setColor(group, QPalette.Link, c('accent'))
        dim = group == QPalette.Disabled
        for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
            pal.setColor(group, role, c('text4' if dim else 'text'))
    return pal


def apply_tabular_nums(target):
    """给 QWidget 或 QFont 启用 OpenType 等宽数字（tnum=1），避免进度/时间/速度跳动。"""
    try:
        from PySide6.QtGui import QFont
        is_font = isinstance(target, QFont)
        f = QFont(target) if is_font else QFont(target.font())
        f.setFeature(QFont.Tag('tnum'), 1)
        if is_font:
            return f
        target.setFont(f)
        return f
    except Exception:  # noqa: BLE001
        return target


# ---------------------------------------------------------------- 样式表用的小图标

_icon_cache = {}


def _make_icons():
    d = os.path.join(tempfile.gettempdir(), 'video_downloader_theme')
    os.makedirs(d, exist_ok=True)
    tag = f'{"d" if _state["dark"] else "l"}_{P["on_primary"]}_{P["on_accent"]}_{P["text"]}'
    if tag in _icon_cache:
        return _icon_cache[tag]
    file_tag = ('o' if is_oled() else 'd') if _state['dark'] else 'l'
    paths = {}

    def save(name, draw, size=14):
        path = os.path.join(d, f'{name}_{file_tag}.png')
        img = QImage(size * 3, size * 3, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(3, 3)
        draw(p)
        p.end()
        img.save(path)
        paths[name] = path.replace('\\', '/')

    def stroke(color, pts, width=1.6):
        def draw(p):
            p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            path = QPainterPath(QPointF(*pts[0]))
            for pt in pts[1:]:
                path.lineTo(*pt)
            p.drawPath(path)
        return draw

    save('chevron', stroke(P['text3'], [(3.5, 5.5), (7, 9), (10.5, 5.5)]))
    save('chevron_off', stroke(P['text4'], [(3.5, 5.5), (7, 9), (10.5, 5.5)]))
    save('chevron_right', stroke(P['text3'], [(5.5, 3.5), (9, 7), (5.5, 10.5)]))
    save('check', stroke(P['on_primary'], [(3.3, 7.2), (6.0, 9.9), (10.8, 4.3)], 1.9))
    save('check_on_accent', stroke(P['on_accent'], [(3.3, 7.2), (6.0, 9.9), (10.8, 4.3)], 2.0))
    save('check_menu', stroke(P['text'], [(3.5, 7.2), (6, 9.8), (10.8, 4.4)], 1.7))
    save('dash', stroke(P['on_primary'], [(4, 7), (10, 7)], 1.9))
    _icon_cache[tag] = paths
    return paths


def icon_paths():
    """供播放器等子模块复用当前主题的高清矢量小图标路径（如 check_on_accent）。"""
    return _make_icons()


def stylesheet():
    return _scale_qss(_stylesheet())


def _stylesheet():
    p = P
    ic = _make_icons()
    # 任务状态文字的颜色：换状态时只改控件的名字（st_ok、st_err…），不用每次刷新进度都重设样式表
    status_rules = ''.join(f'QLabel#st_{r} {{ font-size: 12px; color: {p[r]}; }}\n'
                           for r in ('brand', 'info', 'ok', 'err', 'warn', 'text2', 'text3', 'text4'))
    # 单屏 <= 5 档核心字号阶梯：12 / 14 / 16 / 20 / 24（首页问候语 32 作为 Hero 展示）
    return f"""
QWidget {{ font-size: 14px; color: {p['text']}; }}
QMainWindow, QDialog {{ background: {p['bg']}; }}
QWidget#central, QWidget#page {{ background: {p['bg']}; }}
QWidget#clear {{ background: transparent; }}
QFrame#sidebar {{ background: {p['sidebar']}; border: none; border-right: 1px solid {p['border']}; }}
QLabel {{ background: transparent; }}

QLabel#greeting {{ font-family: "{SERIF}", "{SANS}"; font-size: 32px; color: {p['text']}; }}
QLabel#pageTitle {{ font-family: "{SERIF}", "{SANS}"; font-size: 24px; color: {p['text']}; }}
QLabel#brandName {{ font-family: "{SERIF}", "{SANS}"; font-size: 16px; font-weight: 600; color: {p['text']}; }}
QLabel#serifSmall {{ font-family: "{SERIF}", "{SANS}"; font-size: 16px; color: {p['text2']}; }}
QLabel#panelTitle {{ font-size: 20px; font-weight: 600; color: {p['text']}; }}
QLabel#dialogTitle {{ font-size: 20px; font-weight: 600; color: {p['text']}; }}
QLabel#dialogText {{ font-size: 14px; color: {p['text2']}; }}
QLabel#dialogSub {{ font-size: 12px; color: {p['text3']}; }}
QLabel#updGroup {{ font-size: 14px; font-weight: 600; color: {p['text']}; padding: 6px 0 2px 0; }}
QLabel#updItem {{ font-size: 14px; color: {p['text2']}; padding: 3px 0; }}
QPushButton#link {{ background: transparent; border: none; color: {p['text3']}; padding: 4px 4px; min-height: 24px; font-size: 12px; }}
QPushButton#link:hover {{ color: {p['text']}; text-decoration: underline; }}
QPushButton#link:focus {{ border: 2px solid {p['border_focus']}; border-radius: 4px; }}
QLabel#sectionTitle {{ font-size: 16px; font-weight: 600; color: {p['text']}; }}
QLabel#headTitle {{ font-size: 14px; font-weight: 600; color: {p['text']}; }}
QLabel#cardTitle {{ font-size: 14px; font-weight: 600; color: {p['text']}; }}
QLabel#cardTitleDim {{ font-size: 14px; color: {p['text3']}; }}
QLabel#rowLabel {{ font-size: 14px; color: {p['text']}; }}
QLabel#rowDesc, QLabel#meta, QLabel#hint {{ font-size: 12px; color: {p['text3']}; }}
QLabel#metaStrong {{ font-size: 12px; font-weight: 500; color: {p['text2']}; }}
QLabel#metaError {{ font-size: 12px; color: {p['err']}; }}
QLabel#whyHead {{ font-size: 14px; font-weight: 600; color: {p['err']}; }}
QLabel#whyBody {{ font-size: 14px; color: {p['text2']}; }}
QLabel#metaOk {{ font-size: 12px; color: {p['ok']}; }}
QLabel#metaBusy {{ font-size: 12px; color: {p['brand']}; }}
{status_rules}QLabel#sideSection {{ font-size: 12px; color: {p['text3']}; padding-left: 8px; }}
QLabel#tagOk {{ background: {p['tint_ok']}; color: {p['ok']}; border-radius: 4px; padding: 2px 8px; font-size: 12px; font-weight: 500; }}
QLabel#tagInfo {{ background: {p['tint_info']}; color: {p['info']}; border-radius: 4px; padding: 2px 8px; font-size: 12px; font-weight: 500; }}
QLabel#tagAccent {{ background: {p['tint_accent']}; color: {p['accent']}; border-radius: 4px; padding: 2px 8px; font-size: 12px; font-weight: 500; }}
QLabel#kbd {{ background: {p['subtle']}; color: {p['text3']}; border: 1px solid {p['border']}; border-radius: 4px; padding: 0 5px; font-size: 12px; }}
QLabel#link {{ color: {p['accent']}; }}

/* ---------- 按钮（标准 32px 等高 + 6px 圆角 + 7 态） ---------- */
QPushButton {{
    background: {p['surface']}; color: {p['text']}; border: 1px solid {p['border_strong']};
    border-radius: 6px; padding: 0 14px; min-height: 30px; font-size: 14px; outline: none;
}}
QPushButton:hover {{ background: {p['hover']}; border-color: {p['border_hover']}; }}
QPushButton:pressed {{ background: {p['press']}; border-color: {p['border_hover']}; }}
QPushButton:focus {{ border: 2px solid {p['border_focus']}; padding: 0 13px; }}
QPushButton:disabled {{ color: {p['text4']}; border-color: {p['border']}; background: transparent; }}
QPushButton[loading="true"] {{ color: {p['text3']}; }}

QPushButton#primary {{
    background: {p['primary']}; color: {p['on_primary']}; border: none;
    font-weight: 600; padding: 0 16px; min-height: 32px; border-radius: 6px;
}}
QPushButton#primary:hover {{ background: {p['primary_hover']}; }}
QPushButton#primary:pressed {{ background: {p['primary_press']}; }}
QPushButton#primary:focus {{ border: 2px solid {p['brand']}; padding: 0 14px; }}
QPushButton#primary:disabled {{ background: {p['primary_off']}; color: {p['on_primary']}; }}
QPushButton#primary[compact="true"] {{ min-height: 28px; padding: 0 12px; font-size: 13px; }}

QPushButton#accent {{
    background: {p['accent']}; color: {p['on_accent']}; border: none;
    font-weight: 600; padding: 0 16px; min-height: 32px; border-radius: 6px;
}}
QPushButton#accent:hover {{ background: {p['accent_hover']}; }}
QPushButton#accent:pressed {{ background: {p['accent_press']}; }}
QPushButton#accent:focus {{ border: 2px solid {p['primary']}; padding: 0 14px; }}
QPushButton#accent:disabled {{ background: {p['accent_off']}; color: {p['on_accent']}; }}

QPushButton#done {{
    background: {p['ok']}; color: {p['on_primary'] if is_dark() else '#ffffff'}; border: none;
    font-weight: 600; padding: 0 16px; min-height: 32px; border-radius: 6px;
}}
QPushButton#done:pressed {{ background: {p['ok']}; }}

QPushButton#ghost {{
    background: transparent; border: none; color: {p['text2']};
    padding: 0 12px; min-height: 32px; border-radius: 6px;
}}
QPushButton#ghost:hover {{ background: {p['hover']}; color: {p['text']}; }}
QPushButton#ghost:pressed {{ background: {p['press']}; }}
QPushButton#ghost:focus {{ border: 2px solid {p['border_focus']}; padding: 0 10px; }}
QPushButton#ghost:disabled {{ color: {p['text4']}; }}

QPushButton#danger {{ color: {p['err']}; }}
QPushButton#danger:hover {{ background: {p['tint_err']}; border-color: {p['err']}; }}
QPushButton#danger:pressed {{ background: {p['tint_err']}; }}
QPushButton#small {{ min-height: 26px; padding: 0 10px; font-size: 12px; }}
QPushButton[compact="true"] {{ min-height: 28px; padding: 0 12px; font-size: 13px; }}

/* ---------- 输入（与按钮精确 32px 等高 + 6px 圆角 + Error/Focus 态） ---------- */
QLineEdit, QSpinBox, QPlainTextEdit#field {{
    background: {p['field']}; color: {p['text']}; border: 1px solid {p['border_strong']}; border-radius: 6px;
    padding: 0 10px; min-height: 30px; font-size: 14px;
    selection-background-color: {p['selection']}; selection-color: {p['text']};
}}
QPlainTextEdit#field {{ padding: 8px 10px; }}
QLineEdit:hover, QSpinBox:hover, QPlainTextEdit#field:hover {{ border-color: {p['border_hover']}; }}
QLineEdit:focus, QSpinBox:focus, QPlainTextEdit#field:focus {{ border: 2px solid {p['border_focus']}; padding: 0 9px; }}
QPlainTextEdit#field:focus {{ padding: 7px 9px; }}
QLineEdit:disabled, QSpinBox:disabled, QPlainTextEdit#field:disabled {{ color: {p['text4']}; border-color: {p['border']}; background: {p['subtle']}; }}
QLineEdit[error="true"], QSpinBox[error="true"], QComboBox[error="true"] {{
    border: 1px solid {p['err']}; background: {p['tint_err']};
}}
QLineEdit#search {{ background: {p['field']}; border-radius: 8px; padding: 0 12px; min-height: 34px; font-size: 14px; }}
QLineEdit#searchBig {{ background: transparent; border: none; padding: 8px 4px; font-size: 16px; }}
QPlainTextEdit#composer {{
    background: transparent; border: none; padding: 0; font-size: 14px; color: {p['text']};
    selection-background-color: {p['selection']}; selection-color: {p['text']};
}}
QPlainTextEdit#log {{
    background: transparent; border: none; padding: 4px; color: {p['text2']};
    font-family: {MONO}, "{SANS}"; font-size: 12px; selection-background-color: {p['selection']};
}}
QSpinBox::up-button, QSpinBox::down-button {{ width: 0; border: none; }}

QComboBox {{
    background: {p['field']}; color: {p['text']}; border: 1px solid {p['border_strong']}; border-radius: 6px;
    padding: 0 4px 0 12px; min-height: 30px; font-size: 14px;
}}
QComboBox:hover {{ border-color: {p['border_hover']}; }}
QComboBox:on {{ border-color: {p['border_focus']}; }}
QComboBox:focus {{ border: 2px solid {p['border_focus']}; padding-left: 11px; }}
QComboBox:disabled {{ color: {p['text4']}; border-color: {p['border']}; background: {p['subtle']}; }}
QComboBox::drop-down {{ border: none; width: 28px; subcontrol-origin: padding; subcontrol-position: center right; }}
QComboBox::down-arrow {{ image: url({ic['chevron']}); width: 14px; height: 14px; }}
QComboBox::down-arrow:disabled {{ image: url({ic['chevron_off']}); }}
/* 同心圆角下拉列表：外 8px - 内距 4px = 悬停条 4px */
QComboBox QAbstractItemView {{
    background: {p['menu']}; color: {p['text']}; border: 1px solid {p['border_strong']};
    border-radius: 8px; padding: 4px; outline: 0;
    selection-background-color: {p['menu_hover']}; selection-color: {p['text']};
}}
QComboBox QAbstractItemView::item {{ min-height: 32px; padding: 0 10px; border-radius: 4px; color: {p['text']}; }}
QComboBox QAbstractItemView::item:selected, QComboBox QAbstractItemView::item:hover {{ background: {p['menu_hover']}; }}
QComboBox QAbstractItemView::item:disabled {{ color: {p['text4']}; }}

QCheckBox, QRadioButton {{ spacing: 8px; color: {p['text']}; background: transparent; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {p['border_hover']};
    background: {p['field']}; }}
QCheckBox::indicator:hover {{ border-color: {p['accent']}; }}
QCheckBox::indicator:checked {{ border: 1px solid {p['accent']}; background: {p['accent']}; image: url({ic['check_on_accent']}); }}
QCheckBox::indicator:focus {{ border: 2px solid {p['border_focus']}; }}
QCheckBox::indicator:disabled {{ border-color: {p['border']}; background: {p['subtle']}; }}

/* ---------- 列表（选集） ---------- */
QListWidget {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px; padding: 4px;
    outline: 0; }}
QListWidget::item {{ padding: 6px 8px; border-radius: 4px; color: {p['text']}; }}
QListWidget::item:hover {{ background: {p['hover']}; }}
QListWidget::item:selected {{ background: {p['selected']}; color: {p['text']}; }}
QListWidget::item:disabled {{ color: {p['text4']}; }}
QListView::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {p['border_hover']};
    background: {p['field']}; }}
QListView::indicator:checked {{ border: 1px solid {p['accent']}; background: {p['accent']}; image: url({ic['check_on_accent']}); }}

/* ---------- 网盘分享的文件树 ---------- */
QTreeWidget#panTree {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px; padding: 4px;
    outline: 0; }}
QTreeWidget#panTree::item {{ height: 32px; color: {p['text']}; border: none; border-radius: 4px; }}
QTreeWidget#panTree::item:hover {{ background: {p['hover']}; }}
/* Telegram 频道里的文件列表（带缩略图，行高一些） */
QTreeWidget#tgList {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px; padding: 4px;
    outline: 0; }}
QTreeWidget#tgList::item {{ height: 48px; color: {p['text']}; border: none; border-radius: 4px; }}
QTreeWidget#tgList::item:hover {{ background: {p['hover']}; }}
QTreeWidget#tgList::item:selected {{ background: {p['selected']}; color: {p['text']}; }}
QTreeView::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {p['border_hover']};
    background: {p['field']}; }}
QTreeView::indicator:checked {{ border: 1px solid {p['accent']}; background: {p['accent']}; image: url({ic['check_on_accent']}); }}
QTreeView::indicator:indeterminate {{ border: 1px solid {p['accent']}; background: {p['accent']}; image: url({ic['dash']}); }}
QTreeView::branch {{ background: transparent; }}
QTreeView::branch:has-children:closed {{ image: url({ic['chevron_right']}); }}
QTreeView::branch:has-children:open {{ image: url({ic['chevron']}); }}

QScrollArea {{ background: transparent; border: none; }}
/* 滚动条不在这里写：日志、列表、下拉框的原生滚动条由 ui.FluentStyle 画成 Claude 款（写了 QScrollBar 规则就会被样式表接管） */

QProgressBar {{ background: {p['track']}; border: none; border-radius: 3px; max-height: 6px; min-height: 6px;
    text-align: center; color: transparent; }}
QProgressBar::chunk {{ background: {p['brand']}; border-radius: 3px; }}

QTabWidget::pane {{ border: none; background: transparent; }}
QTabBar::tab {{ background: transparent; color: {p['text3']}; padding: 8px 16px; border: none;
    border-bottom: 2px solid transparent; font-size: 14px; }}
QTabBar::tab:selected {{ color: {p['text']}; border-bottom: 2px solid {p['brand']}; }}
QGroupBox {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 12px;
    margin-top: 16px; padding: 16px 12px 12px 12px; font-weight: 600; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; top: 2px; padding: 0 4px; }}

/* ---------- 弹出层（同心圆角：外 8px - 内距 4px = 菜单项 4px） ---------- */
QMenu {{ background: {p['menu']}; border: 1px solid {p['border_strong']}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ min-height: 28px; padding: 4px 24px 4px 10px; border-radius: 4px; color: {p['text']}; background: transparent; font-size: 14px; }}
QMenu::item:selected {{ background: {p['menu_hover']}; }}
QMenu::item:disabled {{ color: {p['text3']}; }}
QMenu::separator {{ height: 1px; background: {p['border']}; margin: 4px 8px; }}
QMenu::icon {{ padding-left: 8px; }}
QMenu::indicator {{ width: 14px; height: 14px; padding-left: 8px; }}
QMenu::indicator:checked {{ image: url({ic['check_menu']}); }}
QMenu::right-arrow {{ image: url({ic['chevron_right']}); width: 12px; height: 12px; padding-right: 8px; }}
QToolTip {{ background: {p['tooltip']}; color: {p['on_tooltip']}; border: none; border-radius: 6px; padding: 4px 8px; font-size: 12px; }}
"""
