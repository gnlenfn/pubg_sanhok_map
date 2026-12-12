import platform
import tkinter as tk
from tkinter import ttk


class SettingsWindow(tk.Toplevel):
    def __init__(self, root, config, pixels_per_km, start_measurement, on_save):
        super().__init__(root)
        self.title("Settings")
        self.geometry("450x600")
        self.attributes("-topmost", True)
        self.configure(bg="#2b2b2b") # Dark Background

        # --- Style Configuration ---
        style = ttk.Style(self)
        style.theme_use('clam')

        # Colors
        BG_COLOR = "#2b2b2b"
        FG_COLOR = "#ffffff"
        ACCENT_COLOR = "#0078d4"
        ENTRY_BG = "#3a3a3a"

        style.configure("TFrame", background=BG_COLOR)
        style.configure("TLabel", background=BG_COLOR, foreground=FG_COLOR, font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("TLabelframe", background=BG_COLOR, bordercolor="#444444")
        style.configure("TLabelframe.Label", background=BG_COLOR, foreground=FG_COLOR, font=("Segoe UI", 10, "bold"))
        style.configure("TRadiobutton", background=BG_COLOR, foreground=FG_COLOR, indicatorcolor=BG_COLOR, selectcolor=ACCENT_COLOR, font=("Segoe UI", 10))
        style.map("TRadiobutton", indicatorcolor=[("selected", ACCENT_COLOR)])
        style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=FG_COLOR, insertcolor=FG_COLOR, borderwidth=0)
        style.configure("TButton", background="#444444", foreground=FG_COLOR, borderwidth=0, focuscolor=BG_COLOR, font=("Segoe UI", 10))
        style.map("TButton", background=[("active", "#555555")])
        style.configure("Accent.TButton", background=ACCENT_COLOR, foreground=FG_COLOR)
        style.map("Accent.TButton", background=[("active", "#006cc1")])
        style.configure("TNotebook", background=BG_COLOR, borderwidth=0)
        style.configure("TNotebook.Tab", background="#444444", foreground=FG_COLOR, padding=[10, 5])
        style.map("TNotebook.Tab", background=[("selected", ACCENT_COLOR)])

        # --- Main Container ---
        main_frame = ttk.Frame(self, style="TFrame")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        ttk.Label(main_frame, text="Settings", style="Header.TLabel").pack(anchor="w", pady=(0, 20))

        # --- Tabbed Interface ---
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill="both", expand=True)

        # === Tab 1: 사녹 (Sanhok - Existing Settings) ===
        sanhok_tab = ttk.Frame(notebook, style="TFrame")
        notebook.add(sanhok_tab, text="사녹")

        # Mode
        mode_frame = ttk.LabelFrame(sanhok_tab, text="Resolution Mode", padding=10)
        mode_frame.pack(fill="x", pady=10, padx=10)

        self.var_mode = tk.StringVar(value=config["Settings"]["mode"])
        ttk.Radiobutton(mode_frame, text="QHD (1440p)", variable=self.var_mode, value="QHD").pack(side="left", padx=10)
        ttk.Radiobutton(mode_frame, text="FHD (1080p)", variable=self.var_mode, value="FHD").pack(side="left", padx=10)

        # Calibration
        calib_frame = ttk.LabelFrame(sanhok_tab, text="Calibration", padding=10)
        calib_frame.pack(fill="x", pady=10, padx=10)

        defaults = {"scale_factor": 1.0, "offset_x": 0, "offset_y": 0}
        for label, var_name, conf_key, is_float in [
            ("Scale Factor", "var_scale", "scale_factor", True),
            ("Offset X", "var_off_x", "offset_x", False),
            ("Offset Y", "var_off_y", "offset_y", False)
        ]:
            frame = ttk.Frame(calib_frame, style="TFrame")
            frame.pack(fill="x", pady=5)
            ttk.Label(frame, text=label).pack(side="left")

            fb = defaults[conf_key]
            if is_float:
                val = config.getfloat("Settings", conf_key, fallback=fb)
            else:
                val = config.getint("Settings", conf_key, fallback=fb)

            if not hasattr(self, var_name):
                 setattr(self, var_name, tk.DoubleVar(value=val) if is_float else tk.IntVar(value=val))

            ttk.Entry(frame, textvariable=getattr(self, var_name), width=10).pack(side="right")

        # Hotkeys
        hk_frame = ttk.LabelFrame(sanhok_tab, text="Hotkeys", padding=10)
        hk_frame.pack(fill="x", pady=10, padx=10)

        self.entries = {}
        for name, label in [("toggle_visibility", "Toggle On/Off"),
                            ("open_settings", "Open Settings")]:

            f = ttk.Frame(hk_frame, style="TFrame")
            f.pack(fill="x", pady=5)
            ttk.Label(f, text=label).pack(side="left")

            current_key = config.get("Hotkeys", name)
            entry = ttk.Entry(f, width=15)
            entry.insert(0, current_key)
            entry.pack(side="right")

            entry.bind("<FocusIn>", lambda event, e=entry: e.selection_range(0, tk.END))
            entry.bind("<KeyPress>", lambda event, e=entry: self.capture_key(event, e))
            entry.bind("<KeyRelease>", lambda event: "break")

            self.entries[name] = entry

        # === Tab 2: 거리 측정 (Distance Measurement) ===
        distance_tab = ttk.Frame(notebook, style="TFrame")
        notebook.add(distance_tab, text="거리 측정")

        # Calibration Status
        calib_status_frame = ttk.LabelFrame(distance_tab, text="1km 기준선 설정", padding=10)
        calib_status_frame.pack(fill="x", pady=10, padx=10)

        pixels_per_km = pixels_per_km
        status_text = "설정됨" if pixels_per_km > 0 else "미설정"
        self.calib_status_label = ttk.Label(calib_status_frame, text=f"상태: {status_text}")
        self.calib_status_label.pack(anchor="w", pady=5)

        if pixels_per_km > 0:
            ttk.Label(calib_status_frame, text=f"1km = {pixels_per_km:.2f} pixels").pack(anchor="w", pady=5)

        ttk.Button(calib_status_frame, text="1km 기준선 설정",
                   command=lambda: start_measurement(True, standalone=True), style="Accent.TButton").pack(fill="x", pady=10)

        # Measurement Hotkey
        measure_hk_frame = ttk.LabelFrame(distance_tab, text="측정 모드 단축키", padding=10)
        measure_hk_frame.pack(fill="x", pady=10, padx=10)

        for name, label, default in [
            ("measure_distance", "기준선 설정 후 측정", "<alt>+<f9>"),
            ("remeasure", "기존 기준선으로 재측정", "<f9>"),
        ]:
            row = ttk.Frame(measure_hk_frame)
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=label).pack(side="left")
            entry = ttk.Entry(row, width=18)
            entry.insert(0, config.get("Hotkeys", name, fallback=default))
            entry.pack(side="right")
            entry.bind("<KeyPress>", lambda event, e=entry: self.capture_key(event, e))
            entry.bind("<KeyRelease>", lambda event: "break")
            self.entries[name] = entry

        # Instructions
        info_frame = ttk.LabelFrame(distance_tab, text="사용 방법", padding=10)
        info_frame.pack(fill="x", pady=10, padx=10)

        instructions = [
            "배율 변경 후 격자 한 칸의 양 끝을 클릭합니다.",
            "이어서 측정할 두 지점을 클릭합니다.",
            "같은 배율에서는 재측정 단축키를 사용하세요.",
            "Esc로 취소할 수 있습니다."
        ]
        for instruction in instructions:
            ttk.Label(info_frame, text=instruction, font=("Segoe UI", 9)).pack(anchor="w", pady=2)

        # Buttons (Bottom)
        btn_frame = ttk.Frame(main_frame, style="TFrame")
        btn_frame.pack(side="bottom", fill="x", pady=(20, 0))

        save_btn = ttk.Button(btn_frame, text="Save", command=lambda: on_save(self), style="Accent.TButton")
        save_btn.pack(side="left", expand=True, fill="x", padx=(0, 5), ipady=5)

        close_btn = ttk.Button(btn_frame, text="Close", command=self.destroy, style="TButton")
        close_btn.pack(side="left", expand=True, fill="x", padx=(5, 0), ipady=5)

    def capture_key(self, event, entry_widget):
        # Ignore modifier keys by themselves
        if event.keysym.lower() in ["control_l", "control_r", "alt_l", "alt_r", "shift_l", "shift_r", "caps_lock"]:
            return "break"

        parts = []

        # Check modifiers
        # State bitmasks can vary, but generally:
        # Shift: 0x0001
        # Control: 0x0004
        # Alt: 0x0008 or 0x20000 depending on OS/Key

        state = event.state

        # Helper to detect modifiers robustly
        # Windows: Alt=0x20000, Ctrl=0x0004, Shift=0x0001

        is_ctrl = (state & 0x0004) != 0
        is_shift = (state & 0x0001) != 0

        # Strict Alt check for Windows (0x20000)
        if platform.system() == "Windows":
            is_alt = (state & 0x20000) != 0
        else:
            # Fallback for Mac/Linux
            is_alt = (state & 0x0008) != 0 or (state & 0x0010) != 0

        if is_ctrl: parts.append("<ctrl>")
        if is_alt: parts.append("<alt>")
        if is_shift: parts.append("<shift>")

        key = event.keysym.lower()

        # Format the main key
        if "f" in key and len(key) > 1 and key[1:].isdigit():
             formatted_key = f"<{key}>"
        elif key == "escape":
             formatted_key = "<esc>"
        else:
             formatted_key = key

        parts.append(formatted_key)

        final_hotkey = "+".join(parts)

        entry_widget.delete(0, tk.END)
        entry_widget.insert(0, final_hotkey)
        return "break"


    def values(self):
        settings = {
            "mode": self.var_mode.get(),
            "scale_factor": str(self.var_scale.get()),
            "offset_x": str(self.var_off_x.get()),
            "offset_y": str(self.var_off_y.get()),
        }
        return settings, {name: entry.get() for name, entry in self.entries.items()}
