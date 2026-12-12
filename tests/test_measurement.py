import configparser
import unittest
from unittest.mock import Mock, patch

from pubg.app import OverlayApp, keyboard


canonical = keyboard.Listener.canonical


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        app = self.app = OverlayApp.__new__(OverlayApp)
        app.root = Mock()
        app.screen_width, app.screen_height = 1920, 1080
        app.canvas = Mock()
        app.config = configparser.ConfigParser()
        app.config["Calibration"] = {"pixels_per_km": "200"}
        app.is_visible = False
        app.image_item = None
        app.listener = None
        app.update_image = Mock()
        app.save_config_file = Mock()
        app.init_measurement()
        window = patch("pubg.app.tk.Toplevel")
        self.window = window.start()
        self.addCleanup(window.stop)

    def test_four_clicks(self):
        app = self.app
        app.start_measurement(True)
        for point in [(0, 0), (100, 0), (0, 0), (30, 40)]:
            app.select_point(point)
        app.save_config_file.assert_called_once()
        self.assertEqual(app.phase, "result")
        self.assertEqual(app.canvas.create_text.call_args.kwargs["text"], "500m")
        self.assertEqual(app.root.after.call_args.args[0], 3000)
        app.finish_measurement()
        app.root.after_cancel.assert_called_once()
        app.root.withdraw.assert_called_once()

    def test_reuse_and_cancel(self):
        app = self.app
        app.start_measurement(False)
        app.select_point((0, 0))
        app.select_point((60, 80))
        self.assertEqual(app.canvas.create_text.call_args.kwargs["text"], "500m")
        app.finish_measurement()
        app.start_measurement(True)
        app.select_point((5, 5))
        app.select_point((5, 5))
        app.finish_measurement()
        app.save_config_file.assert_not_called()
        self.assertEqual(app.pixels_per_km(), 200)

    def test_standalone_and_cancel(self):
        app = self.app
        app.start_measurement(True, standalone=True)
        app.select_point((0, 0))
        app.select_point((0, 150))
        self.assertIsNone(app.phase)
        self.assertEqual(app.pixels_per_km(), 150)
        self.window.return_value.destroy.assert_called_once()

    def test_shortcut_conflicts(self):
        for key in ("<esc>", "<alt>+<f9>"):
            with self.assertRaises(ValueError):
                self.app.hotkey_actions({"remeasure": key})

    def test_invalid_scale(self):
        for value in ["0", "nan", "inf", "bad"]:
            self.app.config["Calibration"]["pixels_per_km"] = value
            self.app.start_measurement(False)
            self.assertNotEqual(self.app.phase, "measure")
            self.app.finish_measurement()

    @patch("pubg.app.keyboard.Listener")
    def test_shortcuts(self, listener):
        app = self.app
        app.setup_hotkeys()
        listener.return_value.canonical.side_effect = lambda key: canonical(listener.return_value, key)
        press = listener.call_args.kwargs["on_press"]
        release = listener.call_args.kwargs["on_release"]
        press(keyboard.Key.alt)
        press(keyboard.Key.f9)
        press(keyboard.Key.f9)
        app.root.after.assert_called_once_with(0, app.start_measurement, True)
        release(keyboard.Key.f9)
        release(keyboard.Key.alt)
        press(keyboard.Key.f9)
        app.root.after.assert_called_with(0, app.start_measurement, False)
        press(keyboard.Key.esc)
        app.root.after.assert_called_with(0, app.finish_measurement)
