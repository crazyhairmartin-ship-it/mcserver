"""The sewer under Reece, and what goes on down there (Dylan, 2027-01-01: "follow the road plan like a real sewer and have seedy operations,
hidden entrances, some parts that lead to danger and a few sewer gators"; "a spider cave by the pens I'd like it to run into, holes into caves").

    python tools/reece/sewer.py GRID.pkl PLAN.pkl      works it out: {(x, y, z): block state}, chests, signs, doors; says what is in the way

Under the big streets a main: a channel three wide and two deep with a walk on either side. Under the others a drain: a gutter with a walk on
either side. F is the height one stands at, everywhere. Doors that open by a knock, gators, rats and the folk: kubejs/server_scripts/under_reece.js.
"""
import pickle
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import crypt, ridge_cave
import sewer_east

F = 53
MAINS = {
    "High Street": [(3382, -4167), (3511, -4167), (3511, -4171), (3530, -4171)], "East Road": [(3530, -4171), (3530, -4189), (3600, -4189)],
    "Fountain Street": [(3382, -4167), (3382, -4125), (3380, -4125), (3380, -4116), (3368, -4116), (3368, -4087)], "Long Street": [(3328, -4087), (3424, -4087)],
    "Carter Street": [(3404, -4138), (3459, -4138), (3459, -4140), (3500, -4140)], "Lake Street": [(3412, -4138), (3412, -4122), (3416, -4122), (3416, -4087)],
}
DRAINS = {
    "Sawmill Lane": [(3326, -4157), (3374, -4157), (3374, -4167), (3382, -4167)], "Oak Street": [(3326, -4162), (3326, -4142), (3328, -4142), (3328, -4067)],
    "Elder Street": [(3349, -4144), (3349, -4065)], "Market Street": [(3364, -4146), (3404, -4146)], "Merchant Row": [(3404, -4152), (3480, -4152)],
    "North Street": [(3404, -4196), (3404, -4138)], "Guild Street": [(3388, -4196), (3440, -4196)], "Forge Street": [(3388, -4196), (3388, -4167)],
    "Weaver Street": [(3422, -4196), (3422, -4167)], "Manor Row": [(3440, -4196), (3440, -4138)], "Garden Street": [(3459, -4167), (3459, -4140)],
    "Copperpot Lane": [(3474, -4140), (3474, -4124)], "Barn Street": [(3500, -4167), (3500, -4124)], "Shore Street": [(3328, -4067), (3349, -4067), (3349, -4065), (3367, -4065), (3367, -4069), (3419, -4069)],
    "Castle Street": [(3368, -4087), (3368, -4069)], "Old Lane": [(3314, -4109), (3368, -4109)], "School Lane": [(3380, -4116), (3400, -4116), (3404, -4122), (3412, -4122)],
    "Thistle Way": [(3600, -4189), (3600, -4218)],
    # the old works: dark, half fallen in
    "Westridge Lane": [(3326, -4142), (3288, -4142)], "West Road": [(3288, -4142), (3288, -4103)], "Miners' Rise": [(3288, -4103), (3312, -4103), (3312, -4109), (3314, -4109)],
    "Hill Lane": [(3306, -4142), (3306, -4120), (3288, -4120)],
}
OLD = (3280, -4150, 3321, -4098)  # x, z to x, z: no lamps in here
CALM = (3336, -4160, 3424, -4064)  # the middle of town: no holes into caves
LAMP = "lantern[hanging=true]"


sewer_east.sewer_MAINS.update(MAINS); sewer_east.sewer_DRAINS.update(DRAINS)
def old(x, z): return OLD[0] <= x <= OLD[2] and OLD[1] <= z <= OLD[3]


