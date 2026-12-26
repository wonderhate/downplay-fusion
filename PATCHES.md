# PATCHES.md — DownPlay × LinkDownloader Windows 最小融合 (M1)

本文记录本分支对上游仓库的全部改动，便于后续定期同步（rebase / cherry-pick）上游更新。

## 锁定版本（Baseline）

| 来源 | 仓库 | 锁定 Commit | 说明 |
| :--- | :--- | :--- | :--- |
| 上游主界面与下载内核 | `MoyerZhang-Claude/link-downloader` (remote: `upstream`) | `19d30dbc3a587307ce386943c52ef2f2011ba0fd` | `v2.9.7`（发布 2.9.7，更新两端版本、升级基线和中英文说明） |
| 独立播放器模块来源 | `wonderhate/down-play` | `1e5d0646215d5123e162c0cc9a63ebdd367f2db2` | `v1.1.0`（`app/player/` 与 `app/view/pages/player_page.py`） |

当前本地分支：`fusion-m1`（未建远程仓库、未推送）。

## 对上游文件的改动清单

### 1. 改名、隔离数据目录、更新源指向自己
- `app/__init__.py`
  - `APP_NAME`: `'链接解析下载器'` → `'DownPlay'`（保留 `APP_VERSION = '2.9.7'`）。
- `app/config.py`
  - `data_root()`: `%APPDATA%\VideoDownloader` → `%APPDATA%\DownPlayFusion`，与原版 LinkDownloader 及原版 DownPlay 数据完全隔离。
  - `DEFAULT_DOWNLOAD_DIR`: `~/Downloads/链接解析下载器` → `~/Downloads/DownPlay`。
- `app/bilibili.py`
  - `DATA_DIR`: 改为复用 `app.config.DATA`，避免硬编码 `%APPDATA%\VideoDownloader` 导致 B站登录态读写到旧目录。
- `app/single_instance.py`
  - 默认目录检查与单实例锁前缀从 `VideoDownloader` / `VideoDownloader.App` 改为 `DownPlayFusion` / `DownPlayFusion.App`，避免与原版实例互斥。
- `app/app_update.py`
  - `REPO`: `'MoyerZhang-Claude/link-downloader'` → `'wonderhate/downplay-fusion'`（占位，待建立私有仓库后启用）。
  - `MIRROR`: 清空上游作者 R2 镜像 `https://dl.moyerzhang.com/`，并在 `parse_release()` 中对空镜像做保护。
  - `_ASSET` / `zip_name` 前缀: `LinkDownloader-` → `DownPlayFusion-`。
  - `User-Agent`: `LinkDownloader-update*` → `DownPlayFusion-update*`。
- `app/gui.py`（身份常量）
  - `GITHUB_URL`: 改为 `'https://github.com/wonderhate/downplay-fusion'`。
  - `APP_ID`: 改为 `'DownPlayFusion.App'`。

### 2. 三处最小挂钩（不侵入其他上游逻辑）
1. **侧边栏「播放」入口 + 播放器页面生命周期**
   - `app/sidebar.py`: 在 `nav` 区域新增 `self.nav_player = NavItem('播放', 'play_circle')` 并注册到 `self.navs['player']`。
   - `app/gui.py`: 导入 `player`；在 `_build_ui()` 挂载 `'player': player.create_page(self)`；在 `_go()` 与 `closeEvent()`（最小化到托盘）调用 `player.on_page_changed(...)` 自动暂停/恢复；在 `_shutdown()` 调用 `player.shutdown(self)`；新增薄转发方法 `play_file(path)` 与 `on_task_completed(task)`。
2. **下载完成卡片「播放」按钮**
   - `app/task_views.py`: 新增 `self.b_play`（下载页卡片为带图标文字按钮「播放」，解析卡片内嵌紧凑条为 `IconButton('play')`），仅在任务完成且媒体文件可播时显示，点击调用 `win.play_file(player.task_media_path(self.task))`。保留原 `b1`（系统打开）、`b2`、`b3` 行为不变。
3. **任务完成事件钩子**
   - `app/task_events.py`: 在 `on_status_changed()` 完成分支中增加 `if hasattr(host, 'on_task_completed'): host.on_task_completed(task)`（保持无 Qt 依赖），用于自动将新下载完成的视频加入播放器队列。

## 新增的独立模块（不改动上游其他文件）

