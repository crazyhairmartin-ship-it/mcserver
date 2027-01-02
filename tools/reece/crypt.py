"""The crypt under Reece's church, where Sister Agathe is (Dylan, 2027-01-01: "I just wanted to expand the room with sister agathe").

    python tools/reece/crypt.py GRID.pkl PLAN.pkl      GRID: what sewer_grid.py read; PLAN: {(x, y, z): block state}, signs and the book

First one hall, three steps deeper than her room (git history, c3bf772). Dylan then built stairs that end two blocks higher, took the signs
down and opened the room under the church: "redesign it slightly higher up". So this reads the hall as it stood (GRID) and raises it: the floor to
y 59, four high under the church with a coved edge, half slabs over the aisles and the west end; the upper row of places in the walls stays.
Never run it again on a newer grid without looking: what Dylan built (stairs, lanterns) is not in here.
DOOR and CALM go into kubejs/data/fotf/reece/sewer.json along with the sewer's own (sewer.py)."""
import json
import pickle
import random
import sys
from collections import Counter

F = 60  # where one stands
X1, Z1, X2, Z2 = 3363, -4106, 3379, -4096; MID = -4101; PIERS = (3368, 3372, 3376)
church = lambda x, z: 3371 <= x <= 3379 and -4103 <= z <= -4099  # inside its foundations: up to its floor
CALM = [[x, z] for x in range(X1 >> 3, (X2 >> 3) + 1) for z in range(Z1 >> 3, (Z2 >> 3) + 1)]
STONE = (3363, F - 1, MID)  # the floor between the altar and who prays behind it: touch the statue (or, from the ladder, the stone itself)
DOOR = {"name": "church crypt", "cells": [[*STONE, "minecraft:polished_andesite"]], "knock": [[3362, F, MID], list(STONE)], "flat": True}
STATUE = {"caped": 14, "goodwife": 9}
LYING = 20
BOOK = ["The Count of the Crypt\n\nKept by whoever keeps the keys.\n\nIf you can read this you've a light. Leave it burning for the next one.",
        "First came two, by water, with a goat. The goat isn't buried here. It wandered off and did very well.\n\nAfter them, every name in these walls."]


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
    def statue(self, x, y, z, facing, who, pose): self.set(x, y, z, f"fotf:statue[facing={facing},figure={STATUE[who]},pose={pose}]")
    def candle(self, x, y, z, n=2, facing="north"): self.set(x, y, z, f"supplementaries:candle_holder[face=floor,facing={facing},candles={n},lit=true]")

    def hall(self):
        nave = lambda x, z: 3371 <= x <= 3379 and -4104 <= z <= -4098  # under the church
        for x in range(X1, X2 + 1):
            for z in range(Z1, Z2 + 1):
                self.set(x, F - 2, z, "stone_bricks")
                self.set(x, F - 1, z, self.r.choice(["stone_bricks"] * 3 + ["andesite", "cracked_stone_bricks", "stone"]) if abs(z - MID) > 1 else "polished_andesite")
                if x < 3378 or z != MID: self.fill(x, F, z, x, F + 1, z, "air")
                if not nave(x, z): self.set(x, F + 2, z, "stone_brick_stairs[facing=west,half=top]" if x == 3370 and -4104 <= z <= -4098 else "stone_brick_slab[type=top]")
        self.set(3379, F, MID, "stone_bricks")  # under Dylan's stairs
        # the lower row of places in the long walls is under the floor now
        for w in (Z1 - 1, Z2 + 1): self.fill(X1, F - 2, w, X2, F - 1, w, self.brick)
        # the nave: four high, its edge coved
        for z, f in ((-4104, "north"), (-4098, "south")):
            for x in range(3371, 3380): self.set(x, F + 2, z, "air"); self.set(x, F + 3, z, f"stone_brick_stairs[facing={f},half=top]")
        for z in (-4103, -4102, -4101, -4100, -4099): self.set(3371, F + 3, z, "stone_brick_stairs[facing=west,half=top]")
        # piers
        for z in (-4104, -4098):
            for x in PIERS:
                top = F + 3 if nave(x, z) else F + 2
                self.fill(x, F, z, x, top, z, "stone_bricks"); self.set(x, F, z, "chiseled_stone_bricks")
        for x in (3368, 3376):
            self.set(x, F + 1, Z1, "supplementaries:sconce_wall_soul[facing=south,lit=true]"); self.set(x, F + 1, Z2, "supplementaries:sconce_wall_soul[facing=north,lit=true]")
        # the first two
        self.fill(3372, F, MID - 1, 3374, F, MID + 1, "polished_andesite"); self.set(3372, F, MID, "chiseled_stone_bricks"); self.set(3374, F, MID, "chiseled_stone_bricks")
        self.statue(3373, F + 1, MID - 1, "west", "caped", LYING); self.statue(3373, F + 1, MID + 1, "west", "goodwife", LYING)
        for x in (3372, 3374): self.candle(x, F + 1, MID, 3)
        # the altar; who prays behind it stands where they stood
        self.fill(3364, F, MID - 1, 3364, F, MID + 1, "smooth_stone_slab[type=double]"); self.fill(3364, F + 1, MID - 1, 3364, F + 1, MID + 1, "white_carpet")
        for z in (MID - 1, MID + 1): self.candle(3364, F + 1, z, 3, facing="east")
        for z in (MID - 2, MID + 2): self.set(3363, F + 1, z, "supplementaries:sconce_wall_soul[facing=east,lit=true]")
        pages = ",".join("'" + json.dumps({"text": p}).replace("\\", "\\\\").replace("'", "\\'") + "'" for p in BOOK)
        self.set(3365, F, MID + 3, "lectern[facing=east,has_book=true]", '{Page:0,Book:{id:"minecraft:written_book",Count:1b,tag:{title:"The Count of the Crypt",author:"the keeper of the keys",pages:[%s]}}}' % pages)
        self.passage()

    def passage(self):
        """down behind the altar, a step east (the coin makers' wall is right below), down again and out behind the vines of Fountain Street's tunnel"""
        x, y, z = STONE
        self.fill(x, y - 2, z, x, y - 1, z, "ladder[facing=east]"); self.fill(x + 1, y - 6, z, x + 1, y - 1, z, "ladder[facing=north]")
        self.fill(x + 2, y - 6, z, x + 2, y - 5, z, "air"); self.set(*STONE, "polished_andesite")
        # where it was at first, in the south aisle: closed
        self.fill(3371, 53, -4097, 3371, F - 2, -4097, self.brick); self.set(3371, F - 1, -4097, "stone_bricks"); self.set(3372, F + 1, -4095, "stone_bricks")


if __name__ == "__main__":
    c = Crypt(sys.argv[1]); c.hall(); print(len(c.put), Counter(b.split("[")[0] for b in c.put.values()).most_common(8))
    pickle.dump({"put": c.put, "nbt": c.nbt}, open(sys.argv[2], "wb"))
