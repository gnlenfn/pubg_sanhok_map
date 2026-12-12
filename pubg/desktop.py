import threading

from PIL import Image
import pystray


def start_tray(assets, root, open_settings, quit_app):
    try:
        image = Image.open(assets / "icon.ico")
    except OSError:
        image = Image.open(assets / "overlay_circle.png")
    menu = pystray.Menu(
        pystray.MenuItem("Settings", lambda: root.after(0, open_settings)),
        pystray.MenuItem("Quit", lambda: root.after(0, quit_app)),
    )
    icon = pystray.Icon("PUBG Overlay", image, "PUBG Map Overlay", menu)
    threading.Thread(target=icon.run, daemon=True).start()
    return icon
