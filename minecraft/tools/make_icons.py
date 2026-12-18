"""Draws pack_icon.png and world_icon.jpeg: a qubit lantern, half blue and half red, with a yellow belt.

Run once by hand when the picture changes (needs Pillow); the build itself uses only the standard library.
"""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent.parent
N = 16  # pixel-art grid, scaled up


def draw(size):
    img = Image.new("RGB", (N, N), (34, 40, 64))
    d = ImageDraw.Draw(img)
    for y in range(N):  # night sky fading down
        d.line([(0, y), (N, y)], fill=(30 + y * 2, 36 + y * 2, 70 + y * 3))
    d.rectangle([0, 13, 15, 15], fill=(96, 160, 72))           # grass
    d.rectangle([0, 14, 15, 15], fill=(121, 85, 58))           # dirt
    d.rectangle([6, 1, 9, 1], fill=(255, 244, 196))            # light on top
    d.rectangle([6, 2, 9, 7], fill=(214, 44, 44))              # red half
    d.rectangle([6, 8, 9, 12], fill=(92, 172, 228))            # blue half
    d.rectangle([4, 7, 11, 8], fill=(250, 208, 40))            # the yellow belt
    d.point([(12, 9), (12, 10), (11, 9)], fill=(250, 208, 40))  # its knot
    d.point([(2, 3), (13, 2), (3, 9), (14, 6)], fill=(255, 255, 255))  # stars
    return img.resize((size, size), Image.NEAREST)


draw(256).save(HERE / "behavior_pack" / "pack_icon.png")
draw(256).save(HERE / "tools" / "world_icon.jpeg", quality=92)
print("icons written")
