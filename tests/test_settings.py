from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from pubg.app import OverlayApp, ASSETS
from pubg.config import load_config
from pubg.desktop import start_tray


class SettingsTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = app = OverlayApp.__new__(OverlayApp)
        app.config_file = Path(temp.name) / "config.ini"
        app.config = load_config(app.config_file)
        app.update_image = Mock()
        app.setup_hotkeys = Mock()
        self.window = Mock()
        self.values = dict(app.config["Settings"])
        self.window.values.return_value = self.values, dict(app.config["Hotkeys"])

    def test_save_without_restarting_listener(self):
        self.values["offset_y"] = "28"
        self.app.save_settings(self.window)
        self.assertEqual(load_config(self.app.config_file).getint("Settings", "offset_y"), 28)
        self.app.update_image.assert_called_once()
        self.app.setup_hotkeys.assert_not_called()

    @patch("pubg.app.messagebox.showerror")
    def test_invalid_scale_keeps_previous_settings(self, showerror):
        before = self.app.config_file.read_bytes()
        for scale in ["0", "nan", "inf", "99999", "bad"]:
            self.values["scale_factor"] = scale
            self.app.save_settings(self.window)
        self.assertEqual(showerror.call_count, 5)
        self.assertEqual(before, self.app.config_file.read_bytes())
        self.app.update_image.assert_not_called()

    @patch("pubg.desktop.threading.Thread")
    @patch("pubg.desktop.pystray.Icon")
    def test_tray_shutdown(self, icon, thread):
        app = self.app
        app.phase = None
        app.root = Mock()
        app.listener = Mock()
        app.icon = start_tray(ASSETS, app.root, Mock(), Mock())
        self.addCleanup(icon.call_args.args[1].close)
        thread.return_value.start.assert_called_once()
        app.quit_app()
        app.icon.stop.assert_called_once()
        app.listener.stop.assert_called_once()
        app.root.destroy.assert_called_once()
