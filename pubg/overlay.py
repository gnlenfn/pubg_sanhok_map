from PIL import Image, ImageTk


class CircleOverlay:
    def __init__(self, path):
        self.image = Image.open(path)
        self.cached_size = None

    def draw(self, canvas, settings, width, height):
        target_height = 1440 if settings.get("mode") == "QHD" else 1080
        scale = target_height / 2475 * settings.getfloat("scale_factor", fallback=1.0)
        size = int(self.image.width * scale), int(self.image.height * scale)
        if size != self.cached_size:
            resized = self.image.resize(size, Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(resized)
            self.cached_size = size

        x = width // 2 + settings.getint("offset_x", fallback=0)
        y = height // 2 + settings.getint("offset_y", fallback=0)
        return canvas.create_image(x, y, image=self.photo)
