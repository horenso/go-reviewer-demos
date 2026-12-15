from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import engine_setup as setup


@patch("engine_setup.platform.machine", return_value="x86_64")
class SetupTests(unittest.TestCase):
    def test_bad_digest_discards_staging_files(self, machine):
        with TemporaryDirectory() as tmp, patch("engine_setup.urlopen", return_value=BytesIO(b"bad")):
            cache = Path(tmp)
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                setup.ensure_engine(cache)
            self.assertEqual(list(cache.iterdir()), [])

    def test_cached_install_works_offline(self, machine):
        with TemporaryDirectory() as tmp, patch("engine_setup.urlopen") as network:
            cache = Path(tmp)
            expected = setup.paths(cache / setup.CACHE_KEY)
            for path in expected:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            self.assertEqual(setup.ensure_engine(cache), list(map(str, expected)))
            network.assert_not_called()
