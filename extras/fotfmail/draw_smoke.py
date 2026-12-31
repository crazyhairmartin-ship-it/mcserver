"""Draws the chimney smoke puffs (res/assets/fotfmail/textures/particle). Needs Pillow."""
import random
from pathlib import Path
from PIL import Image

OUT = Path(__file__).parent / 'res/assets/fotfmail/textures/particle'
# a hair warm on purpose: shaders treat pure white and exact greys as snow and other particles
LIGHT, MID, SHADE = (252, 250, 245, 255), (243, 240, 234, 255), (226, 223, 218, 255)

OUT.mkdir(parents=True, exist_ok=True)
for n in range(8):
    rng = random.Random(40 + n)
    size = 2.4 + n * .28
    blobs = [(7.5, 7.5, size)] + [(7.5 + rng.uniform(-3, 3), 7.5 + rng.uniform(-2.6, 2.6), size * rng.uniform(.5, .8)) for _ in range(4)]
    inside = lambda x, y: any((x - a) ** 2 + (y - b) ** 2 <= r * r for a, b, r in blobs)
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for x in range(16):
        for y in range(16):
            if inside(x, y):
                edge = not inside(x, y + 1) or not inside(x + 1, y + 1)
                im.putpixel((x, y), SHADE if edge else LIGHT if inside(x - 1, y - 2) and y < 8 else MID)
    im.save(OUT / f'chimney_smoke_{n}.png')
