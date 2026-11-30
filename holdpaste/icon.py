"""The app icon, drawn in code so there is no image file to ship."""
from __future__ import annotations

import base64
import io
from typing import Optional


def make_image(size: int = 256):
    """Return a Pillow image (rounded square with three snippet lines), or None."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    scale = 4
    big = size * scale
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((0, 0, big - 1, big - 1), radius=int(big * 0.22), fill="#7c9cff")
    left, right = int(big * 0.24), int(big * 0.76)
    height = int(big * 0.085)
    for i, (end, y) in enumerate(((right, 0.30), (int(big * 0.62), 0.46), (right - int(big * 0.08), 0.62))):
        top = int(big * y)
        draw.rounded_rectangle((left, top, end, top + height), radius=height // 2, fill="#0d1220")
    # a small "cursor" notch: the peek
    draw.rounded_rectangle((left, int(big * 0.78), int(big * 0.40), int(big * 0.78) + height),
                           radius=height // 2, fill="#ffffff")
    return img.resize((size, size), Image.LANCZOS)


def png_base64(size: int = 64) -> Optional[str]:
    image = make_image(size)
    if image is None:
        return None
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def save_ico(path: str) -> bool:
    image = make_image(256)
    if image is None:
        return False
    image.save(path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return True