- `app/player/`
  - `__init__.py`: 面向宿主窗口的最小门面（`is_playable`, `task_media_path`, `create_page`, `open_file`, `on_task_completed`, `on_page_changed`, `shutdown`）。
  - `page.py`: 移植自 `down-play/app/view/pages/player_page.py`，适配：
    - `APP_DATA_DIR` → `app.config.DATA`（配置存 `Player.ini`）
    - `revealInFolder` → `app.ui_kit.reveal_in_explorer`
    - 相对导入 `.clock` / `.controls` 等
    - 内置 `topBar`（高度 `TITLE_H`，右侧预留 `CAPTION_W` 让开无边框窗口按钮，全屏时隐藏）
    - 新增 `enqueuePath(path)` 供任务完成钩子静默入队
  - `mpv.py`: `app_root()` 改为 `Path(app.config.ROOT).resolve()`；缺失 DLL 提示语更新。
  - `media.py`: 去除 `app.platform.arch`，改为标准库 `platform.machine()` 判断 x64。
  - `comments.py` / `controls.py`: 对 `defusedxml` 与 `regex` 增加标准库 fallback（M1 不新增第三方 Python 依赖；后续如需严格 XML 防护或 `VERSION1` 正则语法再按需安装）。
  - `theme.py`: 去除 `qfluentwidgets.CheckBox`，改用原生 `QCheckBox`；补 `QFrame#playerTopBar` 样式。
  - `bas.py`, `blend.py`, `clock.py`, `layout.py`, `overlay.py`, `queue_view.py`, `surface.py`: 原样保留自 `down-play`。

## 独立播放器补充依赖（2026-12-25 已批准安装）

详见 `requirements-player.txt`（独立于上游 `requirements.txt`，便于日后同步上游）：
- `defusedxml==0.7.1`：安全解析 B站 XML 弹幕
- `regex==2026.12.23`：播放器弹幕屏蔽正则规则（支持 `VERSION1`）
- `numpy==2.5.5`：人像分割前后处理
- `onnxruntime==1.32.0`：人像防挡推理（CPUExecutionProvider；传递依赖 `flatbuffers==26.12.11`、`protobuf==7.37.1`）

## 本地运行时（不入库）

