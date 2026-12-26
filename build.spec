# PyInstaller 打包配置（DownPlay Windows onedir / 安装版共用）
# 支持直接运行：.venv\Scripts\python.exe -m PyInstaller --noconfirm build.spec
# 也可通过环境变量 LD_BUILD / LD_INSTALL_VERSION / LD_BUILD_INSTALLER / LD_INSTALLER_OUT 传入构建目录
from datetime import datetime, timezone
from importlib import metadata as _md
import json
import os
import re
import shutil
import subprocess
import sys

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_delvewheel_libs_directory,
    collect_dynamic_libs,
    collect_submodules,
    copy_metadata,
)


def _read_app_version():
    init_py = os.path.join(SPECPATH, 'app', '__init__.py')
    with open(init_py, encoding='utf-8') as _f:
        m = re.search(r"APP_VERSION\s*=\s*'([^']+)'", _f.read())
    return m.group(1) if m else '0.0.0'


APP_NAME = 'DownPlay'
APP_VERSION = os.environ.get('LD_INSTALL_VERSION') or _read_app_version()
work = os.environ.get('LD_BUILD') or os.path.join(SPECPATH, 'build', 'work')
os.makedirs(os.path.join(work, 'assets'), exist_ok=True)

build_info_path = os.path.join(work, 'assets', 'build-info.txt')
if not os.path.isfile(build_info_path):
    try:
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=SPECPATH).decode('ascii').strip()
    except (OSError, subprocess.CalledProcessError):
        commit = 'local'
    stamp = f"{commit} {datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} local-onedir"
    with open(build_info_path, 'w', encoding='ascii') as _f:
        _f.write(stamp)

hiddenimports = collect_submodules('yt_dlp_ejs') + [
    'curl_cffi',
    'app.player.page',
    'defusedxml',
    'defusedxml.ElementTree',
    'regex',
    'numpy',
    'onnxruntime',
    'onnxruntime.capi',
    'onnxruntime.capi.onnxruntime_pybind11_state',
    'onnxruntime.capi._pybind_state',
    'onnxruntime.capi.onnxruntime_inference_collection',
    'onnxruntime.capi.onnxruntime_validation',
    'onnxruntime.capi.build_and_package_info',
    'onnxruntime.capi.version_info',
    'onnxruntime.capi._ld_preload',
]

# app/fonts：界面英文字体 VDSans / VDSerif（Hanken Grotesk、Source Serif 4 子集，OFL 授权）；界面图标用 QtSvg 渲染
datas = [('app/icon.ico', 'app'), ('app/fonts', 'app/fonts')] + collect_data_files('yt_dlp_ejs')
datas.append(('app/xunlei_web.js', 'app'))
datas.append((build_info_path, '.'))
datas += [(os.path.join('notices', name + '.txt'), 'notices') for name in ('common', 'windows')]
datas += [('LICENSE', '.'), ('PATCHES.md', '.')]
# AI 助手的说明书：软件准备对话文件夹时从这里复制过去（link_agent/workspace.py）
datas += [
    ('skills/link-downloader/' + name, os.path.dirname('skills/link-downloader/' + name))
    for name in ('SKILL.md', 'agents/openai.yaml')
]

# 记下自带的 yt-dlp 版本：在线更新过的内核只有比它新时才用（app/core_update.py）
import yt_dlp.version as _ytv  # noqa: E402

with open(os.path.join(work, 'ytdlp_version.txt'), 'w', encoding='utf-8') as _f:
    _f.write(_ytv.__version__)
datas.append((os.path.join(work, 'ytdlp_version.txt'), '.'))

# 记下自带的依赖库版本：在线更新内核前核对新内核的要求，对不上就不装（app/core_update.py 的 dep_conflicts）
_deps = {}
for _name in ('curl-cffi', 'websockets', 'requests', 'urllib3', 'certifi', 'brotli', 'mutagen', 'pycryptodomex'):
    try:
        _deps[_name] = _md.version(_name)
    except _md.PackageNotFoundError:
        pass
with open(os.path.join(work, 'bundled_deps.json'), 'w', encoding='utf-8') as _f:
    json.dump(_deps, _f)
datas.append((os.path.join(work, 'bundled_deps.json'), '.'))

excludes = [
    'tkinter', 'unittest', 'pydoc', 'PySide6.QtNetwork', 'PySide6.QtQml', 'PySide6.QtQuick',
    'PySide6.QtSql', 'PySide6.QtTest', 'PySide6.QtXml', 'PySide6.QtOpenGL', 'PySide6.QtPdf',
    'PySide6.QtDBus', 'PySide6.QtConcurrent', 'PySide6.QtPrintSupport',
    # 只有 AI 助手用得到的：环境里装着，别被顺手收进主程序
    'cryptography', 'typing_extensions', 'win32evtlogutil', 'win32evtlog', 'mcp', 'pydantic',
]

# 网盘解析下载引擎（Go 编写，源码在 pan/）：本轮不强制编译，存在时才打入 _internal
binaries = []
pan_engine = None
for _cand in (os.path.join(work, 'pan-engine.exe'), os.path.join(SPECPATH, 'pan', 'bin', 'pan-engine.exe')):
    if os.path.isfile(_cand):
        pan_engine = _cand
        binaries.append((pan_engine, '.'))
        break

# 识别二维码的 zxing-cpp：它的 VC 运行库放在包外的 zxing_cpp.libs，要单独带上
hiddenimports.append('zxingcpp')
datas, binaries = collect_delvewheel_libs_directory(
    'zxingcpp', libdir_name='zxing_cpp.libs', datas=datas, binaries=binaries
)

