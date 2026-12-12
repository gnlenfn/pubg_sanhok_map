import logging
from logging.handlers import RotatingFileHandler
import tkinter as tk
from tkinter import messagebox

from pubg.app import OverlayApp
from pubg.config import config_path


def report_error(kind, error, traceback):
    logging.error("Application error", exc_info=(kind, error, traceback))
    messagebox.showerror("PUBG Map Overlay", str(error))


def main():
    root = tk.Tk()
    root.report_callback_exception = report_error
    try:
        directory = config_path().parent
        directory.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(directory / "overlay.log", maxBytes=1_048_576,
                                      backupCount=3, encoding="utf-8")
        logging.basicConfig(level=logging.INFO, handlers=[handler],
                            format="%(asctime)s %(levelname)s %(message)s")
        app = OverlayApp(root)
        root.protocol("WM_DELETE_WINDOW", app.quit_app)
    except Exception as error:
        root.withdraw()
        report_error(type(error), error, error.__traceback__)
        root.destroy()
        return 1
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
