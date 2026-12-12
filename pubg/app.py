from copy import deepcopy
import logging
import math
from pathlib import Path
import platform
import tkinter as tk
from tkinter import messagebox

from pynput import keyboard

from .config import config_path, invalid_fields, load_config, save_config
from .desktop import start_tray
from .overlay import CircleOverlay
from .hotkeys import ESC_KEY, listen
from .settings import SettingsWindow
from .window import configure, set_click_through

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class OverlayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Map Overlay")

        self.config_file = config_path()
        self.config = load_config(self.config_file)

        configure(root, ASSETS / "icon.ico")

        # Get screen dimensions
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        self.root.geometry(f"{self.screen_width}x{self.screen_height}+0+0")

        self.circle = CircleOverlay(ASSETS / "overlay_circle.png")

        # Settings
        self.is_visible = True

        self.canvas = tk.Canvas(self.root, width=self.screen_width, height=self.screen_height,
                                bg='systemTransparent' if platform.system() == 'Darwin' else 'black',
                                highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.image_item = None
        self.update_image()

        self.init_measurement()

        # Initial hotkey setup
        self.listener = None
        self.setup_hotkeys()

        # System Tray (Windows Only)
        if platform.system() == "Windows":
            self.icon = start_tray(ASSETS, root, self.open_settings_window, self.quit_app)

        logging.info("Overlay started")

    def hotkey_actions(self, values):
        actions = {}
        for name, default, action in [
            ("toggle_visibility", "<f8>", (self.toggle_visibility,)),
            ("open_settings", "<f12>", (self.open_settings_window,)),
            ("measure_distance", "<alt>+<f9>", (self.start_measurement, True)),
            ("remeasure", "<f9>", (self.start_measurement, False)),
        ]:
            keys = frozenset(keyboard.HotKey.parse(values.get(name, default)))
            if not keys or keys in actions or ESC_KEY in keys:
                raise ValueError("단축키가 중복되거나 Esc가 포함되어 있습니다.")
            actions[keys] = action
        return actions

    def setup_hotkeys(self):
        try:
            actions = self.hotkey_actions(dict(self.config["Hotkeys"]) if "Hotkeys" in self.config else {})
        except ValueError as error:
            messagebox.showwarning("단축키", f"{error} 기본 단축키를 사용합니다.")
            actions = self.hotkey_actions({})

        old = self.listener
        self.listener = listen(self.root, actions, self.finish_measurement)
        if old:
            old.stop()

    def update_image(self):
        if self.image_item:
            self.canvas.delete(self.image_item)
            self.image_item = None
        if self.is_visible:
            self.image_item = self.circle.draw(
                self.canvas, self.config["Settings"], self.screen_width, self.screen_height
            )

    def toggle_visibility(self):
        self.finish_measurement()
        self.is_visible = not self.is_visible
        if self.is_visible:
            self.root.deiconify()
            set_click_through(self.root)
            self.update_image()
        else:
            self.root.withdraw()


    def quit_app(self):
        self.finish_measurement()
        for service in (getattr(self, "icon", None), self.listener):
            if service:
                try:
                    service.stop()
                except Exception:
                    logging.exception("Failed to stop %s", type(service).__name__)
        self.root.destroy()

    def init_measurement(self):
        self.phase = None
        self.points = []
        self.exit_timer = None
        self.input_window = None

    def pixels_per_km(self):
        try:
            scale = self.config.getfloat("Calibration", "pixels_per_km", fallback=0.0)
        except ValueError:
            return 0.0
        return scale if math.isfinite(scale) and scale > 0 else 0.0

    def prompt(self, text):
        self.canvas.delete("prompt")
        self.canvas.create_text(self.screen_width // 2, 50, text=text + "   ·   Esc 취소",
                                fill="white", font=("Segoe UI", 16, "bold"), tags="prompt")

    def start_measurement(self, calibrate, standalone=False):
        self.finish_measurement()
        if hasattr(self, "settings_window") and self.settings_window.winfo_exists():
            if not standalone:
                return
            self.settings_window.destroy()
        self.root.deiconify()
        self.canvas.delete("all")
        self.image_item = None
        self.phase = "calibrate" if calibrate else "measure"
        self.standalone = standalone
        if not calibrate and not self.pixels_per_km():
            self.phase = "result"
            self.prompt("기준선 미설정 · 먼저 1km 기준선을 설정하세요")
            self.exit_timer = self.root.after(3000, self.finish_measurement)
            return
        self.prompt("1km 격자 시작점 선택" if calibrate else "측정 시작점 선택")

        # Color-keyed pixels pass clicks through on Windows. Capture only inside the overlay.
        window = tk.Toplevel(self.root)
        self.input_window = window
        window.overrideredirect(True)
        window.configure(bg="black", cursor="crosshair")
        window.attributes("-alpha", 0.03)
        window.attributes("-topmost", True)
        window.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
        window.bind("<Button-1>", lambda event: self.select_point((event.x, event.y)))
        window.lift()

    def select_point(self, point):
        if self.phase not in ("calibrate", "measure"):
            return
        calibrating = self.phase == "calibrate"
        x, y = point
        if calibrating and self.points == [point]:
            self.prompt("시작점과 다른 1km 끝점 선택")
            return
        self.points.append(point)
        self.canvas.create_oval(x-5, y-5, x+5, y+5, fill="#FF3250", outline="white")
        if len(self.points) == 1:
            self.prompt("1km 격자 끝점 선택" if calibrating else "측정 끝점 선택")
            return

        start = self.points[0]
        pixels = math.dist(start, point)
        if calibrating:
            if not self.config.has_section("Calibration"):
                self.config.add_section("Calibration")
            previous = self.pixels_per_km()
            self.config.set("Calibration", "pixels_per_km", str(pixels))
            try:
                self.save_config_file()
            except OSError as error:
                self.config.set("Calibration", "pixels_per_km", str(previous))
                self.finish_measurement()
                messagebox.showerror("기준선 저장 실패", str(error))
                return
            self.canvas.delete("all")
            self.points.clear()
            if self.standalone:
                self.finish_measurement()
                return
            self.phase = "measure"
            self.prompt("기준선 설정 완료 · 측정 시작점 선택")
            return

        self.phase = "result"
        self.input_window.destroy()
        self.input_window = None
        self.canvas.delete("prompt")
        self.canvas.create_line(*start, x, y, fill="#FF3250", width=3)
        meters = pixels * 1000 / self.pixels_per_km()
        self.canvas.create_text((start[0]+x)/2, (start[1]+y)/2-20, text=f"{meters:.0f}m",
                                fill="#FF3250", font=("Arial", 20, "bold"))
        self.exit_timer = self.root.after(3000, self.finish_measurement)

    def finish_measurement(self):
        if self.phase is None:
            return
        if self.exit_timer is not None:
            self.root.after_cancel(self.exit_timer)
        if self.input_window:
            self.input_window.destroy()
        self.init_measurement()
        self.canvas.delete("all")
        if not self.is_visible:
            self.root.withdraw()
        self.update_image()

    def open_settings_window(self):
        self.finish_measurement()
        if hasattr(self, 'settings_window') and self.settings_window.winfo_exists():
            self.settings_window.lift()
            return

        self.settings_window = SettingsWindow(
            self.root, self.config, self.pixels_per_km(), self.start_measurement, self.save_settings
        )

    def save_settings(self, window):
        try:
            settings, hotkeys = window.values()
            self.hotkey_actions(hotkeys)
            invalid = list(invalid_fields(settings))
            if invalid:
                raise ValueError("설정값을 확인하세요. " + ", ".join(invalid))
            candidate = deepcopy(self.config)
            candidate["Settings"].update(settings)
            candidate["Hotkeys"].update(hotkeys)
            save_config(self.config_file, candidate)
        except (ValueError, tk.TclError, OSError) as error:
            messagebox.showerror("설정 저장 실패", str(error), parent=window)
            return

        changed = candidate["Hotkeys"] != self.config["Hotkeys"]
        self.config = candidate
        self.update_image()
        if changed:
            self.setup_hotkeys()

    def save_config_file(self):
        save_config(self.config_file, self.config)
