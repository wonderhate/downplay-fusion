"""Independent DownPlay player module mounted into LinkDownloader.

Only three host hooks call into this facade:
1. Sidebar "播放" nav entry + page mount / lifecycle (app/sidebar.py, app/gui.py)
2. Completed download card "播放" button (app/task_views.py)
3. Task completed event hook (app/task_events.py)
"""
from __future__ import annotations

import os
from pathlib import Path

from .media import PLAYBACK_AVAILABLE, isVideo


def is_playable(path: str | os.PathLike[str] | None) -> bool:
    if not path:
        return False
    p = Path(path)
    return isVideo(p) and p.is_file()


def task_media_path(task) -> str:
    burned = getattr(task, 'burned_path', '') or ''
    if burned and os.path.isfile(burned):
        return burned
    return getattr(task, 'filepath', '') or ''


def create_page(win):
    from .page import PlayerPage

    page = PlayerPage(win)
    page.returnRequested.connect(lambda: win._go('tasks'))
    page.fullscreenRequested.connect(lambda enabled: _apply_fullscreen(win, page, enabled))
    return page


def _apply_fullscreen(win, page, enabled: bool) -> None:
    sidebar = getattr(win, 'sidebar', None)
    side_grip = getattr(win, 'side_grip', None)
    frameless = getattr(win, 'frameless', None)
    if enabled:
        if sidebar is not None:
            sidebar.hide()
        if side_grip is not None:
            side_grip.hide()
        if frameless is not None and getattr(frameless, 'buttons', None) is not None:
            frameless.buttons.hide()
        win.showFullScreen()
        page.setFullscreen(True)
    else:
        page.setFullscreen(False)
        win.showNormal()
        if sidebar is not None:
            sidebar.show()
        if side_grip is not None and not getattr(win.settings, 'sidebar_collapsed', False):
            side_grip.show()
            side_grip.place()
        if frameless is not None and getattr(frameless, 'buttons', None) is not None:
            frameless.buttons.show()


def _get_page(win):
    pages = getattr(win, 'pages', None)
    return pages.get('player') if isinstance(pages, dict) else None


def open_file(win, path: str | os.PathLike[str] | None) -> bool:
    if not path or not os.path.exists(path):
        win.notify('文件不存在（可能已被移动或删除）', 'error')
        return False
    if not PLAYBACK_AVAILABLE:
        win.notify('当前平台暂不支持内置播放器', 'error')
        return False
    if not is_playable(path):
        win.open_file(str(path))
        return False
    page = _get_page(win)
    if page is None:
        win.open_file(str(path))
        return False
    win._go('player')
    page.openPaths([str(path)])
    return True


def on_task_completed(win, task) -> None:
    page = _get_page(win)
    if page is None:
        return
    media = task_media_path(task)
    if is_playable(media):
        page.enqueuePath(media)


def on_page_changed(win, page_key: str) -> None:
    page = _get_page(win)
    if page is not None:
        page.setActive(page_key == 'player')


def on_theme_changed(win) -> None:
    page = _get_page(win)
    if page is not None and hasattr(page, 'apply_theme'):
        page.apply_theme()


def shutdown(win) -> None:
    page = _get_page(win)
    if page is not None:
        page.shutdown()
