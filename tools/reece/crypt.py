"""The crypt under Reece's church, where Sister Agathe is (Dylan, 2027-01-01: "I just wanted to expand the room with sister agathe").

    python tools/reece/crypt.py GRID.pkl PLAN.pkl      GRID: what sewer_grid.py read; PLAN: {(x, y, z): block state}, signs and the book

One hall where her small room was, three steps deeper, so that it fits under the houses and the graves around the church: six high under the
church itself, four beside it. The steps from the hatch come down at its east end, the altar is at the west end, the first two of Reece lie between,
and every family has a place in the long walls. In the south aisle a flagstone gives way to a ladder into Fountain Street's tunnel.
(The first try lay below that, far too large, with galleries under it: gone again, apart from this hall.)
DOOR and CALM go into kubejs/data/fotf/reece/sewer.json along with the sewer's own (sewer.py)."""
import json
import pickle
import random
import sys
from collections import Counter

F = 58  # where one stands
X1, Z1, X2, Z2 = 3363, -4106, 3379, -4096; MID = -4101; PIERS = (3368, 3372, 3376)
church = lambda x, z: 3371 <= x <= 3379 and -4103 <= z <= -4099  # inside its foundations: up to its floor
CALM = [[x, z] for x in range(X1 >> 3, (X2 >> 3) + 1) for z in range(Z1 >> 3, (Z2 >> 3) + 1)]
STONE = (3371, F - 1, -4097)
DOOR = {"name": "church crypt", "cells": [[*STONE, "minecraft:cracked_stone_bricks"]], "knock": [list(STONE), [3372, F + 1, -4095]], "flat": True}
STATUE = {"caped": 14, "goodwife": 9, "elder": 10}
LYING, PRAYING = 20, 15
FAMILIES = [("south", 3378, ("Thatcher", "Under a roof", "that won't leak"), ("Harrow", "Turned the field,", "then lay in it")),
            ("south", 3374, ("Alder", "Tall while they", "stood"), ("Fenn", "Knew the marsh.", "It knew them")),
            ("south", 3370, ("Lindley", "Said little.", "Meant all of it"), ("Barrow", "Well named, as", "it turned out")),
            ("south", 3366, ("Moss", "Slow to come,", "slow to leave"), ("Reed", "Bent, and never", "broke")),
            ("north", 3378, ("Wickham", "Three to a room,", "even now"), ("Marsh", "Mind your feet", "")),
            ("north", 3374, ("Flint", "Struck once.", "Lit the house"), ("Greenwood", "Bring no flowers.", "Plant something")),
            ("north", 3366, ("Barley", "There's bread", "in the morning"), ("Appleby", "Not far from", "the tree")),
            ("north", 3370, ("The Watch", "Off duty"), ("Strangers", "No name given.", "Welcome anyway"))]
BOOK = ["The Count of the Crypt\n\nKept by whoever keeps the keys.\n\nIf you can read this you've a light. Leave it burning for the next one.",
        "First came two, by water, with a goat. The goat isn't buried here. It wandered off and did very well.\n\nAfter them, every name on these walls."]


