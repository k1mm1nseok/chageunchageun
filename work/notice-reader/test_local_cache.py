"""No cloud reads and no generation in these lookup tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, mock
import os
import json
import server


class LocalCacheTests(TestCase):
    def setUp(self):
        base = TemporaryDirectory()
        self.addCleanup(base.cleanup)
        self.root = Path(base.name)
        patch = mock.patch.object(server, 'ARCHIVE', self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def entry(self, number, **override):
        folder = self.root / f'notice-{number}'
        folder.mkdir()
        info = dict(pdf_sha256='wanted', model=server.MODEL,
                    pipeline_version=server.WEB_VERSION, cache_signature=server.CACHE_SIGNATURE)
        info.update(override)
        meta = folder / 'input.json'
        meta.write_text(json.dumps(info))
        os.utime(meta, (number, number))
        return folder

    def test_cloud_manifest_not_read(self):
        good = self.entry(1)
        bad = self.entry(2)
        original = Path.lstat
        read = Path.read_text
        def probe(path):
            if path == bad / 'input.json':
                return SimpleNamespace(st_mode=0o100600, st_flags=0x40008060)
            return original(path)
        def guard(path):
            self.assertNotEqual(path.parent, bad)
            return read(path)
        with mock.patch.object(Path, 'lstat', probe), mock.patch.object(Path, 'read_text', guard):
            self.assertEqual([p for p, _ in server.cached_matches('wanted')], [good])
            self.assertEqual(list(server.cached_matches('another')), [])

    def test_only_complete_local_candidates(self):
        good = self.entry(1)
        bad = self.entry(2)
        review = bad / 'editorial-review.json'
        review.touch()
        original = Path.lstat
        def probe(path):
            if path == review:
                return SimpleNamespace(st_mode=0o100600, st_flags=0x40000000)
            return original(path)
        with mock.patch.object(Path, 'lstat', probe):
            self.assertEqual([p for p, _ in server.cached_matches('wanted')], [good])

    def test_digest_model_version_and_signature_still_required(self):
        good = self.entry(1)
        self.entry(2, pdf_sha256='other')
        self.entry(3, model='wrong')
        self.entry(4, pipeline_version='old')
        self.entry(5, cache_signature='unknown')
        (self.entry(6) / 'input.json').write_text('[]')
        (self.entry(7) / 'input.json').write_text('unreadable')
        self.assertEqual([p for p, _ in server.cached_matches('wanted')], [good])

    def test_newest_hit_never_opens_older_files(self):
        self.entry(1)
        newest = self.entry(2)
        read = Path.read_text
        calls = []
        def track(path):
            calls.append(path)
            return read(path)
        with mock.patch.object(Path, 'read_text', track):
            self.assertEqual(next(server.cached_matches('wanted'))[0], newest)
        self.assertEqual(calls, [newest/'input.json'])