class Sewer(sewer_east.East):
    old = staticmethod(old)
    def __init__(self, grid):
        self.X0, self.Y0, self.Z0, self.G, self.N = pickle.load(open(grid, "rb"))
        self.r = random.Random("sewer"); self.put = {}; self.nbt = {}; self.notes = []
        self.doors, self.hatches, self.gators, self.rats, self.folk = [], [], [], [], []; self.gloom = (0, 0, 0, 0); self.posted = []; self.line_sets = [(MAINS, DRAINS)]; self.calm = []

    def was(self, x, y, z): return self.N[self.G[y - self.Y0, z - self.Z0, x - self.X0]]
    def airy(self, x, y, z): return self.was(x, y, z).split("[")[0] in ("minecraft:air", "minecraft:cave_air")
    def set(self, x, y, z, b, nbt=None):
        self.put[x, y, z] = b
        if nbt: self.nbt[x, y, z] = nbt
        else: self.nbt.pop((x, y, z), None)
    def fill(self, x1, y1, z1, x2, y2, z2, b):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1): self.set(x, y, z, b() if callable(b) else b)
    def now(self, x, y, z): return self.put.get((x, y, z)) or self.was(x, y, z)

    def brick(self, x=None, z=None, low=False):
        ruin = x is not None and old(x, z); t = self.r.random()
        moss, crack = (.42, .22) if ruin else (.4, .08) if low else (.2, .1)
        return "mossy_stone_bricks" if t < moss else "cracked_stone_bricks" if t < moss + crack else ("mossy_cobblestone" if ruin else "stone") if t > .955 else "stone_bricks"

    # ---- the tunnels ----
    def tunnels(self):
        near = {}
        for wide, lines in ((3, MAINS), (2, DRAINS)):
            for line in lines.values():
                for (xa, za), (xb, zb) in zip(line, line[1:]):
                    n = max(abs(xb - xa), abs(zb - za))
                    spine, lastz = [], None
                    for i in range(n + 1):
                        x, z = round(xa + (xb - xa) * i / n), round(za + (zb - za) * i / n); spine.append((x, z))
                    for x, z in spine:
                        for dx in range(-wide, wide + 1):
                            for dz in range(-wide, wide + 1):
                                d = max(abs(dx), abs(dz)); k = near.setdefault((x + dx, z + dz), {3: 9, 2: 9}); k[wide] = min(k[wide], d)
        self.near = near
        self.inside = {c for c, k in near.items() if k[3] <= 2 or k[2] <= 1}
        self.channel = {c for c, k in near.items() if k[3] <= 1 or (k[2] == 0 and k[3] > 2)}
        self.deep = {c for c, k in near.items() if k[3] <= 1}
        self.bridge = {c for c, k in near.items() if k[3] == 2 and k[2] == 0}
        for (x, z), k in near.items():
            main = k[3] <= 3; top = F + 4 if main else F + 3
            for y in range(F - 3 if main else F - 2, top + 1): self.set(x, y, z, self.brick(x, z, y <= F))
        for (x, z) in self.inside:
            k = near[x, z]; main = k[3] <= 2
            for y in range(F, F + (4 if main else 3)): self.set(x, y, z, "air")
            self.set(x, F - 1, z, self.r.choice(["stone_bricks", "stone_bricks", "mossy_stone_bricks", "cobblestone", "mossy_cobblestone", "andesite"]))
        for (x, z) in self.channel:
            self.set(x, F - 1, z, "water")
            if (x, z) in self.deep: self.set(x, F - 2, z, "water"); self.set(x, F - 3, z, self.r.choice(["mud", "mud", "gravel", "clay", "mossy_cobblestone", "stone_bricks"]))
            else: self.set(x, F - 2, z, self.r.choice(["mud", "gravel", "mossy_stone_bricks", "stone_bricks"]))
        for (x, z) in self.bridge: self.set(x, F - 1, z, "stone_brick_slab[type=top,waterlogged=true]")
        # the vault: a step of stairs along the top of each wall
        for (x, z) in self.inside - self.channel:
            main = near[x, z][3] <= 2; y = F + 3 if main else F + 2
            walls = [f for f, dx, dz in (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1)) if (x + dx, z + dz) not in self.inside]
            if walls and self.r.random() < (.8 if old(x, z) else 1): self.set(x, y, z, f"{self.r.choice(['stone_brick', 'stone_brick', 'mossy_stone_brick'])}_stairs[facing={walls[0]},half=top]")

    def lines(self):
        """every straight piece: (name, main?, axis, (x, z) of each step)"""
        sets = self.line_sets or [(MAINS, DRAINS), (sewer_east.MAINS, sewer_east.DRAINS)]; self_sets = [(m, l) for a, b in sets for m, l in ((True, a), (False, b))]
        for main, lines in self_sets:
            for name, line in lines.items():
                for (xa, za), (xb, zb) in zip(line, line[1:]):
                    if xa != xb and za != zb: continue
                    n = max(abs(xb - xa), abs(zb - za)); sx, sz = (xb > xa) - (xb < xa), (zb > za) - (zb < za)
                    yield name, main, "x" if sz == 0 else "z", [(xa + sx * i, za + sz * i) for i in range(n + 1)]

    def lamps(self):
        """over the water, near enough that nothing dark comes up between them"""
        lit = []
        for name, main, axis, steps in self.lines():
            for i, (x, z) in enumerate(steps):
                if old(x, z) or (name == "Thistle Way" and z < -4200): continue
                if min((max(abs(x - a), abs(z - b)) for a, b in lit), default=99) < (13 if main else 12): continue
                lit.append((x, z)); y = F + 3 if self.near[x, z][3] <= 1 else F + 2
                self.set(x, y, z, LAMP)
                if main:  # a rib on either side of it
                    for side in (-1, 1):
                        for d in (3,):
                            a, b = (x, z + side * d) if axis == "x" else (x + side * d, z)
                            if (a, b) not in self.inside:
                                for y2 in range(F - 1, F + 4): self.set(a, y2, b, "polished_andesite" if y2 < F + 3 else "chiseled_stone_bricks")
        self.lit = self.lit + lit if hasattr(self, "lit") else lit

    def dress(self):
        """niches behind bars, moss, webs, vines, drips"""
        last = []
        for name, main, axis, steps in self.lines():
            for i, (x, z) in enumerate(steps):
                for side in (-1, 1):
                    d = 2 if main else 1
                    a, b = (x, z + side * d) if axis == "x" else (x + side * d, z); wa, wb = (x, z + side * (d + 1)) if axis == "x" else (x + side * (d + 1), z); ba, bb = (x, z + side * (d + 2)) if axis == "x" else (x + side * (d + 2), z)
                    if (a, b) not in self.inside or (wa, wb) in self.near and (wa, wb) in self.inside or self.now(a, F, b) != "air": continue
                    face = {("x", -1): "south", ("x", 1): "north", ("z", -1): "east", ("z", 1): "west"}[axis, side]; back = {"south": "north", "north": "south", "east": "west", "west": "east"}[face]
                    t = self.r.random(); ruin = old(x, z)
                    if t < .035 and min((abs(wa - p) + abs(wb - q) for p, q in last), default=99) > 16 and (ba, bb) not in self.near and self.solid(ba, bb):
                        last.append((wa, wb)); what = self.r.choice(["pipe", "bones", "shroom", "pipe", "sacks"])
                        for y in range(F - 1, F + 3): self.set(ba, y, bb, self.brick(x, z, True))
                        for e in (-1, 1):
                            sa, sb = (wa + e, bb) if axis == "x" else (ba, wb + e)
                            for y in range(F, F + 2):
                                if (sa, sb) not in self.near: self.set(sa, y, sb, self.brick(x, z, True))
                        if what == "pipe": self.set(wa, F + 1, wb, f"iron_trapdoor[facing={face},half=bottom,open=true]"); self.set(wa, F, wb, "mossy_stone_bricks"); self.set(a, F, b, "moss_carpet")
                        else:
                            self.set(wa, F + 1, wb, "iron_bars"); self.set(wa, F, wb, {"bones": "skeleton_skull", "shroom": "brown_mushroom", "sacks": "supplementaries:sack"}[what])
                            if what == "shroom": self.set(wa, F - 1, wb, "mycelium")
                    elif t < .10: self.set(a, F, b, "moss_carpet")
                    elif t < .135: self.set(a, F + 1, b, f"vine[{back}=true]"); self.r.random() < .5 and self.set(a, F + 2, b, f"vine[{back}=true]") if main else None
                    elif t < (.24 if ruin else .15): self.set(a, F + (2 if main else 1), b, "cobweb")
                    elif t < (.29 if ruin else .17): self.set(a, F + 1, b, f"glow_lichen[{back}=true]")
                    elif t < .185: self.set(a, F, b, "brown_mushroom" if t < .18 else "red_mushroom"); self.set(a, F - 1, b, "podzol")

    def solid(self, x, z): return all(not self.airy(x, y, z) and "water" not in self.was(x, y, z) for y in range(F - 1, F + 3))

    # ---- holes into the caves ----
    def holes(self):
        import numpy as np
        from scipy import ndimage as nd
        air = np.isin(self.G, [i for i, n in enumerate(self.N) if n == "minecraft:air"])  # cave_air is what old ruins are filled with: none of our business
        lab, _ = nd.label(air[: 62 - self.Y0]); size = np.bincount(lab.ravel()); made = []
        def cave(x, y, z): return air[y - self.Y0, z - self.Z0, x - self.X0] and air[y + 1 - self.Y0, z - self.Z0, x - self.X0] and size[lab[y - self.Y0, z - self.Z0, x - self.X0]] > 400
        found = []
        for name, main, axis, steps in self.lines():
            d = 3 if main else 2
            for x, z in steps[4:-4]:
                if CALM[0] <= x <= CALM[2] and CALM[1] <= z <= CALM[3] or x < OLD[2] + 3: continue
                for side in (-1, 1):
                    way, level = [], None
                    for e in range(d, d + 9):
                        a, b = (x, z + side * e) if axis == "x" else (x + side * e, z)
                        if e > d and any((a + w, b + v) in self.near for w in (-1, 0, 1) for v in (-1, 0, 1)) and e > d + 1: break
                        way.append((a, b)); level = next((y for y in (F, F - 1, F + 1, F - 2, F + 2) if e > d and abs(y - F) < e - d and cave(a, y, b)), None)
                        if level: found.append((len(way), x, z, name, axis, way, level)); break
        for _, x, z, name, axis, way, level in sorted(found):
            if any(abs(x - p) + abs(z - q) < 30 for p, q, _ in made): continue
            made.append((x, z, name))
            for k, (a, b) in enumerate(way):
                y0 = F + (level - F) * k // max(1, len(way) - 1)
                for w in (-1, 0, 1):
                    p, q = (a + w, b) if axis == "x" else (a, b + w)
                    for y in range(y0, y0 + 3):
                        if w and (y == y0 + 2 or self.r.random() < .2): continue
                        self.set(p, y, q, "air")
                    if w and self.r.random() < .25: self.set(p, y0, q, self.r.choice(["cobblestone", "mossy_cobblestone", "cobblestone_slab"]))
                    if self.airy(p, y0 - 1, q) or k < 2: self.set(p, y0 - 1, q, self.r.choice(["cobblestone", "gravel", "mossy_cobblestone", "stone"]))
                    if self.airy(p, y0 - 2, q): self.set(p, y0 - 2, q, "stone")
        # Thistle Way ends in the spiders' cave
        for z in range(-4226, -4219):
            low = F if z > -4223 else F - 1 if z > -4225 else F - 2
            for x in range(3599, 3603 if z < -4221 else 3602):
                for y in range(low, F + 3):
                    if y == F + 2 and x in (3599, 3602): continue
                    self.set(x, y, z, "cobweb" if self.r.random() < .09 else "air")
                if self.airy(x, low - 1, z) or z > -4223: self.set(x, low - 1, z, self.r.choice(["cobblestone", "gravel", "mossy_cobblestone"]))
        self.notes.append(f"holes into caves: {made}"); self.breaks = made

    # ---- rooms ----
    def room(self, x1, z1, x2, z2, high, wall=None, floor="spruce_planks", roof=None, deep=1):
        """that is the inside"""
        wall = wall or (lambda: self.brick()); self.fill(x1 - 1, F - deep, z1 - 1, x2 + 1, F + high, z2 + 1, wall)
        self.fill(x1, F - 1, z1, x2, F - 1, z2, floor)
        if roof: self.fill(x1, F + high, z1, x2, F + high, z2, roof)
        self.fill(x1, F, z1, x2, F + high - 1, z2, "air")

    def secret(self, name, cells, *knock):
        """wall blocks that give way for a moment: a doorway somebody filled with rubble (Dylan, 2027-01-02: "a little more obvious like by changing material"). The mark is a chiseled stone beside them"""
        for c in cells: self.set(*c, "mossy_cobblestone" if c[1] == min(k[1] for k in cells) else "cobblestone")
        for k in knock: self.set(*k, "chiseled_stone_bricks")
        self.doors.append({"name": name, "cells": [[*c, "minecraft:" + self.put[tuple(c)]] for c in cells], "knock": [list(k) for k in knock]})

    def sign(self, x, y, z, facing, *lines, wood="spruce"):
        text = ",".join("'" + '{"text":"%s"}' % l.replace("'", "\\'") + "'" for l in (list(lines) + [""] * 4)[:4])
        self.set(x, y, z, f"{wood}_wall_sign[facing={facing}]", "{front_text:{color:\"black\",messages:[%s]}}" % text)

    def chest(self, x, y, z, facing, table, block="chest"): self.set(x, y, z, f"{block}[facing={facing}]", '{LootTable:"%s"}' % table)

    def tavern(self):
        """The Drowned Rat: a bar, tables, and the pit"""
        x1, z1, x2, z2 = 3374, -4082, 3395, -4073
        self.room(x1, z1, x2, z2, 5, floor=lambda: self.r.choice(["spruce_planks"] * 4 + ["dark_oak_planks"]), roof="dark_oak_planks")
        for x in (3374, 3379, 3384, 3389, 3395):  # posts and beams
            for z in (z1, z2): self.fill(x, F, z, x, F + 3, z, "spruce_log")
            self.fill(x, F + 4, z1, x, F + 4, z2, "spruce_log[axis=z]")
        self.secret("tavern", [(3382, y, z) for y in (F, F + 1) for z in (-4084, -4083)], (3383, F + 1, -4084), (3383, F + 1, -4083))
        # the bar along the west wall
        for z in range(-4080, -4074): self.set(3377, F, z, "handcrafted:spruce_counter[facing=east,type=1,counter=dark_oak_planks]")
        for z, b in ((-4081, "vinery:fermentation_barrel[facing=east]"), (-4080, "vinery:fermentation_barrel[facing=east]"), (-4079, "barrel[facing=east]"), (-4077, "barrel[facing=up]"), (-4076, "vinery:fermentation_barrel[facing=east]")): self.set(3374, F, z, b)
        for z in (-4080, -4079, -4077, -4076): self.set(3374, F + 1, z, "vinery:spruce_wine_rack_mid[facing=east,open=false]")
        for z, b in ((-4079, "brewery:beer_mug[facing=east]"), (-4077, "supplementaries:goblet"), (-4076, "brewery:beer_mug[facing=north]")): self.set(3377, F + 1, z, b)
        self.folk.append(("Skarn", (3375, F, -4078), (3378, F + 1, -4078)))
        # tables
        for x, z in ((3381, -4080), (3381, -4075)):
            self.set(x, F, z, "another_furniture:dark_oak_table[facing=north]"); self.set(x, F + 1, z, self.r.choice(["brewery:beer_mug[facing=south]", "supplementaries:candle_holder[face=floor,facing=north,candles=2,lit=true]"]))
            for dx, f in ((-1, "east"), (1, "west")): self.set(x + dx, F, z, f"spruce_stairs[facing={'west' if f == 'east' else 'east'}]")
        self.set(3381, F + 1, -4075, "supplementaries:candle_holder[face=floor,facing=north,candles=3,lit=true]")
        for x, z in ((3377, -4082), (3381, -4078), (3387, -4082), (3387, -4073), (3394, -4078)): self.set(x, F + 3, z, LAMP) if self.now(x, F + 4, z) != "air" else (self.set(x, F + 4, z, "chain"), self.set(x, F + 3, z, LAMP))
        # the pit: a gator in knee-deep water, a rail, and places to lay a wager
        a, c, b, d = 3386, -4080, 3392, -4075
        self.fill(a - 1, F - 5, c - 1, b + 1, F - 1, d + 1, lambda: self.brick(low=True)); self.fill(a, F - 3, c, b, F - 1, d, "air"); self.fill(a, F - 4, c, b, F - 4, d, "water")
        self.fill(a, F - 5, c, b, F - 5, d, lambda: self.r.choice(["mud", "sand", "gravel"])); self.fill(a, F - 4, c, a + 1, F - 4, d, lambda: self.r.choice(["sand", "sand", "mud"])); self.set(a, F - 3, c + 1, "bone_block"); self.set(a, F - 3, d, "skeleton_skull[rotation=5]")
        for x in range(a - 1, b + 2):
            for z in range(c - 1, d + 2):
                if x in (a - 1, b + 1) or z in (c - 1, d + 1): self.set(x, F, z, "iron_bars")
        for z in (-4080, -4075): self.set(3394, F, z, "spruce_stairs[facing=east]"); self.set(3395, F + 1, z, "supplementaries:sconce_wall[facing=west,lit=true]") if z == -4079 else None
        for x in (3388, 3390): self.set(x, F, -4073, "spruce_stairs[facing=south]"); self.set(x, F, -4082, "spruce_stairs[facing=north]")
        self.gators.append({"at": [3390, F - 4, -4077], "box": [a, c, b, d], "pit": True})
        self.sign(3380, F + 2, -4082, "south", "THE DROWNED RAT", "", "No names.", "No tabs.", wood="dark_oak"); self.sign(3384, F + 2, -4073, "north", "WAGERS", "on Old Snapper", "All losses final")
        self.set(3385, F, -4082, "barrel[facing=up]"); self.set(3386, F, -4082, "supplementaries:sack"); self.set(3382, F, -4073, "barrel[facing=up]"); self.set(3382, F + 1, -4073, "supplementaries:jar")
        self.folk.append(("Hob", (3383, F, -4077), (3386, F, -4077)))

    def market(self):
        x1, z1, x2, z2 = 3394, -4105, 3411, -4094
        self.room(x1, z1, x2, z2, 5, floor=lambda: self.r.choice(["cobblestone", "mossy_cobblestone", "stone_bricks", "gravel", "packed_mud"]))
        self.secret("black market", [(x, y, -4100) for y in (F, F + 1) for x in (3412, 3413)], (3413, F + 1, -4101), (3412, F + 1, -4101))
        for x in (3399, 3406):  # two rows of pillars
            for z in (-4102, -4097): self.fill(x, F, z, x, F + 4, z, "stone_brick_wall"); self.set(x, F + 2, z, "polished_andesite"); self.set(x, F + 3, z + 1, LAMP.replace("lantern", "soul_lantern")); self.set(x, F + 4, z + 1, "chain")
        def stall(x, z, side, colour, *goods):
            """three wide, its back to the wall on that side"""
            front = 1 if side == "north" else -1; f = "south" if side == "north" else "north"
            for i in range(3):
                self.set(x + i, F, z + front * 2, "handcrafted:dark_oak_counter[facing=%s,type=1,counter=spruce_planks]" % f); self.set(x + i, F + 1, z + front * 2, goods[i])
                self.set(x + i, F + 3, z + front * 2, f"supplementaries:awning_{colour}[facing={f},slanted=true,bottom=false]"); self.set(x + i, F + 3, z + front, f"{'gray' if colour == 'black' else colour}_wool")
            for i in (0, 2): self.fill(x + i, F + 1, z + front, x + i, F + 2, z + front, "spruce_fence")
            self.set(x, F, z, "barrel[facing=up]"); self.set(x + 2, F, z, "supplementaries:sack")
        stall(3395, z1, "north", "black", "supplementaries:jar", "skeleton_skull[rotation=0]", "candle[candles=2,lit=true]")
        stall(3402, z1, "north", "green", "potted_wither_rose", "supplementaries:goblet", "potted_red_mushroom")
        stall(3397, z2, "south", "brown", "decorated_pot", "lantern", "flower_pot")
        self.folk += [("Moll", (3396, F, z1 + 1), (3396, F + 1, z1 + 4)), ("Grig", (3403, F, z1 + 1), (3403, F + 1, z1 + 4)), ("Osk", (3398, F, z2 - 1), (3398, F + 1, z2 - 4))]
        self.fill(3408, F, -4105, 3411, F, -4104, "barrel[facing=up]"); self.set(3409, F + 1, -4105, "barrel[facing=south]"); self.set(3411, F + 1, -4105, "supplementaries:cage"); self.set(3408, F, -4104, "air"); self.set(3410, F + 1, -4104, "supplementaries:sack")
        self.set(3407, F, -4094, "supplementaries:safe[facing=north,open=false]"); self.chest(3409, F, -4094, "north", "minecraft:chests/simple_dungeon"); self.sign(3411, F + 2, -4099, "west", "Look all you", "like. Ask", "nothing.")

    def mint(self):
        """where the false coin is struck"""
        x1, z1, x2, z2 = 3353, -4103, 3362, -4093
        self.room(x1, z1, x2, z2, 4, floor=lambda: self.r.choice(["stone_bricks", "cobblestone", "andesite"]))
        self.secret("mint", [(x, y, -4098) for y in (F, F + 1) for x in (3351, 3352)], (3351, F + 1, -4099), (3352, F + 1, -4099))
        self.set(3362, F, -4103, "blast_furnace[facing=south]"); self.set(3361, F, -4103, "blast_furnace[facing=south]"); self.fill(3360, F, -4103, 3360, F + 2, -4103, "bricks"); self.fill(3361, F + 1, -4103, 3362, F + 1, -4103, "brick_slab")
        self.set(3359, F, -4100, "anvil[facing=east]"); self.set(3357, F, -4100, "damaged_anvil[facing=east]"); self.set(3362, F, -4100, "lava_cauldron"); self.set(3362, F, -4098, "water_cauldron[level=3]")
        for x in range(3355, 3360): self.set(x, F, -4095, "another_furniture:spruce_table[facing=north]")
        self.set(3355, F + 1, -4095, "supplementaries:candle_holder[face=floor,facing=north,candles=3,lit=true]"); self.set(3357, F + 1, -4095, "raw_gold_block"); self.set(3359, F + 1, -4095, "supplementaries:jar")
        self.set(3362, F, -4093, "raw_copper_block"); self.set(3361, F, -4093, "raw_copper_block"); self.set(3362, F + 1, -4093, "raw_gold_block"); self.set(3353, F, -4093, "supplementaries:safe[facing=east,open=false]"); self.set(3353, F, -4103, "barrel[facing=up]"); self.set(3354, F, -4103, "barrel[facing=up]"); self.chest(3353, F, -4101, "east", "minecraft:chests/village/village_toolsmith")
        for x, z in ((3356, -4099), (3360, -4096)): self.set(x, F + 3, z, LAMP)
        self.sign(3353, F + 1, -4096, "east", "Weigh it.", "Ring it.", "Bite it.", "Then ship it.")
        self.folk.append(("Coll", (3358, F, -4099), (3359, F, -4100)))

    def den(self):
        x1, z1, x2, z2 = 3408, -4148, 3420, -4143
        self.room(x1, z1, x2, z2, 4, floor=lambda: self.r.choice(["spruce_planks", "spruce_planks", "packed_mud", "coarse_dirt"]))
        self.secret("den", [(x, y, -4145) for y in (F, F + 1) for x in (3406, 3407)], (3406, F + 1, -4146), (3407, F + 1, -4146))
        for z, c in ((-4148, "brown"), (-4146, "gray"), (-4144, "green")): self.set(3420, F, z, f"camping:sleeping_bag_{c}[facing=east,part=head]"); self.set(3419, F, z, f"camping:sleeping_bag_{c}[facing=east,part=foot]")
        self.set(3412, F, -4146, "another_furniture:spruce_table[facing=north]"); self.set(3413, F, -4146, "another_furniture:spruce_table[facing=north]"); self.set(3412, F + 1, -4146, "supplementaries:candle_holder[face=floor,facing=north,candles=2,lit=true]"); self.set(3413, F + 1, -4146, "brewery:beer_mug[facing=west]")
        for x, f in ((3411, "west"), (3414, "east")): self.set(x, F, -4146, f"spruce_stairs[facing={f}]")
        self.chest(3410, F, -4148, "south", "minecraft:chests/shipwreck_treasure"); self.set(3411, F, -4148, "barrel[facing=up]"); self.set(3412, F, -4148, "supplementaries:sack"); self.set(3416, F, -4143, "barrel[facing=up]"); self.set(3415, F, -4143, "supplementaries:safe[facing=north,open=false]"); self.set(3417, F, -4148, "target"); self.set(3417, F + 1, -4148, "target")
        for x in (3410, 3416): self.set(x, F + 3, -4145, LAMP)
        self.set(3414, F + 1, -4148, "handcrafted:wolf_trophy[facing=south]"); self.sign(3409, F + 1, -4143, "north", "Share and share", "alike.", "(Hob owes 9.)")

    def landing(self):
        """where the smugglers' boats lie; under water the way out to the lake"""
        x1, z1, x2, z2 = 3421, -4093, 3433, -4081
        self.fill(x1 - 1, F - 4, z1 - 1, x2 + 1, F + 5, z2 + 1, lambda: self.brick(low=True)); self.fill(x1, F, z1, x2, F + 4, z2, "air")
        self.fill(x1, F - 1, z1, x2, F - 1, z2, lambda: self.r.choice(["stone_bricks", "mossy_stone_bricks", "mossy_cobblestone"]))
        self.fill(x1, F - 3, -4090, 3431, F - 1, -4084, "water"); self.fill(x1, F - 4, -4090, 3431, F - 4, -4084, lambda: self.r.choice(["mud", "gravel", "clay"]))
        for z in range(-4089, -4084): self.fill(x1 - 1, F - 2, z, x1 - 1, F + 2, z, "air")  # open to the main
        for z in range(-4088, -4085): self.fill(x1 - 1, F - 2, z, x1 - 1, F - 1, z, "water")
        for z in (-4089, -4085): self.set(x1 - 1, F - 1, z, "stone_bricks"); self.set(x1 - 1, F - 2, z, "stone_bricks")
        self.fill(3425, F - 1, -4091, 3430, F - 1, -4091, "spruce_planks"); self.fill(3426, F - 1, -4090, 3426, F - 1, -4088, "spruce_slab[type=top,waterlogged=true]"); self.fill(3430, F - 1, -4084, 3430, F - 1, -4086, "spruce_slab[type=top,waterlogged=true]")
        for x, z in ((3426, -4088), (3430, -4086)): self.set(x, F, z, "spruce_fence"); self.set(x, F + 1, z, "lantern")
        for x, z in ((3422, -4093), (3423, -4093), (3424, -4093), (3422, -4081), (3423, -4081), (3428, -4081), (3429, -4081), (3429, -4082)): self.set(x, F, z, "barrel[facing=up]")
        for x, z in ((3423, -4093), (3429, -4081)): self.set(x, F + 1, z, "barrel[facing=up]")
        for x, z in ((3425, -4093), (3424, -4081), (3428, -4082)): self.set(x, F, z, "supplementaries:sack")
        self.chest(3426, F, -4093, "south", "minecraft:chests/shipwreck_supply"); self.set(3422, F + 1, -4081, "supplementaries:cage")
        for x, z in ((3424, -4092), (3431, -4082)): self.set(x, F + 4, z, "chain"); self.set(x, F + 3, z, LAMP)
        # the flooded way: under the sill, along, and up through the bed of the lake
        self.fill(3432, F - 4, -4089, 3446, F, -4086, lambda: self.brick(low=True)); self.fill(3432, F, z1, 3433, F, z2, "air")
        self.fill(3431, F - 3, -4088, 3445, F - 2, -4087, "water")
        self.fill(3443, F - 4, -4090, 3447, 58, -4085, lambda: self.brick(low=True)); self.fill(3444, F - 3, -4088, 3445, 61, -4087, "water")
        for x in (3436, 3441): self.set(x, F - 4, -4088, "glowstone")
        for x, z in ((3443, -4089), (3446, -4086), (3443, -4086), (3446, -4089)): self.set(x, 59, z, "mossy_stone_bricks"); 
        self.sign(3433, F + 1, -4089, "west", "Deep breath.", "Count ten.", "Then up.")
        self.folk.append(("Tibb", (3428, F, -4092), (3428, F, -4088)))
        # up to the cellar of the house above
        self.fill(3434, F - 1, -4091, 3435, 62, -4089, lambda: self.brick()) ; self.fill(3434, F, -4090, 3434, 60, -4090, "ladder[facing=west]")
        self.fill(3433, F + 5, -4091, 3433, 62, -4089, lambda: self.brick()); self.fill(3433, F + 5, -4090, 3433, 60, -4090, "air"); self.fill(3433, F, -4090, 3433, F + 4, -4090, "air")
        self.fill(3434, F, -4090, 3434, 58, -4090, "ladder[facing=west]"); self.fill(3434, 59, -4090, 3434, 60, -4090, "air"); self.fill(3432, F + 5, -4091, 3432, 62, -4089, lambda: self.brick())
        self.secret("cellar", [(3435, 59, -4090), (3435, 60, -4090)], (3435, 60, -4089)); self.hand((3434, 60, -4091), "cellar")

    def hand(self, at, door):
        """a stone to press on the other side"""
        self.set(*at, "chiseled_stone_bricks"); next(d for d in self.doors if d["name"] == door)["knock"].append(list(at))

    def nest(self):
        """the gators' nest in the old works, broken through to the tunnels on two sides"""
        x1, z1, x2, z2 = 3292, -4138, 3302, -4124; cx, cz = 3297, -4131
        self.fill(x1 - 1, F - 4, z1 - 1, x2 + 1, F + 5, z2 + 1, lambda: self.r.choice(["stone", "stone", "mossy_cobblestone", "cobblestone", "andesite"]))
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                e = ((x - cx) / 5.6) ** 2 + ((z - cz) / 7.6) ** 2 + self.r.uniform(-.06, .06)
                if e > 1.05: continue
                for y in range(F, F + (5 if e < .5 else 4 if e < .8 else 3)): self.set(x, y, z, "air")
                wet = e < .42 and not (abs(x - 3299) < 2 and abs(z + 4134) < 2)
                self.set(x, F - 1, z, "water" if wet else self.r.choice(["mud", "mud", "moss_block", "coarse_dirt"])); self.set(x, F - 2, z, "water" if e < .2 else self.r.choice(["mud", "clay"])); self.set(x, F - 3, z, "mud")
                if not wet and self.r.random() < .16: self.set(x, F, z, self.r.choice(["brown_mushroom", "moss_carpet", "bone_block", "fern"]) if self.put[x, F - 1, z] != "mud" else "moss_carpet")
                if e > .7 and self.r.random() < .2: self.set(x, F + 2, z, "cobweb")
        for x, z, n in ((3299, -4135, 3), (3300, -4134, 2)): self.set(x, F - 1, z, "mud"); self.set(x, F, z, f"naturalist:alligator_egg[eggs={n},hatch=0]")
        self.set(3294, F, -4127, "skeleton_skull[rotation=3]"); self.chest(3300, F, -4127, "west", "minecraft:chests/simple_dungeon"); self.set(3300, F - 1, -4127, "mud")
        for x in range(3289, 3294): self.fill(x, F, -4131, x, F + 1, -4130, "air"); self.fill(x, F - 1, -4131, x, F - 1, -4130, "mud") if x > 3289 else None
        for x in range(3301, 3306): self.fill(x, F, -4132, x, F + 1, -4131, "air"); self.fill(x, F - 1, -4132, x, F - 1, -4131, "mud") if x < 3305 else None
        self.gators += [{"at": [3296, F - 1, -4131], "box": [3284, -4145, 3310, -4116]}, {"at": [3297, F - 1, -4128], "box": [3284, -4145, 3310, -4116]}]

    def crypt(self):
        x1, z1, x2, z2 = 3292, -4116, 3308, -4107
        self.room(x1, z1, x2, z2, 5, wall=lambda: self.brick(3290, -4110), floor=lambda: self.r.choice(["cracked_stone_bricks", "mossy_stone_bricks", "stone_bricks", "gravel"]))
        self.secret("crypt", [(3300, y, z) for y in (F, F + 1) for z in (-4106, -4105)], (3301, F + 1, -4105), (3301, F + 1, -4106))
        for x in (3294, 3298, 3302, 3306):
            for z in (-4114, -4109): self.fill(x, F, z, x, F + 4, z, "polished_andesite" if x % 4 else "stone_brick_wall")
            self.set(x, F, -4116, "stone_brick_stairs[facing=north]"); self.set(x + 1, F, -4116, "stone_brick_slab[type=bottom]")
        for x in (3296, 3304): self.fill(x, F, -4112, x, F, -4110, "smooth_stone_slab[type=double]"); self.fill(x, F + 1, -4112, x, F + 1, -4110, "stone_slab[type=bottom]")
        self.set(3292, F, -4112, "spawner", '{SpawnData:{entity:{id:"minecraft:skeleton"}},SpawnPotentials:[],SpawnCount:2s,SpawnRange:4s,MaxNearbyEntities:4s,RequiredPlayerRange:12s,MinSpawnDelay:300s,MaxSpawnDelay:800s,Delay:100s}')
        self.chest(3308, F, -4112, "west", "minecraft:chests/stronghold_corridor"); self.chest(3300, F, -4116, "south", "minecraft:chests/simple_dungeon")
        for x, z in ((3293, -4107), (3307, -4107), (3299, -4115), (3308, -4115)): self.set(x, F + 3, z, "cobweb")
        for x in (3297, 3303): self.set(x, F, -4107, "twilightforest:skeleton_skull_candle")

    def seals(self):
        """two ways into the old works: a fallen stretch with a gap, and a wall somebody put up"""
        for x in (3320, 3321, 3322):
            for z in range(-4143, -4140):
                for y in range(F - 1, F + 3):
                    if (z == -4141 and y in (F, F + 1)): self.set(x, y, z, "air"); continue
                    self.set(x, y, z, self.r.choice(["cobblestone", "mossy_cobblestone", "gravel" if y < F else "cobblestone", "stone_bricks"]))
        self.set(3324, F + 1, -4143, "air"); self.sign(3324, F + 1, -4143, "south", "OLD WORKS", "Turn back.", "They bite.")
        for z in range(-4111, -4106):
            for y in range(F - 1, F + 3): self.set(3318, y, z, "cobblestone" if self.r.random() < .5 else "bricks")
        self.secret("old works", [(3318, F, -4108), (3318, F + 1, -4108)], (3318, F + 1, -4109)); self.put[3318, F, -4108] = self.put[3318, F + 1, -4108] = "stone_bricks"
        for c in self.doors[-1]["cells"]: c[3] = "minecraft:stone_bricks"  # the wall round it is brick and cobble

    def shaft(self, x, z, wall, top, bottom=F):
        """a ladder on the wall on that side, from the walk up to y = top"""
        dx, dz = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}[wall]; face = {"east": "west", "west": "east", "south": "north", "north": "south"}[wall]
        roof = max(y for (a, y, b) in self.put if (a, b) == (x, z)) if any((a, b) == (x, z) for (a, _, b) in self.put) else bottom
        for y in range(roof, top + 1):
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (a or b) and y < top - 1 and y >= F + 3 and (x + a, y, z + b) not in self.put: self.set(x + a, y, z + b, self.brick(low=True))
        for y in range(bottom, top + 1):
            if y < F + 4: self.set(x + dx, y, z + dz, "mossy_stone_bricks")
            self.set(x, y, z, f"ladder[facing={face}]")

    def ground(self, x, z):
        y = 90
        while y > 58 and (self.airy(x, y, z) or any(k in self.was(x, y, z) for k in ("leaves", "grass]", "minecraft:grass", "fern", "petals", "flower", "carpet", "lantern", "vine", "fence", "chain", "sign"))): y -= 1
        return y

    def openings(self):
        PATH = ("dirt_path", "cobblestone", "stone_bricks", "gravel", "grass_block", "podzol", "coarse_dirt")
        def clear(x, z):
            y = self.ground(x, z); top = self.was(x, y, z).split(":")[1].split("[")[0]
            return y if top in PATH and all(self.airy(x, y + k, z) for k in range(1, 5)) and not (x, y, z) in self.put else None
        walks = [(x, z) for x, z in self.inside - self.channel if self.near[x, z][3] == 2 and not old(x, z) and self.now(x, F, z) in ("air", "moss_carpet")]
        for name, tx, tz in (("market", 3384, -4152), ("castle", 3346, -4085), ("high street", 3452, -4165), ("carter", 3486, -4138), ("east road", 3562, -4187)):
            best = None
            for x, z in sorted(walks, key=lambda c: abs(c[0] - tx) + abs(c[1] - tz))[:160]:
                wall = [w for w, a, b in (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1)) if (x + a, z + b) in self.near and (x + a, z + b) not in self.inside and self.now(x + a, F + 1, z + b) not in ("air", "iron_bars", "iron_trapdoor")]
                y = clear(x, z)
                if y and wall and "path" in self.was(x, y, z) + self.was(x + 1, y, z) + self.was(x, y, z + 1): best = (x, z, wall[0], y); break
            if not best: self.notes.append(f"no place for the hatch {name}"); continue
            x, z, wall, y = best; self.shaft(x, z, wall, y - 1); face = {"east": "west", "west": "east", "south": "north", "north": "south"}[wall]
            self.set(x, y, z, f"dark_oak_trapdoor[facing={face},half=top,open=false]"); self.hatches.append([x, y, z]); self.notes.append(f"hatch {name}: {x} {y} {z}")
        drains = []
        for name, main, axis, steps in self.lines():
            if not main: continue
            for x, z in steps[6:-6]:
                if old(x, z) or any(abs(x - a) + abs(z - b) < 30 for a, b in drains) or any(abs(x - h[0]) + abs(z - h[2]) < 6 for h in self.hatches): continue
                y = clear(x, z)
                if not y or "path" not in self.was(x, y, z) or any(max(abs(x - a), abs(z - b)) < 3 for a, b in self.lit): continue
                drains.append((x, z))
                for q in range(F + 4, y):
                    self.set(x, q, z, "air")
                    if q > F + 4:
                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if q < y - 1 and (x + a, q, z + b) not in self.put: self.set(x + a, q, z + b, self.brick(low=True))
                self.set(x, y, z, "iron_trapdoor[facing=north,half=top,open=false]")
        self.notes.append(f"drains: {len(drains)} {drains}")
        # the well by Manor Row: its bottom has a hole, and the water goes on down and over into the drain under the street
        self.fill(3434, F - 4, -4147, 3441, F - 2, -4145, lambda: self.brick(low=True)); self.fill(3434, F - 1, -4147, 3436, 60, -4145, lambda: self.brick(low=True))
        self.fill(3435, F - 3, -4146, 3435, 61, -4146, "water"); self.fill(3436, F - 3, -4146, 3440, F - 2, -4146, "water"); self.set(3440, F - 1, -4146, "water"); self.set(3435, F - 4, -4146, "glowstone")
        # a chiseled stone in the hole ("put a chiseled block hidden door on the well at manor row"): pressed, it lets water and swimmers through
        self.set(3435, 61, -4146, "chiseled_stone_bricks"); self.doors.append({"name": "manor well", "cells": [[3435, 61, -4146, "minecraft:chiseled_stone_bricks"]], "knock": [[3435, 61, -4146]], "flat": True, "water": True})
        # the statue at the west end of Westridge Lane: touch it, and the flag before its plinth slides away
        y = self.ground(3296, -4141); self.shaft(3296, -4141, "south", y - 1)
        self.set(3296, y, -4141, "mossy_cobblestone"); self.doors.append({"name": "statue", "cells": [[3296, y, -4141, "minecraft:mossy_cobblestone"]], "knock": [[3296, 72, -4139]], "flat": True}); self.hand((3295, y - 2, -4141), "statue")
        self.notes.append(f"statue flag at y {y}")

    def more_light(self):
        spine = [(x, z) for name, _, _, steps in self.lines() for x, z in steps if not old(x, z) and not (name == "Thistle Way" and z < -4200)]
        for _ in range(60):
            dark = self.dark()
            if not dark: break
            x0, _, z0 = dark[len(dark) // 2]
            for x, z in sorted(spine, key=lambda c: abs(c[0] - x0) + abs(c[1] - z0)):
                y = F + 3 if self.near[x, z][3] <= 1 else F + 2
                if self.put.get((x, y, z)) == "air" and "brick" in self.put.get((x, y + 1, z), "") or self.put.get((x, y + 1, z)) == "stone": self.set(x, y, z, LAMP); break

    # ---- second round (Dylan, 2027-01-01, having walked it): "the entrances to be more hidden", "too bright down here", "too many webs directly on the
    # pathway", "blank colored signs that are color coded towards landmarks", "trails of blood", "basements to existing buildings with hidden entrances"
    def top(self, x, z):
        """the block one walks on up there"""
        ground = lambda n: any(k in n for k in ("grass_block", "dirt", "podzol", "stone", "sand", "gravel", "brick", "planks", "clay", "mud", "water")) and not any(k in n for k in ("wall", "stairs", "slab"))
        y = 90
        while y > 55 and not ground(self.was(x, y, z).split("[")[0]): y -= 1
        return y

    def steps(self, line, feet, up):
        """a stair of a tunnel, gutter in the middle: line is [(x, z)] of the gutter, feet the height of the walk at each; up is the way uphill"""
        ax = up in ("east", "west")
        for (x, z), h in zip(line, feet):
            for d in range(-2, 3):
                a, b = (x, z + d) if ax else (x + d, z)
                for y in range(F - 3, h + 4):
                    if y < self.top(a, b): self.set(a, y, b, self.brick(low=True))
        for i, ((x, z), h) in enumerate(zip(line, feet)):
            for d in (-1, 0, 1):
                a, b = (x, z + d) if ax else (x + d, z)
                for y in range(h, min(h + 3, self.top(a, b))): self.set(a, y, b, "air")
                if d and i and feet[i - 1] > h: self.r2.choice([0, 1])  # (a stair stood here, a block too high: the chances that follow stay as they were)
            self.set(x, h - 1, z, "water"); self.set(x, h - 2, z, "mossy_stone_bricks")
        # the walks are stairs level with the gutter, and the vault slopes along with them, or one's head is in the way (Dylan, 2027-01-01)
        r = random.Random(f"steps {line[0]}"); down = {"east": "west", "west": "east", "south": "north", "north": "south"}[up]; kind = lambda: r.choice(["stone_brick", "stone_brick", "mossy_stone_brick"])
        for i, ((x, z), h) in enumerate(zip(line, feet)):
            for d in (-1, 0, 1):
                a, b = (x, z + d) if ax else (x + d, z)
                if d and i + 1 < len(feet) and feet[i + 1] < h: self.set(a, h - 1, b, f"{kind()}_stairs[facing={up},waterlogged=false]")
                if i and feet[i - 1] > h and h + 3 < self.top(a, b): self.set(a, h + 3, b, f"{kind()}_stairs[facing={down},half=top,waterlogged=false]")

    def outfall(self):
        """under the main dock: a drowned arch, and steps down beside the falling water"""
        xs = list(range(3419, 3410, -1)); self.steps([(x, -4069) for x in xs], [min(60, 53 + x - 3411) for x in xs], "east")
        for x in range(3420, 3424):
            for z in (-4070, -4069, -4068):
                for y in range(59, 63 if x < 3422 else 62 if x < 3423 else 60): self.set(x, y, z, self.brick(low=True))
            self.fill(x, 60, -4069, x, 61, -4069, "water")
        for y in (60, 61): self.set(3423, y, -4070, "iron_bars[waterlogged=true]")
        self.set(3423, 60, -4068, "iron_bars[waterlogged=true]")

    def open_drain(self):
        """a ditch from the lake behind the barn of Barn Street, into a dark arch"""
        ditch = [(3496, z) for z in range(-4103, -4107, -1)] + [(x, -4107) for x in range(3496, 3503)] + [(3502, z) for z in range(-4108, -4114, -1)]
        edge = lambda: self.r2.choice(["mossy_cobblestone", "mossy_stone_bricks", "stone_bricks", "cobblestone", "cracked_stone_bricks"])
        for x, z in ditch:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (x + a, z + b) not in ditch and "water" not in self.was(x + a, 62, z + b): self.set(x + a, 62, z + b, edge())
                    self.set(x + a, 61, z + b, "mossy_stone_bricks")
            self.set(x, 62, z, "water"); self.airy(x, 63, z) or self.set(x, 63, z, "air")
        self.set(3499, 62, -4107, "stone_brick_slab[type=top,waterlogged=true]")
        zs = list(range(-4114, -4124, -1)); feet = [62 - i for i in range(len(zs))]; self.steps([(3502, z) for z in zs], feet, "south")
        for z in (-4114, -4115):  # the hood
            for x in range(3500, 3505): self.set(x, 64, z, self.r2.choice(["mossy_stone_bricks", "stone_bricks", "mossy_cobblestone", "cracked_stone_bricks"]))
            for x in (3500, 3504): self.fill(x, 62, z, x, 63, z, lambda: self.brick(low=True))
            for x in (3501, 3502, 3503): self.set(x, 63, z, "air")
        for x in (3501, 3503): self.set(x, 62, -4114, "mossy_stone_brick_stairs[facing=south]")
        self.set(3501, 63, -4114, "iron_bars"); self.set(3501, 63, -4113, "air")
        for x in (3500, 3501): self.set(x, F - 1, -4123, "stone_brick_slab[type=top,waterlogged=true]")
        self.fill(3501, F, -4123, 3501, F + 1, -4123, "air")

    def dry_well(self):
        """boarded up by Stump Lane. One board is of another wood ("add a hidden door to the dried well with a different colored slab"): press it"""
        cx, cz = 3343, -4140
        for x in range(cx - 2, cx + 3):
            for z in range(cz - 2, cz + 3):
                rim = abs(x - cx) == 2 or abs(z - cz) == 2
                for y in range(F - 1, 66): self.set(x, y, z, self.brick(low=True) if rim or y < F else "air")
                self.set(x, 66, z, self.r2.choice(["cobblestone", "mossy_cobblestone", "stone_bricks", "mossy_stone_bricks"]) if rim else "spruce_slab[type=bottom]")
                if not rim: self.set(x, F - 1, z, self.r2.choice(["mud", "gravel", "coarse_dirt", "mossy_cobblestone"]))
        for x, z in ((cx - 2, cz - 2), (cx + 2, cz + 2)): self.fill(x, 67, z, x, 68 if x < cx else 67, z, "stone_brick_wall")
        self.fill(cx + 1, F, cz - 1, cx + 1, 65, cz - 1, "ladder[facing=west]"); self.set(cx + 1, 66, cz - 1, "oak_slab[type=bottom]")
        self.doors.append({"name": "dry well", "cells": [[cx + 1, 66, cz - 1, "minecraft:oak_slab"]], "knock": [[cx + 1, 66, cz - 1]], "flat": True})
        self.set(cx - 1, F, cz + 1, "skeleton_skull[rotation=6]"); self.set(cx, 64, cz - 1, "cobweb"); self.set(cx - 1, 65, cz + 1, "cobweb")
        self.fill(cx + 3, F - 1, cz - 1, cx + 4, F + 2, cz + 1, lambda: self.brick(low=True)); self.fill(cx + 2, F, cz, cx + 5, F + 1, cz, "air")
        self.sign(cx + 3, 66, cz, "east", "DRY", "Keep off", "the boards")

    def cellar(self, x1, z1, x2, z2, floor, high, roof="spruce_planks"):
        self.fill(x1 - 1, floor, z1 - 1, x2 + 1, floor + high + 1, z2 + 1, lambda: self.brick()); self.fill(x1, floor + high + 1, z1, x2, floor + high + 1, z2, roof)
        self.fill(x1, floor, z1, x2, floor, z2, lambda: self.r2.choice(["cobblestone", "stone_bricks", "mossy_cobblestone", "packed_mud"])); self.fill(x1, floor + 1, z1, x2, floor + high, z2, "air")

    def cellars(self):
        """under the wine shop, the inn and the library; in each a wall that gives way to a ladder down"""
        # The Crooked Cork: the lamp on the back wall, and the flag before it drops away
        f = 61; self.cellar(3426, -4160, 3432, -4156, f, 3)
        self.fill(3430, f + 1, -4160, 3430, 66, -4160, "ladder[facing=south]"); self.fill(3430, f + 1, -4161, 3430, 66, -4161, lambda: self.brick())
        self.set(3430, 69, -4160, "supplementaries:sconce_wall[facing=south,lit=true]")
        self.doors.append({"name": "wine shop", "cells": [[3430, 67, -4160, self.was(3430, 67, -4160)]], "knock": [[3430, 69, -4160]], "flat": True}); self.hand((3429, f + 3, -4161), "wine shop")
        for z in (-4159, -4158, -4157): self.set(3432, f + 1, z, "vinery:fermentation_barrel[facing=west]"); self.set(3432, f + 2, z, "vinery:spruce_wine_rack_mid[facing=west,open=false]")
        for x in (3426, 3427): self.set(x, f + 1, -4160, "barrel[facing=up]")
        self.set(3426, f + 2, -4160, "barrel[facing=south]"); self.set(3426, f + 1, -4158, "vinery:fermentation_barrel[facing=east]"); self.set(3426, f + 1, -4157, "supplementaries:sack"); self.set(3429, f + 3, -4158, LAMP)
        self.secret("wine cellar", [(3429, y, -4155) for y in (f + 1, f + 2)], (3430, f + 2, -4155)); self.down(3429, -4154, 3429, -4153, "north", f, (3428, f + 2, -4154), "wine cellar")
        # The Copper Pot: an honest hatch behind the bar, and a wall behind the casks that isn't
        f = 59; self.cellar(3463, -4117, 3474, -4112, f, 3)
        self.fill(3463, f + 1, -4117, 3463, 63, -4117, "ladder[facing=east]"); self.set(3463, 64, -4117, "spruce_trapdoor[facing=east,half=top,open=false]"); self.hatches.append([3463, 64, -4117])
        for x in (3466, 3468, 3470): self.set(x, f + 1, -4112, "vinery:fermentation_barrel[facing=north]"); self.set(x, f + 2, -4112, "barrel[facing=north]")
        for x in (3466, 3467, 3470, 3471): self.set(x, f + 1, -4117, "barrel[facing=up]")
        self.set(3466, f + 2, -4117, "barrel[facing=south]"); self.set(3474, f + 1, -4112, "barrel[facing=up]"); self.set(3474, f + 1, -4114, "supplementaries:sack"); self.set(3474, f + 1, -4113, "supplementaries:sack"); self.set(3463, f + 1, -4112, "supplementaries:jar")
        for x in (3466, 3472): self.set(x, f + 3, -4115, LAMP)
        self.secret("inn", [(3473, y, -4118) for y in (f + 1, f + 2)], (3472, f + 2, -4118))
        self.fill(3472, f, -4122, 3474, f + 3, -4119, lambda: self.brick(low=True)); self.fill(3473, f + 1, -4122, 3473, f + 2, -4119, "air"); self.down(3473, -4122, 3473, -4123, "south", f, (3474, f + 2, -4119), "inn", wide=False)
        # Reece Library: the bookcase in the corner, and a room for the books that aren't on the list
        f = 57; self.cellar(3387, -4134, 3394, -4129, f, 3, "dark_oak_planks")
        self.fill(3394, f + 1, -4129, 3394, 63, -4129, "ladder[facing=west]"); self.fill(3395, f + 1, -4129, 3395, 62, -4129, lambda: self.brick()); self.fill(3394, 62, -4128, 3394, 62, -4128, lambda: self.brick())
        self.fill(3393, 62, -4129, 3393, 62, -4129, "stone_bricks"); self.fill(3394, 62, -4130, 3394, 62, -4130, "stone_bricks")
        self.doors.append({"name": "library", "cells": [[3394, y, -4129, self.was(3394, y, -4129)] for y in (64, 65)], "knock": [[3394, 64, -4129], [3394, 65, -4129]]})
        for x in range(3387, 3393):
            if x != 3390: self.fill(x, f + 1, -4134, x, f + 3, -4134, "bookshelf")
        self.set(3388, f + 2, -4134, "chiseled_bookshelf[facing=south]"); self.set(3391, f + 1, -4134, "cobweb"); self.set(3390, f + 1, -4134, "lectern[facing=south]"); self.fill(3387, f + 1, -4129, 3387, f + 2, -4129, "bookshelf")
        self.set(3390, f + 1, -4131, "another_furniture:dark_oak_table[facing=north]"); self.set(3390, f + 2, -4131, "supplementaries:candle_holder[face=floor,facing=north,candles=3,lit=true]"); self.set(3391, f + 1, -4131, "spruce_stairs[facing=east]"); self.set(3391, f + 3, -4132, LAMP.replace("lantern", "soul_lantern"))
        self.secret("library vault", [(3386, y, -4131) for y in (f + 1, f + 2)], (3386, f + 2, -4130)); self.down(3385, -4131, 3384, -4131, "east", f, (3385, f + 2, -4130), "library vault")

    def down(self, lx, lz, x, z, wall, f, hand, door, wide=True):
        """from a landing behind a hidden wall (floor f) a ladder down the wall of the tunnel at (x, z)"""
        face = {"east": "west", "west": "east", "south": "north", "north": "south"}[wall]; dx, dz = x - lx, z - lz
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for y in range(F + 3, f + 4):
                    if (x + a, y, z + b) not in self.put: self.set(x + a, y, z + b, self.brick(low=True))
        if wide:
            for e in (-1, 1): self.fill(lx + (e if dx == 0 else 0), f, lz + (e if dz == 0 else 0), lx + (e if dx == 0 else 0), f + 3, lz + (e if dz == 0 else 0), lambda: self.brick(low=True))
            self.set(lx, f, lz, "stone_bricks"); self.set(lx, f + 3, lz, "stone_bricks"); self.fill(lx, f + 1, lz, lx, f + 2, lz, "air")
        self.fill(lx, F, lz, lx, f, lz, "mossy_stone_bricks"); self.fill(x, F, z, x, f, z, f"ladder[facing={face}]"); self.fill(x, f + 1, z, x, f + 2, z, "air"); self.hand(hand, door)

    def hay(self, name, x, y, z, *more):
        """a bale over a ladder that gives way when touched, and some that don't ("hidden doors in the hay")"""
        self.set(x, y, z, "hay_block"); self.doors.append({"name": name, "cells": [[x, y, z, "minecraft:hay_block"]], "knock": [[x, y, z]]})
        for p in more: self.set(*p, f"hay_block[axis={'xz'[sum(p) % 2]}]")

    def mill(self):
        """the cellar of Hesk's mill, over the landing ("add some decoration to the miller basement"), and a ladder to it from the mill, under the hay.
        The way to the hidden wall (3435, -4090) stays free, and so does Dylan's soul lantern"""
        f = 59
        for x in range(3436, 3441):
            for z in range(-4092, -4083): self.set(x, f - 1, z, "spruce_planks" if (x + z) % 3 else "cobblestone") if (x, z) != (3438, -4085) else None
        for y in range(f, 64): self.set(3440, y, -4092, "ladder[facing=west]")
        self.hay("mill", 3440, 64, -4092, (3440, 64, -4091), (3440, 65, -4091))
        put = lambda x, y, z, b: self.set(x, f + y, z, b)
        for x, z in ((3437, -4084), (3438, -4084), (3439, -4084), (3437, -4085), (3439, -4085), (3437, -4086), (3438, -4086), (3439, -4086)): put(x, 0, z, "smooth_stone_slab[type=bottom]")  # the lower stone, round the shaft of the wheel
        for z, b in ((-4088, "barrel[facing=up]"), (-4087, "farmersdelight:rice_bag"), (-4086, "supplementaries:sack[open=false]"), (-4085, "farmersdelight:rice_bag"), (-4084, "barrel[facing=up]")): put(3436, 0, z, b)
        put(3436, 1, -4087, "supplementaries:sack[open=true]"); put(3436, 1, -4085, "farmersdelight:rice_bag"); put(3436, 1, -4088, "supplementaries:jar[facing=east]")
        put(3436, 0, -4092, "hay_block[axis=x]"); put(3437, 0, -4092, "hay_block[axis=z]"); put(3436, 1, -4092, "hay_block[axis=z]"); put(3436, 0, -4091, "supplementaries:sack[open=false]")
        put(3438, 0, -4092, "farmersdelight:wooden_basket[facing=up]")
        put(3440, 0, -4090, "handcrafted:spruce_cupboard[facing=west,type=1]"); put(3440, 1, -4090, "supplementaries:candle_holder[face=floor,facing=west,candles=2,lit=true]")
        put(3440, 0, -4089, "another_furniture:spruce_table[facing=north]"); put(3440, 1, -4089, "handcrafted:wood_crockery_combo[facing=west]"); put(3439, 0, -4089, "another_furniture:spruce_chair[facing=east]")
        put(3440, 0, -4087, "barrel[facing=west]"); put(3440, 1, -4087, "barrel[facing=west]"); put(3440, 0, -4086, "supplementaries:flax_block[facing=west]"); put(3440, 0, -4085, "hay_block[axis=x]"); put(3440, 0, -4084, "hay_block[axis=x]"); put(3440, 1, -4084, "hay_block[axis=z]")
        for z in (-4088, -4087, -4086): put(3436, 2, z, "another_furniture:spruce_shelf[facing=east,horizontal=%s]" % {-4088: "left", -4087: "middle", -4086: "right"}[z])
        put(3437, 0, -4090, "farmersdelight:canvas_rug"); put(3438, 0, -4090, "farmersdelight:canvas_rug"); put(3438, 0, -4089, "farmersdelight:canvas_rug")
        for x, y, z in ((3440, 3, -4084), (3436, 3, -4092), (3436, 3, -4084)): put(x, y, z, "cobweb")

    def hide(self):
        """the hatches in the streets were too plain: only grates like the others now, and no ladders under them"""
        for x, y, z in self.hatches:
            self.set(x, y, z, "iron_trapdoor[facing=north,half=top,open=false]")
            for q in range(F, y):
                if "ladder" in self.put.get((x, q, z), ""): self.set(x, q, z, "air")
        self.hatches = []

    def clear_walks(self):
        """webs hang over the water of the small drains, not across the walk"""
        for (x, y, z), b in list(self.put.items()):
            if b != "cobweb" or y > F + 1: continue
            if (x, z) in self.inside:
                self.set(x, y, z, "air"); near = [(x + a, z + c) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + a, z + c) in self.channel and self.put.get((x + a, F + 2, z + c)) == "air"]
                if near and self.r2.random() < .5: self.set(near[0][0], F + 2, near[0][1], "cobweb")
            elif x in (3600, 3601) and z < -4218: self.set(x, y, z, "air")

    def ways(self, goals):
        """from every cell of the tunnels the next one towards the goals, and how far: {cell: (far, next)}"""
        import heapq
        out = {g: (0, None) for g in goals}; q = [(0, g) for g in goals]
        while q:
            d, c = heapq.heappop(q)
            if d > out[c][0]: continue
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                o = (c[0] + a, c[1] + b)
                if o not in self.inside: continue
                n = d + (7 if o in self.deep else 2 if o in self.channel and o not in self.bridge else 1)
                if n < out.get(o, (1e9,))[0]: out[o] = (n, c); heapq.heappush(q, (n, o))
        return out

    def walk_near(self, x, z): return min((c for c in self.inside - self.channel), key=lambda c: abs(c[0] - x) + abs(c[1] - z))

    def open_up(self):
        """"i also dont want every entrance to be behind a hidden door": the tavern and the market are open to whoever finds them (the wall in the inn's cellar stays hidden, as Dylan said after)"""
        self.doors = [d for d in self.doors if d["name"] not in ("tavern", "black market")]
        self.fill(3381, F, -4084, 3384, F + 2, -4083, "spruce_log"); self.fill(3382, F, -4084, 3383, F + 1, -4083, "air"); self.fill(3381, F + 2, -4084, 3384, F + 2, -4083, "spruce_log[axis=x]")
        self.sign(3382, F + 2, -4085, "north", "", "THE DROWNED", "RAT", wood="dark_oak")
        for x in (3381, 3384): self.set(x, F + 1, -4085, "supplementaries:sconce_wall[facing=north,lit=true]")
        self.fill(3412, F, -4101, 3413, F + 2, -4098, "spruce_log[axis=y]"); self.fill(3412, F, -4100, 3413, F + 1, -4099, "air"); self.fill(3412, F + 2, -4101, 3413, F + 2, -4098, "spruce_log[axis=z]")
        for z in (-4101, -4098): self.set(3414, F + 1, z, "supplementaries:sconce_wall_green[facing=east,lit=true]")

    def blood(self):
        """somebody was dragged: to the gators' nest, to the spiders' cave, and to a wall under the graves that isn't one"""
        n = 0
        for start, goal, name in (((3349, -4143), (3306, -4132), "nest"), ((3560, -4187), (3600, -4217), "spiders"), ((3404, -4172), (3418, -4197), "crypt")):
            way = self.ways([self.walk_near(*goal)]); c = self.walk_near(*start); total = way[c][0]; drag = 0
            while c:
                part = 1 - way[c][0] / total; x, z = c; c = way[c][1]
                if drag <= 0 and self.r2.random() < .1 + .1 * part: drag = self.r2.choice([2, 2, 3, 4])
                if drag <= 0 and self.r2.random() > .22 + .2 * part: continue
                drag -= 1; under = self.put.get((x, F - 1, z), "")
                if self.put.get((x, F, z)) in ("air", "moss_carpet") and "water" not in under and not any(k in under for k in ("air", "stairs", "ladder")):
                    self.set(x, F, z, "redstone_wire"); n += 1
        self.notes.append(f"blood: {n}")

    def move_crypt(self):
        """it lay right beside the gators' nest ("i dont like that the gator pit and the monster room are right next to each other"): now under the
        graves by the Miners' Guild, off Guild Street. What was there before closes up again"""
        dx, dz = 118, -95; box = [(x, y, z) for x in range(3291, 3310) for y in range(F - 1, F + 6) for z in range(-4117, -4105)]
        was = {p: (self.put[p], self.nbt.get(p)) for p in box}
        for p in box: self.set(*p, self.was(*p).replace("minecraft:", "", 1))
        for (x, y, z), (b, n) in was.items(): self.set(x + dx, y, z + dz, self.brick(low=True) if z == -4106 else b, n)
        for x, y in ((3300, F), (3300, F + 1), (3301, F + 1)): self.set(x, y, -4105, self.brick(low=True))
        self.fill(3417, F - 1, -4200, 3419, F + 2, -4199, lambda: self.brick(low=True)); self.fill(3418, F, -4201, 3418, F + 1, -4199, "air")
        self.doors = [d for d in self.doors if d["name"] != "crypt"]; self.secret("crypt", [(3418, F, -4198), (3418, F + 1, -4198)], (3419, F + 1, -4198)); self.hand((3417, F + 1, -4199), "crypt")
        self.gloom = (3409, -4212, 3427, -4199)

    def second(self):
        self.r2 = random.Random("sewer, second round"); self.r = random.Random("bricks, second round")
        self.move_crypt(); self.hide(); self.clear_walks(); self.outfall(); self.open_drain(); self.dry_well(); self.cellars(); self.mill(); self.open_up(); self.blood(); self.third()
        self.line_sets = [(MAINS, DRAINS), (sewer_east.MAINS, sewer_east.DRAINS)]; self.boards(); self.soul_light(); self.moss(); self.leaves(); self.quiet(); self.beats(); self.loose()

    def all(self):
        self.tunnels(); self.lamps(); self.holes(); self.dress(); self.tavern(); self.market(); self.mint(); self.den(); self.landing(); self.nest(); self.crypt(); self.seals(); self.openings(); self.more_light(); self.loose()
        for at, box in (((3500, F - 2, -4167), [3470, -4172, 3532, -4164]), ((3400, F - 2, -4087), [3370, -4090, 3432, -4084]), ((3565, F - 2, -4189), [3530, -4192, 3602, -4186]), ((3440, F - 2, -4138), [3414, -4141, 3500, -4136])): self.gators.append({"at": list(at), "box": box})
        self.rats = [[3382, F, -4140], [3350, F, -4089], [3366, F, -4100], [3430, F, -4136], [3460, F, -4165], [3405, F, -4170], [3400, F, -4099]]
        self.second()

    def loose(self):
        """gravel and sand with nothing under it would fall"""
        for (x, y, z), b in list(self.put.items()):
            if b in ("gravel", "sand"):
                under = self.put.get((x, y - 1, z)) or self.was(x, y - 1, z)
                if under.replace("minecraft:", "").split("[")[0] in ("air", "cave_air", "water", "lava"): self.put[x, y, z] = "mossy_cobblestone"
    def dark(self):
        """where one can stand in the dark, out of the old works: there monsters come up"""
        from collections import deque
        light, q = {}, deque()
        for p, b in self.put.items():
            n = b.split("[")[0]; v = 15 if n in ("lantern", "glowstone", "lava_cauldron") else 10 if n == "soul_lantern" else 14 if "sconce" in n else 7 if n == "glow_lichen" else int(b.split("level=")[1][0]) if n == "light" else 0
            if v: light[p] = v; q.append(p)
        through = lambda b: any(k in b for k in ("air", "water", "lantern", "web", "carpet", "vine", "lichen", "bars", "trapdoor", "mushroom", "ladder", "sign", "chain", "fence", "slab", "stairs", "skull", "redstone", "light["))
        while q:
            x, y, z = p = q.popleft(); v = light[p] - 1
            if v < 1: continue
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                o = (x + d[0], y + d[1], z + d[2])
                if light.get(o, 0) < v and through(self.put.get(o, "stone")): light[o] = v; q.append(o)
        return [p for p, b in self.put.items() if b == "air" and not old(p[0], p[2]) and not (self.gloom[0] <= p[0] <= self.gloom[2] and self.gloom[1] <= p[2] <= self.gloom[3]) and p[2] > -4200 and light.get(p, 0) == 0 and self.put.get((p[0], p[1] - 1, p[2]), "air") not in ("air", "water")]

    def clash(self):
        """what people made, or what holds something, that this would replace"""
        import re
        nat = re.compile(r"stone$|deepslate$|dirt$|gravel|sand$|clay|_ore$|tuff|granite$|diorite$|andesite$|air$|water$|lava$|grass|podzol|mud|calcite|moss|kelp|lichen|dripstone|dirt_path|obsidian|magma|mossy_cobblestone|cobblestone$|bubble|roots|mushroom|web|glow_ink")
        c = defaultdict(list)
        for p in self.put:
            n = self.was(*p).split("[")[0].split(":")[1]
            if not nat.search(n): c[n].append(p)
        return c


