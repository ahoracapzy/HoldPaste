#!/usr/bin/env python3
"""Make the 1280x640 picture shown when the project link is shared (GitHub "Social preview", Reddit, chats).

    python tools/make_social_preview.py

Needs Pillow and the clean screenshots from `python tools/make_screenshots.py` (docs/images/clean/).
Result: docs/images/social-preview.png. Upload it in the repository: Settings, General, Social preview.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
CLEAN = ROOT / "docs" / "images" / "clean"
OUT = ROOT / "docs" / "images" / "social-preview.png"
W, H = 1280, 640
ACCENT = (123, 147, 255)
WHITE = (245, 247, 252)
MUTED = (160, 170, 195)

BOLD = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
REGULAR = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def font(candidates, size):
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def background():
    base = Image.new("RGB", (W, H))
    top, bottom = (14, 19, 32), (28, 36, 62)
    px = base.load()
    for y in range(H):
        t = y / (H - 1)
        row = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = row
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((640, 40, 1300, 700), fill=(52, 70, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    return Image.blend(base, Image.composite(glow, base, glow.convert("L")), 0.55)


def rounded(image, radius):
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, image.width - 1, image.height - 1), radius, fill=255)
    out = image.convert("RGBA")
    out.putalpha(mask)
    return out


def paste_with_shadow(canvas, shot, x, y, radius=14):
    shot = rounded(shot, radius)
    shadow = Image.new("RGBA", (shot.width + 120, shot.height + 120), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((60, 70, 60 + shot.width, 70 + shot.height), radius,
                                             fill=(0, 0, 0, 170))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    canvas.alpha_composite(shadow, (x - 60, y - 60))
    canvas.alpha_composite(shot, (x, y))


def load(name, width=None, height=None):
    path = CLEAN / f"{name}.png"
    if not path.exists():
        return None
    img = Image.open(path).convert("RGB")
    scale = (width / img.width) if width else (height / img.height)
    return img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)


def pill(draw, x, y, text, f):
    width = int(draw.textlength(text, font=f)) + 36
    draw.rounded_rectangle((x, y, x + width, y + 44), 22, fill=(38, 49, 84), outline=(70, 90, 160), width=2)
    draw.text((x + 18, y + 22), text, font=f, fill=WHITE, anchor="lm")
    return x + width + 12


def main():
    canvas = background().convert("RGBA")
    window = load("01-main-window", width=520)
    panel = load("02-panel", height=300)
    if window:
        paste_with_shadow(canvas, window, 720, 70)
    if panel:
        paste_with_shadow(canvas, panel, 690, H - panel.height - 48)
    d = ImageDraw.Draw(canvas)
    d.text((70, 92), "FREE  ·  OPEN SOURCE  ·  WINDOWS 10 / 11", font=font(BOLD, 22), fill=ACCENT)
    d.text((66, 120), "HoldPaste", font=font(BOLD, 96), fill=WHITE)
    d.text((70, 262), "Hold a key. Right-click. Paste.", font=font(BOLD, 34), fill=WHITE)
    small = font(REGULAR, 27)
    d.text((70, 330), "Snippet manager and text expander", font=small, fill=MUTED)
    d.text((70, 366), "alternative. No abbreviations to remember.", font=small, fill=MUTED)
    x = 70
    for label in ("No keylogger", "No account", "11 languages"):
        x = pill(d, x, 462, label, font(BOLD, 22))
    d.text((70, 548), "github.com/ahoracapzy/HoldPaste", font=font(REGULAR, 24), fill=ACCENT)
    canvas.convert("RGB").save(OUT, optimize=True)
    print(f"Saved {OUT} ({W}x{H})")
    if not window and not panel:
        print("Note: no clean screenshots found; run `python tools/make_screenshots.py` first for the pictures.")


if __name__ == "__main__":
    main()
