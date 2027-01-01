"""Carves the statues that are nobody in particular: knights, guards and townsfolk.

usage: make_folk.py

Writes a model, an item model, a blockstate and a stone texture for each to kubejs/assets/fotf. The list (FOLK) has the same
names as global.STATUE_FOLK in kubejs/startup_scripts/statues.js, which registers the blocks.
Everything is measured in skin pixels: a player is 32 tall, a villager 34. They look north (low z), so their right hand is at high x.
"""
import random
from PIL import Image
from make_statues import OUT, DISPLAY, SCALE, save

TEX = 128
DARK, LIGHT = 84, 190


class Carving:
    def __init__(self, name, scale=SCALE):
        self.name, self.scale = name, scale
        self.rnd = random.Random(name)
        self.elements, self.plots = [], []  # plots: what is painted, before it has a place on the texture

    def put(self, p):
        return [round(8 + (p[0] - 8) * self.scale, 4), round(p[1] * self.scale, 4), round(8 + (p[2] - 8) * self.scale, 4)]

    def box(self, low, high, shade=.6, kind="plain", turn=None, **art):
        """art: north, south, east, west, up = rows of signs over that side as one sees it: 0-9 is a shade, + lighter, - darker"""
        size = [high[i] - low[i] for i in range(3)]
        faces = {}
        for side, (w, h) in {"north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1), "up": (0, 2), "down": (0, 2)}.items():
            w, h = max(1, round(size[w])), max(1, round(size[h]))
            rows = [[self.shade(shade, kind, x, y, w, h, side) for x in range(w)] for y in range(h)]
            for y, line in enumerate(art.get(side, [])):
                for x, sign in enumerate(line):
                    if y < h and x < w and sign != " ":
                        rows[y][x] = int(sign) / 9 if sign.isdigit() else rows[y][x] + (.16 if sign == "+" else -.2)
            faces[side] = len(self.plots)
            self.plots.append(rows)
        e = {"from": self.put(low), "to": self.put(high), "faces": faces}
        if turn:
            axis, angle, origin = turn
            e["rotation"] = {"origin": self.put(origin), "axis": axis, "angle": angle}
        self.elements.append(e)

    def shade(self, base, kind, x, y, w, h, side):
        if kind == "mail":
            return base + (.09 if (x + y) % 2 else -.09)
        if kind == "folds" and side not in ("up", "down"):
            return base + (.08, .02, -.1, .03, .06, -.06)[x % 6] + (.1 if y == h - 1 else 0)
        if kind == "plate":
            return base + (.12 if y == 0 or x == 0 else -.14 if y == h - 1 or x == w - 1 else 0)
        if kind == "hair" and side not in ("up", "down"):
            return base + (.07, -.07, 0, .04, -.05)[(x * 3 + y // 3) % 5]
        if kind == "weave":
            return base + (.1 if (x // 2 + y) % 2 else -.1)
        return base

    def write(self, shape=None):
        image = Image.new("RGBA", (TEX, TEX), (128, 128, 126, 255))
        at, x, y, tall = {}, 0, 0, 0
        for n in sorted(range(len(self.plots)), key=lambda n: -len(self.plots[n])):
            rows = self.plots[n]
            if x + len(rows[0]) > TEX:
                x, y, tall = 0, y + tall, 0
            tall = max(tall, len(rows))
            assert y + tall <= TEX, f"{self.name}: the texture is full"
            at[n] = (x, y, x + len(rows[0]), y + len(rows))
            for j, row in enumerate(rows):
                for i, t in enumerate(row):
                    v = DARK + round(min(1, max(0, t)) * 10) / 10 * (LIGHT - DARK) + self.rnd.choice((-5, -2, 0, 0, 2, 4))
                    image.putpixel((x + i, y + j), (round(v), round(v), round(v * .985), 255))
            x += len(rows[0])
        for e in self.elements:
            e["faces"] = {side: {"uv": [c * 16 / TEX for c in at[n]], "texture": "#skin"} for side, n in e["faces"].items()}
        id_ = f"statue_{self.name}"
        (OUT / "textures/block").mkdir(parents=True, exist_ok=True)
        image.save(OUT / f"textures/block/{id_}.png")
        save(OUT / f"models/block/{id_}.json", {"parent": "minecraft:block/block", "ambientocclusion": False,
             "textures": {"skin": f"fotf:block/{id_}", "particle": "minecraft:block/stone"}, "elements": self.elements, "display": DISPLAY})
        save(OUT / f"models/item/{id_}.json", {"parent": f"fotf:block/{id_}"})
        save(OUT / f"blockstates/{id_}.json", {"variants": {f"facing={f}": {"model": f"fotf:block/{id_}", **({"y": y} if y else {})}
             for f, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}})
        print(id_, len(self.elements), "pieces, texture filled to", y + tall)


# ---- what several of them have ----

def sword_down(s, x, z, top):
    """point on the ground; top is the height of the guard"""
    s.box((x - 1.1, 0, z - .45), (x + 1.1, top, z + .45), .82, "plate", north=["+-"] * 14, south=["+-"] * 14)
    s.box((x - 4, top, z - .8), (x + 4, top + 1.4, z + .8), .5, "plate")
    s.box((x - .7, top + 1.4, z - .7), (x + .7, top + 6.5, z + .7), .3)
    s.box((x - 1.2, top + 6.5, z - 1.2), (x + 1.2, top + 8.6, z + 1.2), .6, "plate")


def both_hands(s, elbow, reach, shade, kind):
    """the forearms, in to the middle where the hands meet"""
    for side, angle in ((14, 45), (2, -45)):
        s.box((side - 1.7, elbow - 1.7, 8 - reach), (side + 1.7, elbow + 1.7, 9.4), shade, kind, turn=("y", angle, (side, elbow, 8)))


def knight(pose):
    s = Carving(f"knight_{pose}")
    down = 6 if pose == "kneeling" else 0  # how much lower the body is

    def low(y): return y - down
    if pose == "kneeling":
        s.box((3.4, 0, .2), (7.4, 9.6, 4.2), .68, "plate")                      # the shin, upright
        s.box((3.2, 0, -1.4), (7.6, 2, 4.4), .55, "plate")
        s.box((3.4, 5.6, 3), (7.4, 9.6, 10), .68, "plate")
        s.box((3, 6.8, -.5), (7.8, 10.2, 1.8), .85, "plate")                    # the knee
        s.box((8.6, 0, 6), (12.6, 8, 10), .68, "plate")
        s.box((8.6, 0, 9), (12.6, 3.8, 16), .6, "plate")
        s.box((8.2, 0, 5), (13, 3.4, 7.4), .85, "plate")
    else:
        for x in (4, 8):
            s.box((x + .05, 0, 6), (x + 3.95, 12, 10), .68, "plate")
            s.box((x - .2, 0, 4), (x + 4.2, 2, 10.3), .55, "plate")
            s.box((x - .1, 5, 5.2), (x + 4.1, 8, 7), .85, "plate")
    s.box((3.5, low(9), 5.4), (12.5, low(13.4), 10.6), .5, "mail")
    s.box((4, low(12), 6), (12, low(24), 10), .6, "plate")
    s.box((3.8, low(15.5), 5), (12.2, low(23.6), 10.8), .74, "plate",
          north=["   ++   ", "+  ++  +", "   ++   ", "   ++   ", " - ++ - ", "  -++-  ", "   ++   ", "--------"],
          south=["        ", "  ----  ", "   --   ", "   --   ", "   --   ", "        ", "        ", "--------"])
    s.box((3.7, low(13), 5.3), (12.3, low(14.6), 10.7), .32, north=["    9    "])
    for x in (0, 12):
        s.box((x - .5, low(20), 5.2), (x + 4.5, low(24.6), 10.8), .82, "plate", north=["     ", "-----", "     ", "-----"], south=["     ", "-----", "     ", "-----"])
    nod = {"turn": ("x", -22.5, (8, low(24), 8))} if pose == "kneeling" else {}
    helm = ["++++++++", "        ", "-  ++  -", "000++000", "-  ++  -", " 0 ++ 0 ", " 0 ++ 0 ", "---++---"]
    s.box((3.8, low(24), 3.8), (12.2, low(32), 12.2), .72, "plate", north=helm, east=["        ", "        ", "++++++++", "        "], west=["        ", "        ", "++++++++", "        "], **nod)
    s.box((7.1, low(31.5), 4.6), (8.9, low(34), 12.6), .4, "hair", **nod)       # the plume
    s.box((7.1, low(26), 12), (8.9, low(33), 14), .36, "hair", **nod)
    upper = lambda x: s.box((x + .05, low(14), 6), (x + 3.95, low(22), 10), .66, "plate")
    if pose in ("sword", "kneeling"):
        upper(0), upper(12)
        reach = 10 if pose == "kneeling" else 9
        both_hands(s, low(15.6), reach, .68, "plate")
        z = 8 - reach * .7071 - .4
        s.box((6, low(14), z - 1.6), (10, low(17.4), z + 1.8), .55, "plate")
        sword_down(s, 8.4 if pose == "kneeling" else 8, z, low(11))
    else:
        upper(12), upper(0)
        s.box((12.3, 13.6, 1), (15.7, 17, 9.6), .68, "plate")                   # sword up before the shoulder
        s.box((12.1, 13.3, -.4), (15.9, 17.2, 3), .55, "plate")
        s.box((13.3, 11.4, .6), (14.7, 18, 2), .3)
        s.box((12.9, 10, .2), (15.1, 11.8, 2.4), .6, "plate")
        s.box((10.6, 18, .5), (17.4, 19.3, 2.1), .5, "plate")
        s.box((13, 19.3, .85), (15, 32, 1.75), .82, "plate", north=["+-"] * 13, south=["+-"] * 13)
        s.box((13.4, 32, .85), (14.6, 33.6, 1.75), .82)
        s.box((.3, 13.6, 2), (3.7, 17, 9.6), .68, "plate")
        arms = ["999999999", "9   -   9", "9  ---  9", "9 ----- 9", "9   -   9", "9  ---  9", "9 ----- 9", "9   -   9", "9   -   9"]  # a tree, for Reece
        s.box((-2, 12.4, .8), (7, 21.4, 2.2), .5, north=arms)
        s.box((-1, 9.6, .8), (6, 12.4, 2.2), .5, north=["9     9", "9     9", "9999999"])
        s.box((.8, 7.6, .8), (4.2, 9.6, 2.2), .8)
    return s


def guard(pose):
    s = Carving(f"guard_{pose}")
    for x in (4, 8):
        s.box((x + .05, 0, 6), (x + 3.95, 12, 10), .42, "folds")
        s.box((x - .15, 0, 5), (x + 4.15, 5, 10.2), .3, "plate")
    s.box((4, 12, 6), (12, 24, 10), .5, "mail")
    s.box((3.7, 6, 5.5), (12.3, 23.8, 10.5), .7, "folds",                       # the tabard, a tree on the breast
          north=["         ", "         ", "    -    ", "   ---   ", "  -----  ", "   ---   ", "  -----  ", " ------- ", "    -    ", "    -    ", "         ", "         ", "         ", "         ", "         ", "    -    ", "    -    ", "    -    "],
          south=["         "] * 15 + ["    -    "] * 3)
    s.box((3.5, 12, 5.3), (12.5, 13.6, 10.7), .25, north=["    9    "])
    face = ["--------", "-      -", "--4  4--", "-11  11-", "-  --  -", "- ---- -", "-------- ", "--------"]
    s.box((4, 24, 4), (12, 32, 12), .66, "plain", north=face, south=["-+-+-+-+", "+-+-+-+-"] * 4, east=["-+-+-+-", "+-+-+-+"] * 4, west=[" -+-+-+-", " +-+-+-+"] * 4)
    s.box((7.2, 26.4, 3), (8.8, 28.6, 4.2), .74)
    s.box((3.6, 24, 3.7), (12.4, 25.4, 12.3), .45, "mail")                      # the mail coif under the chin
    s.box((1.8, 29.6, 1.8), (14.2, 30.5, 14.2), .78, "plate")                   # kettle hat
    s.box((3.6, 30.5, 3.6), (12.4, 33, 12.4), .74, "plate")
    s.box((5, 33, 5), (11, 34, 11), .7, "plate")
    for x in (0, 12):
        s.box((x - .2, 20.4, 5.6), (x + 4.2, 24.2, 10.4), .58, "plate")
        s.box((x + .05, 14 if x or pose == "lantern" else 12, 6), (x + 3.95, 21, 10), .5, "mail")
    if pose == "spear":
        s.box((12.3, 13.6, 2), (15.7, 17, 9.6), .5, "mail")
        s.box((12.1, 13.3, .6), (15.9, 17.2, 4), .36, "plate")
        s.box((13.4, 0, 1.6), (14.6, 29, 2.8), .4)
        s.box((13, 28, 1.2), (15, 29.4, 3.2), .55)
        s.box((12.9, 29.4, 1.8), (15.1, 32.4, 2.6), .85, "plate")
        s.box((13.5, 32.4, 1.8), (14.5, 34, 2.6), .9)
        s.box((-.4, 12, 7), (.2, 14, 9), .4)
        s.box((-1.6, 5, 3.6), (-.3, 15, 12.4), .55, "plate", west=["99999999 ", "9      9 ", "9  ++  9 ", "9 +  + 9 ", "9 +  + 9 ", "9  ++  9 ", "9      9 ", "9      9 ", "99999999 "])  # a shield at their side
    else:
        s.box((.3, 17.6, -1), (3.7, 21, 9.6), .5, "mail")                       # the arm straight out
        s.box((.1, 17.4, -2.6), (3.9, 21.2, 1), .36, "plate")
        s.box((1.5, 15.6, -1.6), (2.5, 17.4, -.6), .25)
        s.box((.4, 15, -2.8), (3.6, 15.8, .4), .35, "plate")
        s.box((.1, 10.8, -3.1), (3.9, 15, .7), .95, north=["3993", "3993", "3993", "3333"], south=["3993", "3993", "3993", "3333"], east=["3993", "3993", "3993", "3333"], west=["3993", "3993", "3993", "3333"])
        s.box((-.2, 10, -3.4), (4.2, 10.8, 1), .35, "plate")
        s.box((12.3, 13.6, 4), (15.7, 17, 9.6), .5, "mail")                     # the other hand on the sword at the belt
        s.box((12.1, 13.3, 2.8), (15.9, 17.2, 5.6), .36, "plate")
        s.box((13.3, 12.6, 4.2), (14.7, 14, 9), .3)
        s.box((11.4, 12.4, 9), (16.6, 14.2, 10), .55, "plate")
        s.box((13.1, 3, 8.6), (14.9, 15, 10.4), .3, "plate", turn=("x", -22.5, (14, 13, 9.5)))
    return s


def villager(pose):
    small = pose == "child"
    s = Carving(f"villager_{pose}", SCALE * .62 if small else SCALE)
    robe = {"folded": .52, "farmer": .6, "basket": .66, "elder": .46, "child": .58}[pose]
    for x in (4, 8):
        s.box((x + .05, 0, 6), (x + 3.95, 5, 10), .3)
        s.box((x - .1, 0, 4.9), (x + 4.1, 2, 10.1), .24, "plate")
    hem = 9 if small or pose == "farmer" else 3
    if hem > 3:
        for x in (4, 8):
            s.box((x + .05, 4, 6), (x + 3.95, 12, 10), .4, "folds")
    s.box((3.6, hem, 4.6), (12.4, 24.1, 11.4), robe, "folds", south=["++++++++ "])
    s.box((3.4, 12, 4.4), (12.6, 13.4, 11.6), .25, north=["    8    "])
    s.box((5.6, 20.4, 4.3), (10.4, 24, 5), robe + .2, north=["+   +", " + + ", "  +  "])
    if pose in ("basket",):
        s.box((4.6, 5, 4.2), (11.4, 12.2, 4.8), .88, "folds")                   # an apron
    brow = {"elder": "88888888", "folded": "22222222"}.get(pose, " 333333 ")
    face = ["        ", "        ", "        ", "        ", brow, " 92  29 ", "        ", "        ", "  ----  ", "        "]
    hair = {"folded": .28, "farmer": .4, "basket": .5, "elder": .85, "child": .36}[pose]
    s.box((4, 24, 4), (12, 34, 12), .68, north=face, south=["        "] * 10)
    s.box((7, 23, 2), (9, 27, 4.1), .74, "plate")
    if pose == "elder":
        s.box((3.7, 27, 7), (12.3, 31, 12.3), hair, "hair")
        s.box((4.4, 18, 3), (11.6, 26, 5), hair, "hair", north=["       ", "  ---  "])
        s.box((5.6, 15, 3.3), (10.4, 18, 4.8), hair, "hair")
    elif pose == "basket":                                                      # a kerchief, knotted behind
        s.box((3.5, 30.4, 3.5), (12.5, 34.1, 12.5), .86, "folds")
        s.box((3.5, 23.6, 6.4), (12.5, 30.4, 12.5), .86, "folds")
        s.box((6, 21, 12), (10, 25, 13), .8, "folds")
    else:
        s.box((3.6, 31, 3.6), (12.4, 34.1, 12.4), hair, "hair", north=["         ", "         ", "- -- - --"])
        s.box((3.6, 26, 7.6), (12.4, 31, 12.4), hair, "hair")
    if pose == "farmer":
        s.box((.6, 31, .6), (15.4, 31.9, 15.4), .84, "weave")
        s.box((3.4, 31.9, 3.4), (12.6, 34.1, 12.6), .8, "weave")
    if pose == "folded":
        turn = ("x", 45, (8, 21, 7))
        for x in (0, 12):
            s.box((x + .05, 15, 5), (x + 3.95, 23, 9), robe + .06, "folds", turn=turn)
        s.box((4, 15, 5), (12, 19, 9), robe + .1, "plain", turn=turn, north=["+      +", "-      -", "-      -", "+      +"])
        return s
    for x in (0, 12):
        s.box((x + .05, 14, 6), (x + 3.95, 24, 10), robe + .05, "folds")
    hand = lambda x, z, y=15.4: s.box((x + .4, y - 1.6, z), (x + 3.6, y + 1.6, z + 2.6), .72)
    sleeve = lambda x, z: s.box((x + .1, 13.4, z), (x + 3.9, 17.4, 9.8), robe + .08, "plain")
    if pose == "farmer":
        sleeve(12, 3.4), hand(12, .9)
        s.box((13.4, 0, 1.4), (14.6, 26, 2.6), .4)                              # a hayfork
        s.box((11.4, 26, 1.4), (16.6, 27.2, 2.6), .5)
        for x in (11.4, 13.5, 15.6):
            s.box((x, 27.2, 1.5), (x + 1, 33, 2.5), .75)
        sleeve(0, 3.4), hand(0, .9)
        s.box((.2, 8, -1.4), (3.8, 14, 2), .66, "hair")                         # and a sheaf
        s.box((-.1, 14, -1.7), (4.1, 15.4, 2.3), .35)
        s.box((-.8, 15.4, -2.4), (4.8, 22, 3), .8, "hair", north=["+ + + ", " + + +", "-+ -+ "], up=["+-+-+", "-+-+-", "+-+-+", "-+-+-", "+-+-+"])
    elif pose == "basket":
        sleeve(12, 2), sleeve(0, 2)
        hand(12, -.4, 14.6), hand(0, -.4, 14.6)
        s.box((2.6, 11, -3.4), (13.4, 16, 3.6), .5, "weave", north=["+" * 11], up=["1" * 11] * 7)
        for x, z, dark in ((4, -2.4, .78), (7.2, -2.6, .7), (10.2, -2.2, .8), (5.4, .4, .72), (8.8, .5, .8)):
            s.box((x - .6, 15.6, z), (x + 2, 17.6, z + 2.6), dark, "plate")     # bread
    elif pose == "elder":
        sleeve(12, 3), hand(12, .6)
        s.box((13.3, 0, 1.2), (14.7, 28, 2.6), .36)
        s.box((12.4, 28, .3), (15.6, 31.2, 3.5), .6, "plate")
        s.box((.2, 11.8, 6.4), (3.8, 14, 9.6), .72)
    else:  # the child holds up a flower
        s.box((12.2, 14.4, 1), (15.8, 17.6, 9.8), robe + .08), hand(12, -1.4, 16)
        s.box((13.5, 13, -.8), (14.5, 24, .2), .4)
        s.box((11.8, 24, -1), (16.2, 28, .4), .9, "plate", north=["- - ", " 22 ", " 22 ", "- - "])
        s.box((.2, 11.8, 6.4), (3.8, 14, 9.6), .72)
    return s


FOLK = [knight("sword"), knight("shield"), knight("kneeling"), guard("spear"), guard("lantern"),
        villager("folded"), villager("farmer"), villager("basket"), villager("elder"), villager("child")]

if __name__ == "__main__":
    for one in FOLK:
        one.write()