# 播放器弹幕 / 人像防挡依赖：numpy 运行库 + onnxruntime 动态库与数据
datas, binaries = collect_delvewheel_libs_directory(
    'numpy', libdir_name='numpy.libs', datas=datas, binaries=binaries
)
binaries += collect_dynamic_libs('onnxruntime')
datas += collect_data_files('onnxruntime')

a = Analysis(
    ['main.py'],
    pathex=['.'],
    hiddenimports=hiddenimports,
    datas=datas,
    binaries=binaries,
    excludes=excludes,
)

# AI 助手（MCP）：Codex、Claude Code 启动的那个入口，没有窗口，代码在 link_agent/。和软件放在一起，共用 _internal
mcp_datas = []
for _name in ('mcp', 'mcp-types', 'yt-dlp', 'yt-dlp-ejs', 'pydantic', 'jsonschema', 'opentelemetry-api'):
    mcp_datas += copy_metadata(_name)
m = Analysis(
    ['agent_main.py'],
    pathex=['.'],
    datas=mcp_datas,
    excludes=['tkinter', 'unittest', 'PySide6', 'shiboken6', 'zxingcpp', 'win32evtlogutil', 'win32evtlog'],
    hiddenimports=[
        'anyio._backends._asyncio',
        'yt_dlp_ejs.yt.solver',
        'yt_dlp.extractor.youtube.jsc._builtin.deno',
    ],
)

# api-ms-win-*.dll、ucrtbase.dll 是 Windows 10 起系统自带的运行库，不打包以避免覆盖系统文件
for part in (a, m):
    part.binaries = [
        b for b in part.binaries
        if not os.path.basename(b[0]).lower().startswith(('api-ms-win-', 'ucrtbase'))
    ]
m.datas = [d for d in m.datas if os.path.basename(d[0]) != 'direct_url.json']

if os.environ.get('LD_STRICT_NOTICES') == '1' and pan_engine:
    sys.path.insert(0, os.path.join(SPECPATH, 'tools'))
    import notices  # noqa: E402
    notices.check_analysis(a.pure + a.binaries + a.datas + m.pure + m.binaries + m.datas, pan_engine)

pyz, mcp_pyz = PYZ(a.pure), PYZ(m.pure)

exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name='DownPlay', icon='app/icon.ico',
    console=False, upx=False,
)
mcp = EXE(
    mcp_pyz, m.scripts, [], exclude_binaries=True, name='DownPlayMCP', icon='app/icon.ico',
    console=False, disable_windowed_traceback=True, upx=False,
)
coll = COLLECT(exe, mcp, a.binaries, a.datas, m.binaries, m.datas, name=APP_NAME, upx=False)

# 组装便携版 onedir 所需的 runtime（libmpv、弹幕 dll、人像模型）、ffmpeg 与 GPL 声明
out_dir = os.path.join(DISTPATH, APP_NAME)
_runtime_files = (
    'libmpv-2.dll',
    'downplay-danmaku.dll',
    'human_segmentation_pphumanseg_2023mar.onnx',
)
_runtime_dst = os.path.join(out_dir, 'runtime')
os.makedirs(_runtime_dst, exist_ok=True)
for _fname in _runtime_files:
    _src = os.path.join(SPECPATH, 'runtime', _fname)
    if not os.path.isfile(_src):
        raise FileNotFoundError(f'缺少播放器运行时文件：{_src}')
    shutil.copy2(_src, os.path.join(_runtime_dst, _fname))

# FFmpeg 用共享库版：两个程序、八个动态库和许可文本要一起带上，缺一个都跑不起来
_ffmpeg_files = (
    'ffmpeg.exe', 'ffprobe.exe',
    'avcodec-63.dll', 'avdevice-63.dll', 'avfilter-12.dll', 'avformat-63.dll',
    'avutil-61.dll', 'swresample-7.dll', 'swscale-10.dll',
    'LICENSE.txt',
)
_ffmpeg_dst = os.path.join(out_dir, 'ffmpeg')
os.makedirs(_ffmpeg_dst, exist_ok=True)
for _fname in _ffmpeg_files:
    _src = os.path.join(SPECPATH, 'ffmpeg', _fname)
    if not os.path.isfile(_src):
        raise FileNotFoundError(f'缺少 FFmpeg 文件：{_src}')
    shutil.copy2(_src, os.path.join(_ffmpeg_dst, _fname))

for _doc in ('LICENSE', 'PATCHES.md'):
    _src = os.path.join(SPECPATH, _doc)
    if os.path.isfile(_src):
        shutil.copy2(_src, os.path.join(out_dir, _doc))

# 安装版入口仅在需要打安装包时生成，且默认输出到 work/installer-entries，避免污染 dist/
if os.environ.get('LD_BUILD_INSTALLER') == '1' or 'LD_INSTALL_VERSION' in os.environ:
    installer_out = os.environ.get('LD_INSTALLER_OUT') or work
    os.makedirs(installer_out, exist_ok=True)
    for _code, _scripts, _name, _file, _quiet in (
        (pyz, a.scripts, 'InstalledEntry', 'installed-entry.exe', False),
        (mcp_pyz, m.scripts, 'InstalledMCP', 'installed-mcp.exe', True),
    ):
        installed = EXE(
            _code, _scripts, [], exclude_binaries=True, name=_name, icon='app/icon.ico',
            upx=False, console=False, contents_directory='_internal-' + APP_VERSION,
            disable_windowed_traceback=_quiet,
        )
        shutil.copyfile(installed.name, os.path.join(installer_out, _file))
