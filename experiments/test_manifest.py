"""Regression coverage for metadata writing, without loading neural networks."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from .common import read_json,write_json
from .run import build_manifest

class ManifestTests(unittest.TestCase):
    def test_manifest_roundtrip(self):
        engine=SimpleNamespace(checkpoints={'model':'test-checksum'},load_seconds=1.25,
            torch=SimpleNamespace(__version__='test-version'),device='cpu')
        settings={'scenarios':{'base_0':[]},'refs':3}
        with patch('experiments.run.platform.platform',return_value='test-platform') as platform_call:
            manifest=build_manifest(settings,'test-fingerprint',engine,{'limitation':'test limitation'})
        platform_call.assert_called_once_with()
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'manifest.json'
            write_json(path,manifest)
            saved=read_json(path)
        self.assertEqual(saved,manifest)
        self.assertEqual(saved['platform'],'test-platform')
        self.assertEqual(saved['settings'],settings)
        self.assertEqual(saved['protocol_warning'],'test limitation')
        self.assertEqual(saved['checkpoints'],engine.checkpoints)

    def test_serialization_does_not_silently_accept_functions(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(TypeError):
                write_json(Path(td)/'bad.json',{'platform':lambda: 'invalid'})

if __name__=='__main__':unittest.main()
