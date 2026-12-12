from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pubg.config import load_config, save_config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "settings" / "config.ini"

    def test_round_trip(self):
        config = load_config(self.path)
        self.assertEqual(config["Settings"]["mode"], "QHD")
        config["Settings"]["offset_x"] = "-17"
        save_config(self.path, config)
        self.assertEqual(load_config(self.path).getint("Settings", "offset_x"), -17)

    def test_partial_config_preserves_user_values(self):
        self.path.parent.mkdir()
        self.path.write_text("[Settings]\nversion=1.1\nmode=FHD\n")
        config = load_config(self.path)
        self.assertEqual(config["Settings"]["mode"], "FHD")
        self.assertEqual(config["Hotkeys"]["toggle_visibility"], "<f8>")

    def test_failed_replace_preserves_original(self):
        config = load_config(self.path)
        before = self.path.read_bytes()
        config["Settings"]["mode"] = "FHD"
        with patch("pubg.config.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                save_config(self.path, config)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_repair_and_migrate(self):
        self.path.parent.mkdir()
        raw = "[Settings]\nversion=1.0\nmode=FHD\nscale_factor=nan\noffset_x=no\n[Custom]\nx=yes\n"
        self.path.write_text(raw)
        config = load_config(self.path)
        self.assertEqual(config["Settings"]["mode"], "FHD")
        self.assertEqual(config["Settings"]["version"], "1.2")
        self.assertEqual(config.getfloat("Settings", "scale_factor"), 1)
        self.assertEqual(config.getint("Settings", "offset_x"), 0)
        self.assertEqual(config["Custom"]["x"], "yes")
        self.assertEqual(next(self.path.parent.glob("*.bak")).read_text(), raw)

    def test_corrupt_files_have_distinct_backups(self):
        self.path.parent.mkdir()
        for raw in [b"bad INI", b"[Settings\n"]:
            self.path.write_bytes(raw)
            self.assertEqual(load_config(self.path)["Settings"]["mode"], "QHD")
        self.assertEqual(len(list(self.path.parent.glob("*.bak"))), 2)

    def test_future_version_does_not_get_overwritten(self):
        self.path.parent.mkdir()
        self.path.write_text("[Settings]\nversion=99.0\n")
        with self.assertRaises(ValueError):
            load_config(self.path)
        self.assertIn("99.0", self.path.read_text())

    def test_released_12_loads_without_rewriting(self):
        self.path.parent.mkdir()
        raw = b"[Settings]\r\nversion=1.2\r\nmode=FHD\r\n[Hotkeys]\r\nextra_key=x\r\n"
        self.path.write_bytes(raw)
        config = load_config(self.path)
        self.assertEqual(config["Settings"]["mode"], "FHD")
        self.assertEqual(config["Settings"]["version"], "1.2")
        self.assertEqual(self.path.read_bytes(), raw)
        save_config(self.path, config)
        self.assertEqual(load_config(self.path)["Hotkeys"]["extra_key"], "x")