if __name__ == "__main__":
    s = Sewer(sys.argv[1]); s.all()
    for n in s.notes: print(n)
    print(len(s.put), "blocks", Counter(b.split("[")[0] for b in s.put.values()).most_common(12))
    d = s.dark(); print("dark", len(d), d[:12])
    for n, at in sorted(s.clash().items(), key=lambda q: -len(q[1])): print("  over", n, len(at), at[:4])
    pickle.dump({k: getattr(s, k) for k in ("put", "nbt", "doors", "hatches", "gators", "rats", "folk", "breaks", "calm", "patrols")}, open(sys.argv[2], "wb"))
    import json
    s.doors.append(crypt.DOOR); s.calm = sorted({tuple(c) for c in s.calm + crypt.CALM + ridge_cave.CALM})  # under the church, and where a cave opens by the pens
    rows = lambda l: "[\n    " + ",\n    ".join(json.dumps(e) for e in l) + "\n  ]"
    (Path(__file__).parents[2] / "kubejs/data/fotf/reece/sewer.json").write_text("{\n  " + ",\n  ".join(f'"{k}": {rows(getattr(s, k))}' for k in ("doors", "hatches", "gators", "rats", "folk", "calm", "patrols")) + "\n}\n", encoding="utf-8", newline="\n")