- `runtime/libmpv-2.dll` 与 `runtime/downplay-danmaku.dll`（已由 `.gitignore` 规则 `*.dll` 忽略），本轮从本机已安装的 `G:\Down Play\runtime\` 只读复制而来。
- `runtime/human_segmentation_pphumanseg_2023mar.onnx`（6.16 MB，已由 `.gitignore` 规则 `*.onnx` 忽略），从 `G:\Down Play\runtime\` 只读复制而来，供人像防挡推理使用。
- `ffmpeg/`（已由 `.gitignore` 规则 `/ffmpeg/` 忽略）：FFmpeg-Builds 的 `ffmpeg-n9.1-latest-win64-gpl-shared-9.1`（`n9.1-60-g6e8d120833-20261225`），含 `ffmpeg.exe`、`ffprobe.exe`、8 个 `av*` / `sw*` 动态库和 `LICENSE.txt`，用于音视频合流、弹幕烧录与 GIF。

## Windows 打包适配（2026-12-25）

- `build.spec`：改名产物为 `DownPlay`（`DownPlay.exe`、`DownPlayMCP.exe`、`dist/DownPlay/`）；显式收集播放器弹幕与人像防挡依赖（`defusedxml`、`regex`、`numpy`、`numpy.libs`、`onnxruntime`）；`pan-engine.exe` 改为可选（本轮不编译网盘引擎）；构建完成后自动组装 `runtime/`（`libmpv-2.dll`、`downplay-danmaku.dll`、`human_segmentation_pphumanseg_2023mar.onnx`）、`ffmpeg/`（`ffmpeg.exe`、`ffprobe.exe`）及 `LICENSE`/`PATCHES.md`；安装包入口 `installed-entry.exe` / `installed-mcp.exe` 仅在设置 `LD_BUILD_INSTALLER=1` 或 `LD_INSTALL_VERSION` 时输出至工作目录。
- `installer.iss`：改名 `DownPlay`，使用独立 `AppId` `{8C3D9E41-5A2F-4B8E-9D1C-7F6A3B2E1D04}` 与 `AppUserModelID` `DownPlayFusion.App`（避免与原版 LinkDownloader 冲突）；纳入 `runtime/`、`LICENSE` 与 `PATCHES.md`；置空 `OldAppExe` 并对相关引用加条件保护。
- `app/player/mpv.py`：`app_root()` 兼容 PyInstaller 安装版隔离目录 `_internal-<ver>/runtime/` 与便携版 `runtime/`（覆盖 `mpv.py`、`blend.py`、`overlay.py`）。
- `app/install_update.py`、`link_agent/runtime.py`：同步 `DownPlay.exe`、`DownPlayMCP.exe`、`DownPlay.previous-*.exe` 与独立 `APP_ID`。
- **图标来源**：沿用上游 `MoyerZhang-Claude/link-downloader` 的 `app/icon.ico`（「星芒落点」，`wonderhate/down-play` 仓库无独立应用 `.ico`）。
- **GPL 署名保留**：完整保留根目录 `LICENSE`、`PATCHES.md`、`notices/` 离线许可及「关于」页上游署名，未作删减。

## FFmpeg 瘦身（2026-12-26）

便携版 `ffmpeg/` 由 Gyan 9.1 完整版的两个静态程序（各 231 MB，共 440.5 MiB）换成 FFmpeg-Builds 的共享库版，共 10 个文件、201,232,203 字节（约 192 MiB），省 260,709,045 字节：

- 来源：`https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/latest/ffmpeg-n9.1-latest-win64-gpl-shared-9.1.zip`，SHA-256 `5e3730a14bc77288e9d544054ec160be0981f7ee0be1d50fc288d04b0b31eebf`（与发布页 `checksums.sha256` 一致）。
- `build.spec`：按固定清单复制 `ffmpeg/` 的 10 个文件，不再只复制两个 exe。
- 功能核对：烧录弹幕（ass 滤镜 + libx264）、GIF、封面抽帧、webp / AVIF 转 JPG、片段下载、重封装、flac 均已实测通过。
- 与上游锁定的关系：`tools/ffmpeg.json` 和 `notices/` 仍描述上游正式包的 FFmpeg `N-127709-g5993347a1b-20261019`，本融合包的 ffmpeg 与之不同，`tools/build_release.py` 的哈希核对会报「ffmpeg 文件和锁定版本不同」。同步这两处需要人工复核 `notices/windows.txt` 里的来源块，尚未做。

## 前端设计规范重构（2026-12-25）

依据《Antigravity 前端设计规范》（模式 A｜Windows Qt）完成主界面与内置播放器统一重构（无新增第三方依赖）：
- `app/theme.py`：4 级语义海拔（`LIGHT` / `DARK` / `OLED`）、5 档字阶（正文 14px / 标题 20·24px / 问候 32px）、32px 等高控件与 6px 圆角、7 态状态机（Rest/Hover/Pressed/Focus/Disabled/Loading/Error）、同心圆角下拉与菜单（8px-4px=4px）、`icon_paths()` 高清 3× 矢量图标导出、`apply_tabular_nums()` OpenType `tnum=1` 等宽数字。
- `app/titlebar.py` / `app/ui_kit.py`：`TITLE_H` 36 → 40（8px 节奏居中容纳 32px 按钮）；`COLUMN` 860 → 960。
- `app/ui.py`：新增 `style_popup_window()` / `style_menu()` / `style_combo_popup()` 实现无边框透明外角 + 实体 8px 圆角下拉与菜单（避免通配选择器级联清空底板）；`NoticeBar` 增加 `set_suppressed()` 支持播放页与设置弹窗暂避及恢复；`Toggle` 动效 110ms、`Toast` 进场 150ms OutCubic / 退场 100ms InCubic；`IconButton` / `SelectButton` / `NavItem` / `SideHeader` / `Card` / `Composer` / `Segmented` / `Overlay` / `Dialog` 圆角与热区统一。
- `app/gui.py` / `app/sidebar.py` / `app/task_views.py` / `app/result_card.py` / `app/results_page.py` / `app/history_page.py` / `app/settings_dialog.py`：补 `nav_player` 声明、接入 `NoticeBar` 切页/弹窗暂避与播放器主题同步、对齐 4/8px 节奏与 32px 等高控件、`tabular-nums`、历史菜单置顶「在内置播放器中播放」、热键输入框 `error` 校验态。
- `app/player/`（`__init__.py`, `theme.py`, `page.py`, `controls.py`, `queue_view.py`）：动态接入 `app.theme.P` 实现深浅色/OLED 同步；修复「智能防挡人像」等复选框对勾不显（复用 `check_on_accent` 矢量图标）；所有 `QMenu` 与 `PlayerComboBox` 改用无边框透明圆角弹窗；修复 `_apply_fullscreen` 中 `frameless.caption` → `frameless.buttons` Bug；右侧栏调宽至 `344px` 使 4 个 Tab 完整显示无裁切；正则规则校验失败标红 `error` 态。

## 同步上游建议

1. `git fetch upstream`
2. 查看上游新提交：`git log --oneline 19d30dbc3a587307ce386943c52ef2f2011ba0fd..upstream/main`
3. 在新分支 `git rebase --onto upstream/main 19d30dbc3a587307ce386943c52ef2f2011ba0fd`（通常仅需关注上述 8 个有改动的文件，独立目录 `app/player/` 基本零冲突）。
4. 同步完成后更新本文表格中的锁定 commit。
