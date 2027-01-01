"""The stone statues: every figure in every pose, for the one block fotf:statue (facing, figure, pose).

    python tools/statues/make_statues.py                  writes the models and pictures, and the lists for the scripts
    python tools/statues/make_statues.py NAME=SKIN.png    first turns a 64x64 player skin to stone (tools/statues/stone/NAME.png)

Writes config/paxi/resourcepacks/reece-statues.zip (models, textures), the blockstate and the item model in kubejs/assets/fotf, and
global.STATUE_FIGURES and STATUE_POSES in kubejs/startup_scripts/statue_list.js. New figures and poses go to the END of their lists:
a statue in the world only knows their numbers. rig.py does the posing.
Dylan, 2027-01-01: statues of Fionah and them; knights, guards and villagers; Steve, Alex and Herobrine; one statue to pick from; "alot more poses".
"""
import io, json, random, sys, zipfile
from pathlib import Path
from PIL import Image
from rig import JOINTS, Piece, corners, posed

PACK = Path(__file__).resolve().parents[2]
STONE = Path(__file__).parent / "stone"
ASSETS = PACK / "kubejs/assets/fotf"
SCALE = 0.9375  # a player stands 30 pixels tall, a villager 32, and a model may not rise above that
DARK, LIGHT, TEX = 84, 190, 128
SLIM = {"fionah", "alex"}
PLAYERS = {"dylan": "Dylan", "fionah": "Fionah", "steve": "Steve", "alex": "Alex", "herobrine": "Herobrine"}


