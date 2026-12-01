import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from observatory.repository import Repository
from observatory.s5 import export_s5, assert_public_metadata


class S5Publication(unittest.TestCase):
    def test_verified_publication_and_per_model_downloads(self):
        root = Path(__file__).resolve().parents[2]
        with TemporaryDirectory() as folder:
            repo = Repository(root, from_git=True, worktree_overlay=True)
            self.addCleanup(repo.close)
            result = export_s5(repo, Path(folder))
            self.assertEqual(result['cells'], 48)
            data = json.loads((Path(folder) / 's5-results.json').read_text())
            self.assertAlmostEqual(data['cells']['oab_bench_full']['haiku55-max']['score'], 92.07142857142857)
            self.assertAlmostEqual(data['cells']['magis_bench']['haiku55-max']['score'], 67.54166666666666)
            self.assertEqual(len(list((Path(folder) / 's5').glob('*.json'))), 4)

    def test_changed_source_fails_before_export(self):
        root = Path(__file__).resolve().parents[2]
        class ModifiedRepository(Repository):
            def bytes(self, path):
                raw = super().bytes(path)
                return raw + b' ' if path.endswith('/results.json') else raw
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'verified public snapshot'):
                repo = ModifiedRepository(root, from_git=True, worktree_overlay=True)
                self.addCleanup(repo.close)
                export_s5(repo, Path(folder))
            self.assertFalse((Path(folder) / 's5-results.json').exists())

    def test_internal_tracking_metadata_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Internal tracking metadata'):
            assert_public_metadata({'revision': {'artifact': 'private-run-location'}})
