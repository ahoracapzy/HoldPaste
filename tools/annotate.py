"""Draw numbered markers with arrows around a screenshot (used by make_screenshots.py).

Only needs Pillow. A marker is (number, (x, y, width, height)) where the box is the thing to point at, in
the screenshot's own pixels. The screenshot is placed on a light canvas; each number sits in the margin on
the nearer side and an arrow runs from it to the box, which also gets an outline.
"""
from typing import List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

Box = Tuple[int, int, int, int]
RED = (230, 57, 70)
WHITE = (255, 255, 255)
CANVAS = (236, 239, 245)
FONT_FILES = ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf")


def _font(size: int):
    for name in FONT_FILES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                       # very old Pillow
        return ImageFont.load_default()


def _spread(wanted: List[int], gap: int, low: int, high: int) -> List[int]:
    """Move badge heights apart so none touch (input sorted by height), staying inside low..high."""
    placed: List[int] = []
    for y in wanted:
        y = max(y, low if not placed else placed[-1] + gap)
        placed.append(y)
    overflow = placed[-1] - high if placed else 0
    if overflow > 0:
        placed = [max(low + i * gap, y - overflow) for i, y in enumerate(placed)]
        for i in range(1, len(placed)):
            placed[i] = max(placed[i], placed[i - 1] + gap)
    return placed


def _arrow(draw: ImageDraw.ImageDraw, start: Tuple[int, int], end: Tuple[int, int]) -> None:
    import math
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    size = 19
    left = (end[0] - size * math.cos(angle - 0.45), end[1] - size * math.sin(angle - 0.45))
    right = (end[0] - size * math.cos(angle + 0.45), end[1] - size * math.sin(angle + 0.45))
    base = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2)
    draw.line([start, base], fill=WHITE, width=7)           # white edge keeps it visible on dark and light
    draw.line([start, base], fill=RED, width=3)
    draw.polygon([end, left, right], fill=WHITE)
    shrink = 0.62
    inner = (end[0] - (end[0] - left[0]) * 0, end[1])
    del inner
    cx, cy = (end[0] + left[0] + right[0]) / 3, (end[1] + left[1] + right[1]) / 3
    draw.polygon([(cx + (px - cx) * shrink, cy + (py - cy) * shrink) for px, py in (end, left, right)], fill=RED)


def annotate(shot: Image.Image, marks: Sequence[Tuple[int, Box]], margin: int = 96, pad: int = 28) -> Image.Image:
    """Return a new image: the screenshot on a light canvas with numbered arrows pointing at the boxes."""
    shot = shot.convert("RGB")
    width, height = shot.size
    canvas = Image.new("RGB", (width + 2 * margin, height + 2 * pad), CANVAS)
    shadow = Image.new("RGB", (width + 6, height + 6), (200, 205, 215))
    canvas.paste(shadow, (margin - 3, pad - 1))
    canvas.paste(shot, (margin, pad))
    draw = ImageDraw.Draw(canvas)
    font = _font(21)
    radius = 17

    sides = {"left": [], "right": []}
    for number, box in marks:
        x, y, w, h = box
        sides["left" if x + w / 2 < width / 2 else "right"].append((number, (x, y, w, h)))

    for side, items in sides.items():
        items.sort(key=lambda item: item[1][1] + item[1][3] / 2)
        wanted = [int(pad + box[1] + box[3] / 2) for _n, box in items]
        ys = _spread(wanted, 2 * radius + 8, pad + radius, pad + height - radius)
        for (number, (x, y, w, h)), by in zip(items, ys):
            bx = margin // 2 if side == "left" else margin + width + margin // 2
            ex = margin + x - 3 if side == "left" else margin + x + w + 3          # arrow ends at the box edge
            ey = min(max(pad + y + h // 2, pad + y + 2), pad + y + h - 2)
            draw.rounded_rectangle([margin + x - 3, pad + y - 3, margin + x + w + 3, pad + y + h + 3],
                                   radius=6, outline=WHITE, width=5)
            draw.rounded_rectangle([margin + x - 3, pad + y - 3, margin + x + w + 3, pad + y + h + 3],
                                   radius=6, outline=RED, width=3)
            start = (bx + (radius if side == "left" else -radius), by)
            _arrow(draw, start, (ex, ey))
            draw.ellipse([bx - radius - 2, by - radius - 2, bx + radius + 2, by + radius + 2], fill=WHITE)
            draw.ellipse([bx - radius, by - radius, bx + radius, by + radius], fill=RED)
            label = str(number)
            left, top, right, bottom = draw.textbbox((0, 0), label, font=font)
            draw.text((bx - (right - left) / 2 - left, by - (bottom - top) / 2 - top), label, fill=WHITE, font=font)
    return canvas
