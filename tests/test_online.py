"""Tests for how the program connects to web sites. Nothing here goes online."""
import io
import os
import ssl
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import online
import updates


class OnlineTest(unittest.TestCase):
    def look(self, system, certifi):
        with mock.patch("online.sys", types.SimpleNamespace(platform=system)), mock.patch.dict(sys.modules, certifi=certifi):
            with mock.patch.object(ssl.SSLContext, "load_verify_locations") as added:
                found = online.context()
        self.assertEqual(found.verify_mode, ssl.CERT_REQUIRED)      # always checks the site
        self.assertTrue(found.check_hostname)
        return [c[0] for c in added.call_args_list if c[0]]

    def test_windows_brings_its_own_certificates(self):
        # A new Windows PC lacks many of them, and Python only sees the ones already there.
        ours = types.SimpleNamespace(where=lambda: "ours.pem")
        self.assertIn(("ours.pem",), self.look("win32", ours))
        self.assertNotIn(("ours.pem",), self.look("linux", ours))

    def test_still_works_without_them(self):
        self.look("win32", None)

    def test_everything_online_uses_it(self):
        def reply(data):
            r = mock.MagicMock()
            r.__enter__.return_value.read.return_value = data
            return r
        with mock.patch("online.context", return_value="checked"), \
                mock.patch("urllib.request.urlopen", return_value=reply(b'{"tag_name": "v9.1"}')) as opened:
            self.assertEqual(updates.fetch_latest(), "9.1")
            self.assertEqual(opened.call_args[1]["context"], "checked")


if __name__ == "__main__":
    unittest.main()