def stone(skin, eyes=False):
    """The skin in greys: as light and dark as the colours were, pulled together into the range of cut stone."""
    im = skin.convert("RGBA"); px = im.load(); rnd = random.Random(7)
    seen = sorted(.3 * r + .55 * g + .15 * b for r, g, b, a in im.get_flattened_data() if a > 127)
    lo, hi = seen[len(seen) // 50], seen[-len(seen) // 50 - 1]
    for y in range(64):
        for x in range(64):
            r, g, b, a = px[x, y]
            if a < 128: px[x, y] = (0, 0, 0, 0); continue
            t = min(1, max(0, (.3 * r + .55 * g + .15 * b - lo) / max(1, hi - lo)))
            v = 92 + round(t * 9) / 9 * 92 + rnd.choice((-5, -2, 0, 0, 2, 4))
            px[x, y] = (round(v), round(v), round(v * .985), 255)
    for x in (9, 10, 13, 14) if eyes else ():  # Herobrine: white eyes in deep sockets
        px[x, 11] = px[x, 13] = (74, 74, 73, 255); px[x, 12] = (250, 250, 250, 255)
    return im


def player(name):
    """the parts of a player, straight from the skin"""
    a = 3 if name in SLIM else 4
    fig = {}
    def box(low, size, uv, grow, rows=None):
        """rows: (from, how many) of the skin's height, for half a limb"""
        (w, h, d), (u, v) = size, uv; skip, n = rows or (0, h)
        lo = [low[0] - grow, low[1] - (grow if skip + n == h else 0), low[2] - grow]; hi = [low[0] + w + grow, low[1] + n + (grow if skip == 0 else 0), low[2] + d + grow]
        sides = {"north": (u + d, d, w), "east": (u, d, d), "west": (u + d + w, d, d), "south": (u + 2 * d + w, d, w)}
        rect = {s: (x, v + d + skip, x + k, v + d + skip + n) for s, (x, _, k) in sides.items()}
        rect["up"] = (u + d + w, v + d, u + d, v); rect["down"] = (u + d + 2 * w, v + d, u + d + w, v)
        return Piece(lo, hi, {s: [(x0 / 4, y0 / 4), (x0 / 4, y1 / 4), (x1 / 4, y1 / 4), (x1 / 4, y0 / 4)] for s, (x0, y0, x1, y1) in rect.items()})
    def both(low, size, uv, over, grow, rows=None): return [box(low, size, uv, 0, rows), box(low, size, over, grow, rows)]
    fig["head"] = both((4, 24, 4), (8, 8, 8), (0, 0), (32, 0), .5)
    fig["torso"] = both((4, 12, 6), (8, 12, 4), (16, 16), (16, 32), .25)
    for limb, x, w, uv, over, y in (("ra", 12, a, (40, 16), (40, 32), 12), ("la", 4 - a, a, (32, 48), (48, 48), 12), ("rl", 8, 4, (0, 16), (0, 32), 0), ("ll", 4, 4, (16, 48), (0, 48), 0)):
        size = (w, 12, 4)
        fig[limb] = both((x, y + 6, 6), size, uv, over, .2, (0, 6)); fig[limb + "2"] = both((x, y, 6), size, uv, over, .2, (6, 6))
        joint = both((x, y + 4, 6), size, uv, over, .22, (4, 4))  # fills the bend
        for p in joint: p.low, p.high = tuple(c - .03 for c in p.low), tuple(c + .03 for c in p.high)
        fig[limb + "-joint"] = joint
    return fig


class Carving:
    """A figure without a skin: boxes, painted in shades of stone, and a picture that holds all their sides."""
    def __init__(self, name):
        self.rnd = random.Random(name); self.name = name
        self.boxes, self.plots = [], []

    def box(self, part, low, high, shade=.6, kind="plain", turn=None, **art):
        """art: north, south, east, west, up = rows of signs over that side as one sees it: 0-9 is a shade, + lighter, - darker"""
        size = [high[i] - low[i] for i in range(3)]; faces = {}
        for side, (w, h) in {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}.items():
            w, h = max(1, round(size[w])), max(1, round(size[h]))
            rows = [[self.shade(shade, kind, x, y, w, h, side) for x in range(w)] for y in range(h)]
            for y, line in enumerate(art.get(side, [])):
                for x, sign in enumerate(line):
                    if y < h and x < w and sign != " ":
                        rows[y][x] = int(sign) / 9 if sign.isdigit() else rows[y][x] + (.16 if sign == "+" else -.2)
            faces[side] = len(self.plots); self.plots.append(rows)
        self.boxes.append((part, low, high, faces, turn))

    def both(self, limb, low, high, shade, kind="plain", **art):
        """on the right limb (as given) and, mirrored, on the left"""
        self.box("r" + limb, low, high, shade, kind, **art)
        self.box("l" + limb, (16 - high[0], *low[1:]), (16 - low[0], *high[1:]), shade, kind, **art)

    def shade(self, base, kind, x, y, w, h, side):
        if kind == "mail": return base + (.09 if (x + y) % 2 else -.09)
        if kind == "folds" and side not in ("up", "down"): return base + (.08, .02, -.1, .03, .06, -.06)[x % 6] + (.1 if y == h - 1 else 0)
        if kind == "plate": return base + (.12 if y == 0 or x == 0 else -.14 if y == h - 1 or x == w - 1 else 0)
        if kind == "hair" and side not in ("up", "down"): return base + (.07, -.07, 0, .04, -.05)[(x * 3 + y // 3) % 5]
        if kind == "weave": return base + (.1 if (x // 2 + y) % 2 else -.1)
        return base

    def done(self, tex="#skin"):
        """-> the parts, and the picture"""
        image = Image.new("RGBA", (TEX, TEX), (128, 128, 126, 255)); at, x, y, tall = {}, 0, 0, 0
        for n in sorted(range(len(self.plots)), key=lambda n: -len(self.plots[n])):
            rows = self.plots[n]
            if x + len(rows[0]) > TEX: x, y, tall = 0, y + tall, 0
            tall = max(tall, len(rows)); assert y + tall <= TEX, f"{self.name}: the picture is full"
            at[n] = [c * 16 / TEX for c in (x, y, x + len(rows[0]), y + len(rows))]
            for j, row in enumerate(rows):
                for i, t in enumerate(row):
                    v = DARK + round(min(1, max(0, t)) * 10) / 10 * (LIGHT - DARK) + self.rnd.choice((-5, -2, 0, 0, 2, 4))
                    image.putpixel((x + i, y + j), (round(v), round(v), round(v * .985), 255))
            x += len(rows[0])
        fig = {}
        for part, low, high, faces, turn in self.boxes:
            uv = {s: [(at[n][0], at[n][1]), (at[n][0], at[n][3]), (at[n][2], at[n][3]), (at[n][2], at[n][1])] for s, n in faces.items()}
            fig.setdefault(part, []).append(Piece(low, high, uv, tex, turn))
        return fig, image


# ---- the figures ----

def knight():
    s = Carving("knight")
    s.both("l", (8.05, 6, 6), (11.95, 12, 10), .68, "plate"); s.both("l2", (8.05, 0, 6), (11.95, 6, 10), .68, "plate")
    s.both("l2", (7.9, 4.6, 5.2), (12.1, 7.6, 7), .85, "plate"); s.both("l2", (7.9, 0, 4), (12.1, 2, 10.3), .55, "plate"); s.both("l-joint", (8, 4, 6), (12, 8, 10), .6)
    s.box("torso", (3.5, 9, 5.4), (12.5, 13.4, 10.6), .5, "mail")
    s.box("torso", (4, 12, 6), (12, 24, 10), .6, "plate")
    tree = ["         ", "    1    ", "   111   ", "  11111  ", "   111   ", "  11111  ", " 1111111 ", "    1    ", "    1    "]
    s.box("torso", (3.7, 13.5, 5), (12.3, 23.8, 10.8), .88, "folds", north=tree, south=tree)                                                # the surcoat, a tree for Reece
    s.both("l", (8, 6.4, 5), (12.65, 12.8, 11), .88, "folds")
    s.box("torso", (3.7, 13, 5.3), (12.3, 14.6, 10.7), .32, north=["    9    "])
    s.both("a", (11.5, 20, 5.2), (16.5, 24.6, 10.8), .82, "plate", north=["     ", "-----", "     ", "-----"], south=["     ", "-----", "     ", "-----"])
    s.both("a", (12.05, 18, 6), (15.95, 24, 10), .66, "plate"); s.both("a2", (12.05, 14, 6), (15.95, 18, 10), .66, "plate")
    s.both("a2", (11.85, 11.9, 5.8), (16.15, 15, 10.2), .52, "plate"); s.both("a-joint", (12, 16, 6), (16, 20, 10), .8, "plate")
    s.box("head", (3.8, 24, 3.8), (12.2, 32.2, 12.2), .74, "plate", north=["        ", "        ", "        ", "00000000", "00000000"], east=["        ", "        ", "        ", "      00", "      00"], west=["        ", "        ", "        ", "00      ", "00      "])
    s.box("head", (3.5, 29.2, 3.3), (12.5, 30.2, 12.5), .9); s.box("head", (3.5, 24, 3.5), (12.5, 25, 12.5), .52)                          # the brow band and the rim
    s.box("head", (4.4, 24.8, 2.7), (11.6, 27.6, 4), .84, "plate", north=["       ", "2     2", "       "]); s.box("head", (5.6, 24.8, 1.9), (10.4, 27, 2.8), .88, "plate", north=["  +  ", " -+- "])  # the visor
    s.box("head", (3.2, 27.4, 6.6), (3.9, 29.2, 8.6), .5); s.box("head", (12.1, 27.4, 6.6), (12.8, 29.2, 8.6), .5)                          # and what it turns on
    s.box("head", (7, 32.2, 6), (9, 33.2, 10), .5); s.box("head", (6.6, 32.4, 8.4), (9.4, 34.1, 13.6), .3, "hair"); s.box("head", (6.3, 28, 12.6), (9.7, 33.6, 15), .3, "hair"); s.box("head", (6.8, 24.4, 13.6), (9.2, 28.4, 15.6), .26, "hair")
    return s.done()


def guard():
    s = Carving("guard")
    s.both("l", (8.05, 6, 6), (11.95, 12, 10), .42, "folds"); s.both("l2", (8.05, 0, 6), (11.95, 6, 10), .42, "folds"); s.both("l2", (7.85, 0, 5), (12.15, 5, 10.2), .3, "plate")
    s.both("l-joint", (8, 4, 6), (12, 8, 10), .42); s.both("l", (8, 6.6, 5.5), (12.3, 12.6, 10.5), .7, "folds")  # the tabard's skirts
    s.box("torso", (4, 12, 6), (12, 24, 10), .5, "mail")
    s.box("torso", (3.7, 12, 5.5), (12.3, 23.8, 10.5), .7, "folds", north=["         ", "    -    ", "   ---   ", "  -----  ", "   ---   ", "  -----  ", " ------- ", "    -    ", "    -    "])  # a tree, for Reece
    s.box("torso", (3.5, 12, 5.3), (12.5, 13.6, 10.7), .25, north=["    9    "])
    s.box("head", (4, 24, 4), (12, 32, 12), .66, "plain", north=["--------", "-      -", "--4  4--", "-11  11-", "-  --  -", "- ---- -", "--------", "--------"], south=["-+-+-+-+", "+-+-+-+-"] * 4, east=["-+-+-+-", "+-+-+-+"] * 4, west=[" -+-+-+-", " +-+-+-+"] * 4)
    s.box("head", (7.2, 26.4, 3), (8.8, 28.6, 4.2), .74); s.box("head", (3.6, 24, 3.7), (12.4, 25.4, 12.3), .45, "mail")
    s.box("head", (1.8, 29.6, 1.8), (14.2, 30.5, 14.2), .78, "plate"); s.box("head", (3.6, 30.5, 3.6), (12.4, 33, 12.4), .74, "plate"); s.box("head", (5, 33, 5), (11, 34, 11), .7, "plate")
    s.both("a", (11.8, 20.4, 5.6), (16.2, 24.2, 10.4), .58, "plate"); s.both("a", (12.05, 18, 6), (15.95, 24, 10), .5, "mail")
    s.both("a2", (12.05, 14, 6), (15.95, 18, 10), .5, "mail"); s.both("a2", (11.85, 12, 5.8), (16.15, 14.8, 10.2), .36, "plate"); s.both("a-joint", (12, 16, 6), (16, 20, 10), .5, "mail")
    return s.done()


def villager(kind):
    s = Carving(f"villager {kind}"); robe = {"villager": .52, "farmer": .6, "goodwife": .66, "elder": .46, "child": .58}[kind]
    short = kind in ("farmer", "child")
    if short: s.both("l", (8.05, 6, 6), (11.95, 12, 10), .4, "folds"); s.both("l2", (8.05, 2, 6), (11.95, 6, 10), .4, "folds"); s.both("l", (8, 9, 4.8), (12.3, 12.4, 11.2), robe, "folds")
    else: s.both("l", (8, 6, 4.8), (12.3, 12.4, 11.2), robe, "folds"); s.both("l2", (8, 2.6, 4.8), (12.3, 6, 11.2), robe, "folds")
    s.both("l2", (8.05, 0, 6), (11.95, 3, 10), .3); s.both("l2", (7.95, 0, 4.9), (12.1, 2, 10.1), .24, "plate")
    s.both("l-joint", *(((8, 4, 6), (12, 8, 10)) if short else ((8.05, 3.9, 4.9), (12.2, 8.1, 11.1))), .4 if short else robe - .04)
    s.box("torso", (3.6, 12, 4.6), (12.4, 24.1, 11.4), robe, "folds"); s.box("torso", (3.4, 12, 4.4), (12.6, 13.4, 11.6), .25, north=["    8    "])
    s.box("torso", (5.6, 20.4, 4.3), (10.4, 24, 5), robe + .2, north=["+   +", " + + ", "  +  "])
    brow = {"elder": "88888888", "villager": "22222222"}.get(kind, " 333333 "); hair = {"villager": .28, "farmer": .4, "elder": .85, "child": .36}.get(kind)
    s.box("head", (4, 24, 4), (12, 34, 12), .68, north=["        "] * 4 + [brow, " 92  29 ", "        ", "        ", "  ----  "]); s.box("head", (7, 23, 2), (9, 27, 4.1), .74, "plate")
    if kind == "elder":
        s.box("head", (3.7, 27, 7), (12.3, 31, 12.3), hair, "hair"); s.box("head", (4.4, 18, 3), (11.6, 26, 5), hair, "hair", north=["       ", "  ---  "]); s.box("head", (5.6, 15, 3.3), (10.4, 18, 4.8), hair, "hair")
    elif kind == "goodwife":  # a kerchief, knotted behind, and an apron
        s.box("head", (3.5, 30.4, 3.5), (12.5, 34.1, 12.5), .86, "folds"); s.box("head", (3.5, 23.6, 6.4), (12.5, 30.4, 12.5), .86, "folds"); s.box("head", (6, 21, 12), (10, 25, 13), .8, "folds")
        s.both("l", (8, 6, 4.4), (11.4, 12.2, 5), .88, "folds")
    else:
        s.box("head", (3.6, 31, 3.6), (12.4, 34.1, 12.4), hair, "hair", north=["         ", "         ", "- -- - --"]); s.box("head", (3.6, 26, 7.6), (12.4, 31, 12.4), hair, "hair")
    if kind == "farmer": s.box("head", (.6, 31, .6), (15.4, 31.9, 15.4), .84, "weave"); s.box("head", (3.4, 31.9, 3.4), (12.6, 34.1, 12.6), .8, "weave")
    s.both("a", (12.05, 18, 6), (15.95, 24, 10), robe + .05, "folds"); s.both("a2", (12, 14.4, 5.95), (16, 18, 10.05), robe + .08, "folds"); s.both("a2", (12.4, 11.9, 6.4), (15.6, 14.4, 9.6), .72)
    s.both("a-joint", (12, 16, 6), (16, 20, 10), robe + .05)
    return s.done()


# ---- what they hold: the grip is at 0 0 0, it points up ----

def things():
    s = Carving("things"); b = s.box
    def sword(n, y):
        b(n, (-.7, y - 2.2, -.7), (.7, y + 2.6, .7), .3); b(n, (-1.2, y - 4, -1.2), (1.2, y - 2.2, 1.2), .6, "plate"); b(n, (-3.6, y + 2.6, -.8), (3.6, y + 3.9, .8), .5, "plate")
        b(n, (-1, y + 3.9, -.45), (1, y + 13.6, .45), .82, "plate", north=["+-"] * 11, south=["+-"] * 11); b(n, (-.6, y + 13.6, -.45), (.6, y + 15, .45), .82)
    sword("sword", 0)
    b("swordrest", (-1.1, 0, -.45), (1.1, 11.6, .45), .82, "plate", north=["+-"] * 12, south=["+-"] * 12); b("swordrest", (-4, 11.6, -.8), (4, 13, .8), .5, "plate")
    b("swordrest", (-.7, 13, -.7), (.7, 18.6, .7), .3); b("swordrest", (-1.2, 18.6, -1.2), (1.2, 20.4, 1.2), .6, "plate")
    b("shield", (-4.5, -2.4, -2.6), (4.5, 6.6, -1.3), .5, north=["999999999", "9   -   9", "9  ---  9", "9 ----- 9", "9   -   9", "9  ---  9", "9 ----- 9", "9   -   9", "9   -   9"])
    b("shield", (-3.5, -5.2, -2.6), (3.5, -2.4, -1.3), .5, north=["9     9", "9     9", "9999999"]); b("shield", (-1.7, -7.2, -2.6), (1.7, -5.2, -1.3), .8)
    b("spear", (-.6, 0, -.6), (.6, 28.4, .6), .4); b("spear", (-1, 27.6, -1), (1, 29, 1), .55); b("spear", (-1.1, 29, -.4), (1.1, 32.4, .4), .85, "plate"); b("spear", (-.5, 32.4, -.4), (.5, 34, .4), .9)
    b("staff", (-.7, 0, -.7), (.7, 28, .7), .36); b("staff", (-1.6, 28, -1.6), (1.6, 31.2, 1.6), .62, "plate")
    b("hayfork", (-.6, 0, -.6), (.6, 25, .6), .4); b("hayfork", (-2.6, 25, -.6), (2.6, 26.2, .6), .5)
    for x in (-2.6, -.5, 1.6): b("hayfork", (x, 26.2, -.5), (x + 1, 32.4, .5), .75)
    b("banner", (-.6, 0, -.6), (.6, 33, .6), .4); b("banner", (-1, 31.4, -1), (9.4, 32.6, .2), .45)
    b("banner", (-.2, 15.4, -1.1), (9.2, 31.4, -.5), .66, "folds", north=["         ", "         ", "    -    ", "   ---   ", "  -----  ", "   ---   ", "  -----  ", " ------- ", "    -    ", "    -    "], south=["         ", "         ", "    -    ", "   ---   ", "  -----  ", "   ---   ", "  -----  ", " ------- ", "    -    ", "    -    "])
    b("pickaxe", (-.6, -4, -.6), (.6, 11.6, .6), .4); b("pickaxe", (-3.4, 10.6, -.9), (3.4, 12.8, .9), .78, "plate"); b("pickaxe", (-5.6, 9.4, -.7), (-3.4, 11.8, .7), .8); b("pickaxe", (3.4, 9.4, -.7), (5.6, 11.8, .7), .8)
    b("axe", (-.6, -4, -.6), (.6, 12, .6), .4); b("axe", (-5, 7, -.7), (-.6, 12.4, .7), .78, "plate")
    b("hoe", (-.6, -4, -.6), (.6, 13, .6), .4); b("hoe", (-4.4, 11.6, -.7), (.6, 13, .7), .78)
    b("torch", (-.9, -3, -.9), (.9, 4, .9), .4); b("torch", (-1.5, 4, -1.5), (1.5, 6.6, 1.5), .95, "plate")
    b("lantern", (-.5, -2, -.5), (.5, 1, .5), .25); b("lantern", (-1.6, -2.8, -1.6), (1.6, -2, 1.6), .35, "plate"); glass = ["3993", "3993", "3993", "3333"]
    b("lantern", (-1.9, -7, -1.9), (1.9, -2.8, 1.9), .95, north=glass, south=glass, east=glass, west=glass); b("lantern", (-2.2, -7.8, -2.2), (2.2, -7, 2.2), .35, "plate")
    b("book", (-4.4, -.6, -3), (0, .6, 3), .8, up=["8888", "3323", "8888", "3233", "8888", "3322"]); b("book", (0, -.6, -3), (4.4, .6, 3), .8, up=["8888", "2333", "8888", "3323", "8888", "3233"]); b("book", (-4.8, -1, -3.3), (4.8, -.6, 3.3), .35)
    b("flower", (-.5, -2, -.5), (.5, 7, .5), .4); b("flower", (-2.1, 7, -.7), (2.1, 11, .7), .9, "plate", north=["- - ", " 22 ", " 22 ", "- - "], south=["- - ", " 22 ", " 22 ", "- - "]); b("flower", (.5, 2, -.5), (2.4, 3.4, .5), .5)
    b("bow", (-.6, -3, -.7), (.6, 3, .7), .35); b("bow", (-.5, 3, -.2), (.5, 8, 1), .5); b("bow", (-.5, -8, -.2), (.5, -3, 1), .5); b("bow", (-.5, 8, .8), (.5, 10.4, 2.4), .5); b("bow", (-.5, -10.4, .8), (.5, -8, 2.4), .5); b("bow", (-.15, -10, 2.2), (.15, 10, 2.5), .9)
    b("arrow", (-.3, -3, -.3), (.3, 9, .3), .5); b("arrow", (-.8, 9, -.3), (.8, 11, .3), .85)
    b("rod", (-.5, -4, -.5), (.5, 16, .5), .4); b("rod", (-1, -1, -1.4), (1, 1, -.5), .6)
    b("basket", (-5.4, -3, -3.6), (5.4, 2.4, 3.6), .5, "weave", north=["+" * 11], up=["1" * 11] * 7)
    for x, z, d in ((-4, -2.4, .78), (-.8, -2.6, .7), (2.2, -2.2, .8), (-2.6, .4, .72), (.8, .5, .8)): b("basket", (x - .6, 2, z), (x + 2, 4, z + 2.6), d, "plate")
    b("cat", (-4, 0, -2.2), (3.6, 4, 1.8), .25, "hair"); b("cat", (-7.2, 1.4, -2.6), (-2.8, 5.6, 1.6), .3, north=["       ", " 9  9  ", "  --   "], west=["    ", "9  9", " -- "]); b("cat", (-6.9, 5.6, -1), (-5.7, 7, .2), .2); b("cat", (-4.4, 5.6, -1), (-3.2, 7, .2), .2)
    b("cat", (3.2, -3.4, -.8), (4.4, 2.6, .4), .2); b("cat", (-3.4, -1.6, -2), (-2.2, .4, -.8), .7)
    b("mug", (-1.7, -1, -3.4), (1.7, 3.4, -.2), .5, "plate"); b("mug", (-1.9, 3.4, -3.6), (1.9, 4.6, 0), .95); b("mug", (1.7, .2, -2.4), (2.9, 2.6, -1.2), .4)
    b("lute", (-3, -5, -1.4), (3, 1.6, 1), .5, "plate", north=["      ", "      ", "  11  ", "  11  "]); b("lute", (-.8, 1.6, -1), (.8, 11, .2), .35); b("lute", (-1.2, 11, -1), (1.2, 13, .8), .5)
    b("sack", (-3.4, -7.5, -.6), (3.8, .4, 6), .6, "folds"); b("sack", (-1.2, .4, .6), (1.6, 2.6, 3.2), .5)
    return s.done("#thing")


# ---- the poses ---- (rig.py: part() says how a limb is written)

FWD, UP, DOWN = "fwd", "up", "down"
HILT = (("down", "x", 0), ("fwd", "y", 45))  # the hands meet before the belt
KNEEL = dict(hip=(0, -6, 2), ll=("fwd", "down"), rl=("down", ("back", None, 0, (0, 2, 0))))
POSES = [
    ("standing", "Standing", {}),
    ("waving", "Waving", dict(ra=[("up", "z", -22.5)] * 2, la=[("down", "z", 22.5)] * 2)),
    ("sword_side", "Hand on a Sword", dict(ra=[("down", "x", 22.5)] * 2, props=[("swordrest", "r", "down", None, (0, 0, -1.4))])),
    ("sword_hands", "Both Hands on a Sword", dict(ra=HILT, la=HILT, props=[("swordrest", (8, 0, 3.2))])),
    ("sword_shield", "Sword and Shield", dict(ra=("down", "fwd"), la=("down", "fwd"), props=[("sword", "r"), ("shield", "l")])),
    ("charging", "Charging", dict(ra=("fwd", "fwd"), la=("down", "fwd"), rl=[("down", "x", -22.5)] * 2, ll=[("down", "x", 22.5)] * 2, props=[("sword", "r", "ahead"), ("shield", "l")])),
    ("kneeling_sword", "Kneeling with a Sword", dict(**KNEEL, ra=HILT, la=HILT, head=("x", -22.5), props=[("swordrest", (9.4, 0, 4.4), "down", None, (0, -5, 0))])),
    ("kneeling_flower", "Kneeling with a Flower", dict(**KNEEL, ra=("fwd", "fwd"), props=[("flower", "r")])),
    ("bowing", "Bowing", dict(torso=("x", -45), head=("x", -45), ra=(("down", "x", 22.5), ("in", None, 0, (0, 0, -3))), la=[("down", "x", -45)] * 2)),
    ("pointing", "Pointing", dict(ra=("fwd", "fwd"))),
    ("saluting", "Saluting", dict(ra=(("out", "z", 22.5), ("up", "z", 45)))),
    ("folded", "Arms Folded", dict(ra=(("down", "x", 22.5), ("in", None, 0, (1, 0, -2.6))), la=(("down", "x", 22.5), ("in", None, 0, (1, -1.6, -2.2))))),
    ("hips", "Hands on Hips", dict(ra=(("down", "z", 45), ("down", "z", -45)), la=(("down", "z", 45), ("down", "z", -45)))),
    ("cheering", "Cheering", dict(ra=[("up", "z", -22.5)] * 2, la=[("up", "z", -22.5)] * 2)),
    ("thinking", "Thinking", dict(ra=(("down", "x", 45), ("up", "z", 45)), la=(("down", "x", 22.5), ("in", None, 0, (1, -1, -2.2))))),
    ("praying", "Praying", dict(ra=(("down", "x", 45), ("up", "z", 45)), la=(("down", "x", 45), ("up", "z", 45)), head=("x", -22.5))),
    ("dancing", "Dancing", dict(ra=[("up", "z", -22.5)] * 2, la=(("down", "z", 45), ("down", "z", -45)), rl=[("down", "z", 22.5)] * 2)),
    ("striding", "Striding", dict(ra=[("down", "x", 22.5)] * 2, la=[("down", "x", -22.5)] * 2, rl=[("down", "x", -22.5)] * 2, ll=[("down", "x", 22.5)] * 2)),
    ("sitting", "Sitting (on an Edge)", dict(hip=(0, -10, 0), rl=("fwd", "down"), ll=("fwd", "down"), ra=[("down", "x", 22.5)] * 2, la=[("down", "x", 22.5)] * 2)),
    ("resting", "Sitting on the Ground", dict(hip=(0, -10, 2), rl=(("fwd", "y", -22.5),) * 2, ll=(("fwd", "y", -22.5),) * 2, ra=[("down", "x", -22.5)] * 2, la=[("down", "x", -22.5)] * 2)),
    ("lying", "Lying in State", dict(ra=HILT, la=HILT, lying=True, props=[("swordrest", (8, 0, 3.2))])),
    ("reading", "Reading", dict(ra=("down", ("fwd", "y", 22.5)), la=("down", ("fwd", "y", 22.5)), head=("x", -22.5), props=[("book", "both", "down", ("x", 22.5), (0, 2.4, -.6))])),
    ("lantern", "Holding a Lantern", dict(ra=("fwd", "fwd"), props=[("lantern", "r", "down", None, (0, -2, 0))])),
    ("torch", "Holding up a Torch", dict(ra=("fwd", "up"), props=[("torch", "r")])),
    ("spear", "With a Spear", dict(ra=("down", "fwd"), props=[("spear", "r")])),
    ("banner", "Banner Bearer", dict(ra=("down", "fwd"), la=(("down", "z", 45), ("down", "z", -45)), props=[("banner", "r")])),
    ("staff", "With a Staff", dict(ra=("down", "fwd"), props=[("staff", "r")])),
    ("archer", "Drawing a Bow", dict(la=(("fwd", "y", 22.5),) * 2, ra=("out", ("in", None, 0, (0, 0, -3.4))), props=[("bow", "l"), ("arrow", "l", "ahead", None, (0, 0, 3))])),
    ("pickaxe", "With a Pickaxe", dict(ra=("down", "fwd"), la=(("down", "z", 45), ("down", "z", -45)), props=[("pickaxe", "r")])),
    ("axe", "With an Axe", dict(ra=("down", "fwd"), la=(("down", "z", 45), ("down", "z", -45)), props=[("axe", "r")])),
    ("hayfork", "With a Hayfork", dict(ra=("down", "fwd"), props=[("hayfork", "r")])),
    ("fishing", "Fishing", dict(ra=("down", "fwd"), la=("down", ("fwd", "y", 45)), props=[("rod", "r", "down", ("x", -45))])),
    ("basket", "Carrying Bread", dict(ra=("down", "fwd"), la=("down", "fwd"), props=[("basket", "both", "down", None, (0, 1, -1))])),
    ("cat", "Holding a Cat", dict(ra=("down", ("fwd", "y", 45)), la=("down", ("fwd", "y", 45)), props=[("cat", "both", "down", None, (.6, 1.8, 0))])),
    ("toasting", "Raising a Mug", dict(ra=("fwd", "up"), la=(("down", "z", 45), ("down", "z", -45)), props=[("mug", "r")])),
    ("lute", "Playing a Lute", dict(ra=(("down", "x", 22.5), ("in", None, 0, (1, -1, -2.6))), la=("down", ("fwd", "y", 22.5)), props=[("lute", (9, 16, 2.6), "down", ("z", 45))])),
]
FIGURES = [*((n, t, lambda n=n: (player(n), Image.open(STONE / f"{n}.png")), SCALE) for n, t in PLAYERS.items()),
           ("knight", "Knight", knight, SCALE), ("guard", "Guard", guard, SCALE), ("villager", "Villager", lambda: villager("villager"), SCALE), ("farmer", "Farmer", lambda: villager("farmer"), SCALE),
           ("goodwife", "Goodwife", lambda: villager("goodwife"), SCALE), ("elder", "Village Elder", lambda: villager("elder"), SCALE), ("child", "Child", lambda: villager("child"), SCALE * .62)]
DISPLAY = {
    "gui": {"rotation": [20, 205, 0], "translation": [0, -3.5, 0], "scale": [.47, .47, .47]}, "ground": {"translation": [0, 2, 0], "scale": [.3, .3, .3]},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, -4, 0], "scale": [.5, .5, .5]}, "thirdperson_righthand": {"rotation": [60, 45, 0], "translation": [0, 1, 1], "scale": [.3, .3, .3]},
    "firstperson_righthand": {"rotation": [0, 200, 0], "translation": [0, -1, 0], "scale": [.35, .35, .35]}}


def seen(image, uv):
    """is anything there? (an empty second layer of a skin isn't worth a piece)"""
    k = image.width / 16; x, y = sorted((uv[0] * k, uv[2] * k)), sorted((uv[1] * k, uv[3] * k))
    return image.crop((int(x[0]), int(y[0]), max(int(x[0]) + 1, round(x[1])), max(int(y[0]) + 1, round(y[1])))).getchannel("A").getextrema()[1] > 127


def build():
    """{(figure, pose): model}, {picture: image}"""
    props, image = things(); pictures, models = {"things": image}, {}
    for name, _, make, scale in FIGURES:
        fig, pictures[name] = make()
        for pose, _, how in POSES:
            try: parts = [p.element(scale) for p in posed(fig, how, props)]
            except (AssertionError, ValueError, StopIteration) as e: sys.exit(f"{name} {pose}: {e!r}")
            for e in parts: e["faces"] = {k: f for k, f in e["faces"].items() if seen(pictures[name if f["texture"] == "#skin" else "things"], f["uv"])}
            parts = [e for e in parts if e["faces"]]
            models[name, pose] = {"parent": "fotf:block/statue/base", "textures": {"skin": f"fotf:block/statue/{name}"}, "elements": parts}
    return models, pictures


def main():
    for arg in sys.argv[1:]:
        name, _, src = arg.partition("="); skin = Image.open(src)
        if skin.size != (64, 64): sys.exit(f"{src}: needs a 64x64 skin")
        stone(skin, name == "herobrine").save(STONE / f"{name}.png")
    models, pictures = build()
    dump = lambda d: json.dumps(d, separators=(",", ":"))
    files = {"pack.mcmeta": dump({"pack": {"pack_format": 15, "description": "The statues of Reece (tools/statues)"}}),
             "assets/fotf/models/block/statue/base.json": dump({"parent": "minecraft:block/block", "ambientocclusion": False, "render_type": "minecraft:cutout",
                 "textures": {"thing": "fotf:block/statue/things", "particle": "minecraft:block/stone"}, "display": DISPLAY})}
    for (name, pose), m in models.items(): files[f"assets/fotf/models/block/statue/{name}_{pose}.json"] = dump(m)
    for name, image in pictures.items():
        raw = io.BytesIO(); image.save(raw, "PNG"); files[f"assets/fotf/textures/block/statue/{name}.png"] = raw.getvalue()
    with zipfile.ZipFile(PACK / "config/paxi/resourcepacks/reece-statues.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(files): z.writestr(zipfile.ZipInfo(path, (2027, 1, 1, 0, 0, 0)), files[path], zipfile.ZIP_DEFLATED)
    model = lambda f, p: f"fotf:block/statue/{FIGURES[f][0]}_{POSES[p][0]}"
    each = [(f, p) for f in range(len(FIGURES)) for p in range(len(POSES))]
    save = lambda path, text: (path.parent.mkdir(parents=True, exist_ok=True), path.write_text(text + "\n", encoding="utf-8", newline="\n"))
    save(ASSETS / "blockstates/statue.json", dump({"variants": {f"facing={w},figure={f},pose={p}": {"model": model(f, p), **({"y": y} if y else {})} for f, p in each for w, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}}))
    save(ASSETS / "models/item/statue.json", dump({"parent": model(2, 0), "overrides": [{"predicate": {"custom_model_data": f * 100 + p + 1}, "model": model(f, p)} for f, p in each]}))
    save(PACK / "kubejs/startup_scripts/statue_list.js", "// written by tools/statues/make_statues.py\nglobal.STATUE_FIGURES = " + json.dumps([t for _, t, _, _ in FIGURES]) + "\nglobal.STATUE_POSES = " + json.dumps([t for _, t, _ in POSES]))
    print(len(FIGURES), "figures,", len(POSES), "poses,", sum(len(m["elements"]) for m in models.values()) // len(models), "pieces each")


if __name__ == "__main__": main()
