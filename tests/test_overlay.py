import configparser
from unittest import TestCase
from unittest.mock import Mock, patch

from pubg.app import ASSETS
from pubg.overlay import CircleOverlay


class OverlayTests(TestCase):
    @patch("pubg.overlay.ImageTk.PhotoImage")
    def test_resolution_and_cache(self, photo):
        circle = CircleOverlay(ASSETS / "overlay_circle.png")
        self.addCleanup(circle.image.close)
        canvas = Mock()
        config = configparser.ConfigParser()
        config["Settings"] = {"mode": "QHD", "offset_x": "15"}
        settings = config["Settings"]
        circle.draw(canvas, settings, 2560, 1440)
        self.assertEqual(photo.call_args.args[0].size, (1440, 1440))
        canvas.create_image.assert_called_once_with(1295, 720, image=photo.return_value)
        settings["offset_x"] = "0"
        circle.draw(canvas, settings, 2560, 1440)
        photo.assert_called_once()
        settings["mode"] = "FHD"
        circle.draw(canvas, settings, 1920, 1080)
        self.assertEqual(photo.call_args.args[0].size, (1080, 1080))
