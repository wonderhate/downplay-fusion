"""DownPlay P0/P1 regression tests (offline, fast)."""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config, core, fastdl, fastfd, pan
from app.core import extractors_api


class _EmptyResp:
    status = 200
    headers = {'Content-Length': '0'}

    def read(self, _n=-1):
        return b''

    def close(self):
        pass


class ZeroByteTest(unittest.TestCase):
    def test_fastdl_single_rejects_empty_200(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, 'video.mp4')
            dl = fastdl.FastDownloader(
                ['https://example.invalid/v.mp4'], {}, dest,
                lambda _u, _h: _EmptyResp(), media=True,
            )
            with self.assertRaisesRegex(fastdl.DownloadFailed, '空文件'):
                dl._single()
            self.assertFalse(os.path.exists(dest))

    def test_fastfd_plain_rejects_empty_media(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, 'video.mp4')
            cls = fastfd.fd_class()
            with core.new_ydl({'quiet': True, 'cachedir': False}) as ydl:
                fd = cls(ydl, {'quiet': True})
                def write_empty(_self, filename, _info):
                    Path(filename).write_bytes(b'')
                    return True
                with mock.patch('yt_dlp.downloader.http.HttpFD.real_download', write_empty):
                    with self.assertRaisesRegex(fastdl.DownloadFailed, '空文件'):
                        fd._plain(dest, {'format_id': 'best'})
            self.assertFalse(os.path.exists(dest))

    def test_manager_finish_rejects_zero_byte_file(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d, 'empty.mp4')
            dest.write_bytes(b'')
            task = SimpleNamespace(
                filepath=str(dest), burned_path='',
                option=SimpleNamespace(kind='video'),
                attachments={}, files=None,
                progress=0, speed=0, eta=None, stage='',
            )
            mgr = core.DownloadManager(lambda: config.Settings(), lambda _t: None, lambda _l, _m: None)
            with self.assertRaisesRegex(fastdl.DownloadFailed, '0 字节'):
                mgr._finish(task)
            self.assertFalse(dest.exists())


class PanSilentDegradeTest(unittest.TestCase):
    def test_missing_engine_emits_unavailable_not_failed(self):
        eng = pan.Engine()
        failed, unavailable = [], []
        eng.failed.connect(failed.append)
        eng.unavailable.connect(unavailable.append)
        with mock.patch.object(pan, 'engine_path', return_value=r'Z:\nonexistent\pan-engine.exe'):
            eng.start(tempfile.gettempdir())
        self.assertTrue(eng.missing)
        self.assertEqual(failed, [])
        self.assertEqual(len(unavailable), 1)


class FxTwitterProxyTest(unittest.TestCase):
    def test_socks_proxy_and_null_author(self):
        payload = {
            'code': 200,
            'tweet': {
                'id': '123',
                'text': 'demo',
                'author': None,
                'media': {'videos': [{'variants': [
                    {'content_type': 'video/mp4', 'url': 'https://video.twimg.com/vid/640x360/a.mp4', 'bitrate': 500000}
                ]}]},
            },
        }
        fake_resp = mock.MagicMock()
        fake_resp.status_code = 200
        fake_resp.headers = {'Content-Type': 'application/json; charset=utf-8'}
        fake_resp.iter_content.return_value = [json.dumps(payload).encode()]
        fake_resp.__enter__.return_value = fake_resp
        fake_session = mock.MagicMock()
        fake_session.get.return_value = fake_resp
        fake_session.__enter__.return_value = fake_session
        with mock.patch('requests.Session', return_value=fake_session):
            got = extractors_api._fx_media('123', 'https://x.com/a/status/123', proxy='socks5://127.0.0.1:1080')
        self.assertEqual(fake_session.proxies, {'http': 'socks5://127.0.0.1:1080', 'https': 'socks5://127.0.0.1:1080'})
        self.assertFalse(fake_session.trust_env)
        self.assertIsNotNone(got)
        self.assertEqual(got['formats'][0]['height'], 360)


class PreviewGuardTest(unittest.TestCase):
    def test_bad_files_skip_mpv(self):
        from app.player import queue_view
        with tempfile.TemporaryDirectory() as d:
            empty = Path(d, 'empty.mp4')
            empty.write_bytes(b'')
            text = Path(d, 'text.mp4')
            text.write_bytes(b'<html>not a video</html>' * 10)
            with mock.patch.object(queue_view, 'Mpv') as mpv_cls:
                self.assertTrue(queue_view.loadPreview(empty).image.isNull())
                self.assertTrue(queue_view.loadPreview(text).image.isNull())
                mpv_cls.assert_not_called()


class UpdateCleanTest(unittest.TestCase):
    def test_clean_downloads_matches_downplay(self):
        from app import update_ui
        with tempfile.TemporaryDirectory() as d:
            old_exe = Path(d, 'DownPlay-1.0.0-windows-setup.exe')
            old_part = Path(d, 'DownPlay-9.9.9-windows-setup.exe.part')
            keep_exe = Path(d, 'DownPlay-9.9.9-windows-setup.exe')
            for p in (old_exe, old_part, keep_exe):
                p.write_bytes(b'x')
            with mock.patch.object(update_ui, 'UPDATE_DIR', d):
                update_ui.clean_downloads()
            self.assertFalse(old_exe.exists())
            self.assertFalse(old_part.exists())
            self.assertTrue(keep_exe.exists())


if __name__ == '__main__':
    unittest.main(verbosity=1)