class Crypt:
    def __init__(self, grid):
        self.X0, self.Y0, self.Z0, self.G, self.N = pickle.load(open(grid, "rb")); self.r = random.Random("crypt"); self.put, self.nbt = {}, {}
    def was(self, x, y, z): return self.N[self.G[y - self.Y0, z - self.Z0, x - self.X0]].replace("minecraft:", "")
    def set(self, x, y, z, b, nbt=None):
        self.put[x, y, z] = b() if callable(b) else b
        if nbt: self.nbt[x, y, z] = nbt
        else: self.nbt.pop((x, y, z), None)
    def fill(self, x1, y1, z1, x2, y2, z2, b):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1): self.set(x, y, z, b)
    def brick(self): t = self.r.random(); return "mossy_stone_bricks" if t < .12 else "cracked_stone_bricks" if t < .22 else "stone_bricks"
    def sign(self, x, y, z, facing, *lines, wood="dark_oak", glow=False):
        text = ",".join("'" + json.dumps({"text": l}, ensure_ascii=False).replace("\\", "\\\\").replace("'", "\\'") + "'" for l in (list(lines) + [""] * 4)[:4])
        self.set(x, y, z, f"{wood}_wall_sign[facing={facing}]", "{front_text:{color:\"%s\",has_glowing_text:0b,messages:[%s]}}" % ("white" if wood == "dark_oak" else "black", text))
    def statue(self, x, y, z, facing, who, pose): self.set(x, y, z, f"fotf:statue[facing={facing},figure={STATUE[who]},pose={pose}]")
    def candle(self, x, y, z, n=2, facing="north"): self.set(x, y, z, f"supplementaries:candle_holder[face=floor,facing={facing},candles={n},lit=true]")

    def hall(self):
        for x in range(X1 - 1, X2 + 2):
            for z in range(Z1 - 1, Z2 + 2):
                rim = x in (X1 - 1, X2 + 1) or z in (Z1 - 1, Z2 + 1)
                self.set(x, F - 1, z, self.brick if rim else self.r.choice(["stone_bricks"] * 3 + ["andesite", "cracked_stone_bricks", "stone"]) if abs(z - MID) > 1 else "polished_andesite")
                for y in range(F, F + 4): self.set(x, y, z, self.brick if rim else "air")
                # the roof: bricks beside the church; its own foundations stay, as beams
                if not (3370 <= x <= 3380 and -4104 <= z <= -4098): self.set(x, F + 4, z, self.brick)
                elif church(x, z): self.set(x, F + 4, z, "air")
        # the steps from the hatch: as they were, and three more
        for p in [p for p in self.put if p[0] == 3380 and -4102 <= p[2] <= -4100 and p[1] >= F + 3]: del self.put[p]
        self.set(3380, F + 2, -4102, "cobblestone"); self.set(3380, 61, -4101, "cobblestone_stairs[facing=south]"); self.set(3380, 62, -4100, "cobblestone_stairs[facing=south]")
        for k in range(3):
            self.fill(3379 - k, F - 1, -4103, 3379 - k, F + 2 - k, -4101, "stone_bricks"); self.fill(3379 - k, F + 2 - k, -4103, 3379 - k, F + 2 - k, -4101, "stone_brick_stairs[facing=east]")
        # piers under the church's walls, arches between them and across
        for z, out in ((MID - 3, -1), (MID + 3, 1)):
            for x in PIERS:
                self.fill(x, F, z, x, F + 3, z, "stone_bricks"); self.set(x, F, z, "chiseled_stone_bricks"); self.set(x, F + 3, z, "chiseled_stone_bricks")
                for d, f in ((-1, "east"), (1, "west")): self.set(x + d, F + 3, z, f"stone_brick_stairs[facing={f},half=top]")
                self.set(x, F + 3, z + out, f"stone_brick_stairs[facing={'south' if out < 0 else 'north'},half=top]")
        for x in PIERS[1:]:
            self.set(x, F + 5, MID - 2, "stone_brick_stairs[facing=north,half=top]"); self.set(x, F + 5, MID + 2, "stone_brick_stairs[facing=south,half=top]"); self.fill(x, F + 5, MID - 1, x, F + 5, MID + 1, "stone_brick_slab[type=top]")
            self.set(x, F + 5, MID, "stone_bricks"); self.set(x, F + 4, MID, "soul_lantern[hanging=true]")
        self.set(3368, F + 3, MID, "soul_lantern[hanging=true]")
        # the families, in the long walls
        for side, x, low, high in FAMILIES:
            d = 1 if side == "south" else -1; w = Z2 + 1 if d > 0 else Z1 - 1; face = "north" if d > 0 else "south"
            self.fill(x - 1, F - 1, w + d, x + 1, F + 3, w + d, self.brick)
            for y, (name, *words) in ((F, low), (F + 2, high)):
                what = ["supplementaries:urn", "supplementaries:urn", "skeleton_skull[rotation=%d]" % (0 if d > 0 else 8), "potted_white_tulip", "potted_lily_of_the_valley", "potted_fern"]; self.r.shuffle(what)
                self.set(x - 1, y, w, what[0]); self.candle(x, y, w, self.r.choice([1, 2, 3]), facing=face); self.set(x + 1, y, w, what[1])
                self.fill(x - 1, y + 1, w, x + 1, y + 1, w, "stone_bricks"); self.sign(x, y + 1, w - d, face, name.upper(), *words)
        for x in PIERS:
            for w in (Z1 - 1, Z2 + 1): self.fill(x, F, w, x, F + 3, w, "polished_andesite")
        # the first two
        self.fill(3372, F, MID - 1, 3374, F, MID + 1, "polished_andesite"); self.set(3372, F, MID, "chiseled_stone_bricks"); self.set(3374, F, MID, "chiseled_stone_bricks")
        self.statue(3373, F + 1, MID - 1, "west", "caped", LYING); self.statue(3373, F + 1, MID + 1, "west", "goodwife", LYING)
        for x in (3372, 3374): self.candle(x, F + 1, MID, 3)
        self.sign(3375, F, MID, "east", "THE FIRST TWO", "They came by", "water, and they", "stayed")
        # the altar, on a step, and one who prays behind it
        self.fill(3363, F, MID - 3, 3365, F, MID + 3, "polished_andesite")
        for z in range(MID - 3, MID + 4): self.set(3366, F, z, "stone_brick_stairs[facing=west]")
        self.fill(3364, F + 1, MID - 1, 3364, F + 1, MID + 1, "smooth_stone_slab[type=double]"); self.fill(3364, F + 2, MID - 1, 3364, F + 2, MID + 1, "white_carpet"); self.candle(3364, F + 2, MID - 1, 3, facing="east"); self.candle(3364, F + 2, MID + 1, 3, facing="east")
        self.fill(3361, F, MID - 1, 3361, F + 4, MID + 1, self.brick); self.set(3362, F + 1, MID, "chiseled_stone_bricks"); self.statue(3362, F + 2, MID, "east", "elder", PRAYING); self.set(3362, F + 3, MID, "air")
        for z in (MID - 2, MID + 2): self.set(3363, F + 2, z, "supplementaries:sconce_wall_soul[facing=east,lit=true]")
        pages = ",".join("'" + json.dumps({"text": p}).replace("\\", "\\\\").replace("'", "\\'") + "'" for p in BOOK)
        self.set(3365, F + 1, MID + 3, "lectern[facing=east,has_book=true]", '{Page:0,Book:{id:"minecraft:written_book",Count:1b,tag:{title:"The Count of the Crypt",author:"the keeper of the keys",pages:[%s]}}}' % pages)
        del self.put[3363, F + 4, -4095]  # the sill of the house next door
        # the flagstone, the ladder, and the gap into the tunnel; the mark is in the wall beside it
        x, y, z = STONE
        self.fill(x, 52, z - 1, x + 1, y - 1, z + 1, self.brick); self.fill(x, 53, z, x, y - 1, z, "ladder[facing=west]"); self.set(x, y, z, "cracked_stone_bricks"); self.set(*DOOR["knock"][1], "chiseled_stone_bricks")


if __name__ == "__main__":
    c = Crypt(sys.argv[1]); c.hall(); print(len(c.put), Counter(b.split("[")[0] for b in c.put.values()).most_common(8))
    pickle.dump({"put": c.put, "nbt": c.nbt}, open(sys.argv[2], "wb"))
