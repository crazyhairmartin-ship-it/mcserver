"""The crypt under Reece's church, made larger (Dylan, 2027-01-01: "can you help me expand the crypt below the church next").

    python tools/reece/crypt.py GRID.pkl PLAN.pkl      GRID: what sewer_grid.py read; PLAN: {(x, y, z): block state}, chests, signs, the door

The room there was stays as it is. A stair in its north wall goes down to the burial hall, level with the sewers: the first two of Reece on
their tomb, a place in the wall for every family, an altar, a bone room, and a stone that opens on Fountain Street's tunnel. Behind a heavy door in
the bone room a stair goes down to the old dead: galleries nobody has lit, a king's tomb, and black water. What comes up by itself comes up only there.
West of the old room a long empty tunnel lay ("im not sure whe i put it there, you can use it"): the walk of the trades, and at its end, where the
floor has gone, a way down into the old works of the sewer.
DOOR and CALM go into kubejs/data/fotf/reece/sewer.json along with the sewer's own (sewer.py)."""
import json
import pickle
import random
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

F, D = 53, 42  # where one stands: in the hall, and below
CALM = [[x, z] for x in range(3373 >> 3, (3391 >> 3) + 1) for z in range(-4111 >> 3, (-4092 >> 3) + 1)] + [[x, -4102 >> 3] for x in range(3328 >> 3, 3373 >> 3)]
NICHE = {"south": (0, 1), "north": (0, -1)}
STATUE = {"caped": 14, "goodwife": 9, "elder": 10, "king": 12, "dark": 15}
LYING, PRAYING, HANDS = 20, 15, 3
# who lies there, lower and upper; the west wall is the door's
FAMILIES = [("south", 3375, ("Thatcher", "Under a roof", "that won't leak"), ("Harrow", "Turned the field,", "then lay in it")), ("south", 3379, ("Alder", "Tall while they", "stood"), ("Fenn", "Knew the marsh.", "It knew them")),
            ("south", 3383, ("Lindley", "Said little.", "Meant all of it"), ("Barrow", "Well named, as", "it turned out")), ("south", 3387, ("Moss", "Slow to come,", "slow to leave"), ("Reed", "Bent, and never", "broke")),
            ("north", 3375, ("Wickham", "Three to a room,", "even now"), ("Marsh", "Mind your feet", "")), ("north", 3379, ("Flint", "Struck once.", "Lit the house"), ("Greenwood", "Bring no flowers.", "Plant something")),
            ("north", 3387, ("Barley", "There's bread", "in the morning"), ("Appleby", "Not far from", "the tree"))]
TRADES = [("MINERS", "Deep enough"), ("BAKERS", "Up early. Now", "let them lie"), ("FISHERS", "The lake gave", "some of us back"), ("SMITHS", "The fire's out"), ("SHEPHERDS", "Counted, and", "all in"),
          ("FERRYFOLK", "Paid both ways"), ("THE WATCH", "Off duty"), ("WOODCUTTERS", "Down it came"), ("MASONS", "Built this.", "Moved in"), ("STRANGERS", "No name given.", "Welcome anyway")]
BOOK = ["The Count of the Crypt\n\nKept by whoever keeps the keys.\n\nIf you can read this you've a light. Leave it burning for the next one.",
        "First came two, by water, with a goat. The goat isn't buried here. It wandered off and did very well.\n\nAfter them, every name on these walls.",
        "We're asked why the bones are in the side room. 'Tis because folk kept dying and the hall didn't grow.\n\nThey don't mind. They're in company.",
        "The heavy door is heavy for a reason. What lies below was here before the two and the goat.\n\nWe counted down there once. We counted again on the way out, and there was one more.\n\nKeep it shut."]


class Crypt:
    def __init__(self, grid):
        self.X0, self.Y0, self.Z0, self.G, self.N = pickle.load(open(grid, "rb")); self.r = random.Random("crypt"); self.put, self.nbt, self.doors = {}, {}, []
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
    def worn(self): return self.r.choice(["mossy_stone_bricks"] * 3 + ["cracked_stone_bricks"] * 3 + ["stone_bricks"] * 2 + ["mossy_cobblestone", "cobblestone"])
    def room(self, x1, z1, x2, z2, y, high, wall, floor):
        self.fill(x1 - 1, y - 1, z1 - 1, x2 + 1, y + high, z2 + 1, wall); self.fill(x1, y - 1, z1, x2, y - 1, z2, floor); self.fill(x1, y, z1, x2, y + high - 1, z2, "air")
    def sign(self, x, y, z, facing, *lines, wood="dark_oak", glow=False):
        text = ",".join("'" + json.dumps({"text": l}, ensure_ascii=False).replace("\\", "\\\\").replace("'", "\\'") + "'" for l in (list(lines) + [""] * 4)[:4])
        self.set(x, y, z, f"{wood}_wall_sign[facing={facing}]", "{front_text:{color:\"%s\",has_glowing_text:0b,messages:[%s]}}" % ("white" if wood == "dark_oak" else "black", text))
    def statue(self, x, y, z, facing, who, pose): self.set(x, y, z, f"fotf:statue[facing={facing},figure={STATUE[who]},pose={pose}]")
    def candle(self, x, y, z, n=2, facing="north"): self.set(x, y, z, f"supplementaries:candle_holder[face=floor,facing={facing},candles={n},lit=true]")

    def stair(self):
        """out of the old room's north wall, down along it"""
        self.fill(3372, 57, -4109, 3376, 62, -4105, self.brick)
        self.fill(3373, 59, -4108, 3375, 61, -4106, "air"); self.fill(3373, 58, -4108, 3375, 58, -4106, "polished_andesite")
        self.fill(3373, 60, -4105, 3375, 61, -4105, "air"); self.fill(3373, 61, -4104, 3375, 62, -4104, "air")
        for x in range(3373, 3376): self.set(x, 60, -4104, "stone_brick_stairs[facing=south]"); self.set(x, 59, -4105, "stone_brick_stairs[facing=south]")
        for k in range(6):
            x, y = 3376 + k, 58 - k
            self.fill(x, y - 1, -4109, x, y + 5, -4105, self.brick); self.fill(x, y + 1, -4108, x, y + 4 - (k == 0), -4106, "air"); self.fill(x, y, -4108, x, y, -4106, "stone_brick_stairs[facing=west]")
        for x in (3372, 3376): self.candle(x, 61, -4103, 3)
        # the steps under the hatch by the church wall: no more jumping
        self.set(3380, 61, -4101, "cobblestone_stairs[facing=south]"); self.set(3380, 62, -4100, "cobblestone_stairs[facing=south]")
        # the foot of it
        self.room(3382, -4108, 3384, -4106, F, 5, self.brick, "polished_andesite"); self.fill(3381, F, -4108, 3381, F + 4, -4106, "air"); self.fill(3381, F, -4108, 3381, F, -4106, "stone_brick_stairs[facing=west]")
        self.set(3383, F + 4, -4107, "soul_lantern[hanging=true]")

    def hall(self):
        x1, z1, x2, z2 = 3374, -4103, 3390, -4093
        self.room(x1, z1, x2, z2, F, 6, self.brick, lambda: self.r.choice(["stone_bricks"] * 3 + ["andesite", "cracked_stone_bricks", "stone"]))
        self.fill(3382, F, -4105, 3384, F + 3, -4104, "air"); self.fill(3382, F - 1, -4105, 3384, F - 1, -4104, "polished_andesite")
        for x, f in ((3382, "west"), (3384, "east")):
            for z in (-4105, -4104): self.set(x, F + 3, z, f"stone_brick_stairs[facing={f},half=top]")
        self.fill(x1, F - 1, -4099, 3387, F - 1, -4097, "polished_andesite")
        for x in (3377, 3381, 3385):
            for z in (-4101, -4095):
                self.fill(x, F, z, x, F + 5, z, "stone_bricks"); self.set(x, F, z, "chiseled_stone_bricks"); self.set(x, F + 4, z, "chiseled_stone_bricks")
                out = -1 if z == -4101 else 1
                self.set(x, F + 5, z + out, f"stone_brick_stairs[facing={'south' if out < 0 else 'north'},half=top]"); self.set(x, F + 5, z + 2 * out, f"stone_brick_stairs[facing={'north' if out < 0 else 'south'},half=top]")
            self.set(x, F + 5, -4100, "stone_brick_stairs[facing=north,half=top]"); self.set(x, F + 5, -4096, "stone_brick_stairs[facing=south,half=top]"); self.fill(x, F + 5, -4099, x, F + 5, -4097, "stone_brick_slab[type=top]")
            self.set(x, F + 5, -4098, "stone_bricks"); self.set(x, F + 4, -4098, "soul_lantern[hanging=true]")
        for z in (-4101, -4095):
            for x in (3374, 3378, 3382, 3386): self.set(x, F + 5, z, "stone_brick_stairs[facing=west,half=top]"); self.set(x + 2, F + 5, z, "stone_brick_stairs[facing=east,half=top]") if x < 3386 else None
        # the families, in the long walls
        for side, x, low, high in FAMILIES:
            d = 1 if side == "south" else -1; w = z2 + 1 if d > 0 else z1 - 1; face = "north" if d > 0 else "south"; near = w - d
            self.fill(x - 1, F - 1, w + d, x + 1, F + 5, w + d, self.brick)
            for y, (name, *words) in ((F, low), (F + 2, high)):
                what = ["supplementaries:urn", "supplementaries:urn", "skeleton_skull[rotation=%d]" % (0 if d > 0 else 8), "potted_white_tulip", "potted_lily_of_the_valley", "potted_fern"]; self.r.shuffle(what)
                self.set(x - 1, y, w, what[0]); self.candle(x, y, w, self.r.choice([1, 2, 3]), facing=face); self.set(x + 1, y, w, what[1])
                self.fill(x - 1, y + 1, w, x + 1, y + 1, w, "stone_bricks"); self.sign(x, y + 1, near, face, name.upper(), *words)
        for x in (3377, 3381, 3385):
            for w in (z1 - 1, z2 + 1): self.fill(x, F, w, x, F + 4, w, "polished_andesite")
        # the first two
        self.fill(3379, F, -4099, 3381, F, -4097, "polished_andesite"); self.set(3379, F, -4098, "chiseled_stone_bricks"); self.set(3381, F, -4098, "chiseled_stone_bricks")
        self.statue(3380, F + 1, -4099, "east", "caped", LYING); self.statue(3380, F + 1, -4097, "east", "goodwife", LYING)
        for x in (3379, 3381): self.candle(x, F + 1, -4098, 3)
        self.sign(3378, F, -4098, "west", "THE FIRST TWO", "They came by", "water, and they", "stayed")
        # the altar, on a step, and one who prays behind it
        self.fill(3388, F, -4101, 3390, F, -4095, "polished_andesite")
        for z in range(-4101, -4094): self.set(3387, F, z, "stone_brick_stairs[facing=east]")
        self.fill(3389, F + 1, -4099, 3389, F + 1, -4097, "smooth_stone_slab[type=double]"); self.fill(3389, F + 2, -4099, 3389, F + 2, -4097, "white_carpet"); self.candle(3389, F + 2, -4099, 3, facing="west"); self.candle(3389, F + 2, -4097, 3, facing="west")
        self.fill(3392, F, -4100, 3392, F + 5, -4096, self.brick); self.fill(3391, F + 1, -4098, 3391, F + 3, -4098, "air"); self.set(3391, F + 1, -4098, "chiseled_stone_bricks"); self.statue(3391, F + 2, -4098, "west", "elder", PRAYING); self.set(3391, F + 4, -4098, "stone_bricks")
        for z in (-4100, -4096): self.set(3390, F + 2, z, "supplementaries:sconce_wall_soul[facing=west,lit=true]")
        pages = ",".join("'" + json.dumps({"text": p}).replace("\\", "\\\\").replace("'", "\\'") + "'" for p in BOOK)
        self.set(3388, F + 1, -4095, "lectern[facing=west,has_book=true]", '{Page:0,Book:{id:"minecraft:written_book",Count:1b,tag:{title:"The Count of the Crypt",author:"the keeper of the keys",pages:[%s]}}}' % pages)
        # the stone that gives way, between two benches
        cells = [(x, y, -4098) for x in (3373, 3372, 3371) for y in (F, F + 1)]
        for c in cells: self.set(*c, "mossy_stone_bricks" if c[1] == F else "cracked_stone_bricks")
        for x in (3372, 3373): self.fill(x, F - 1, -4099, x, F + 2, -4097, self.brick); [self.set(x, y, -4098, "mossy_stone_bricks" if y == F else "cracked_stone_bricks") for y in (F, F + 1)]
        knock = [(3373, F + 1, -4097), (3371, F + 1, -4097)]
        for k in knock: self.set(*k, "chiseled_stone_bricks")
        self.doors.append({"name": "church crypt", "cells": [[*c, "minecraft:" + self.put[c]] for c in cells], "knock": [list(k) for k in knock]})
        for z in (-4102, -4094): self.set(3374, F, z, "supplementaries:urn")

    def bones(self):
        x1, z1, x2, z2 = 3386, -4111, 3390, -4106
        wall = lambda: self.r.choice(["bone_block[axis=x]", "bone_block[axis=y]", "bone_block[axis=z]", "stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks"])
        self.room(x1, z1, x2, z2, F, 4, wall, lambda: self.r.choice(["stone_bricks", "cracked_stone_bricks", "andesite", "cobblestone"])); self.fill(x1 - 1, F + 4, z1 - 1, x2 + 1, F + 4, z2 + 1, self.brick); self.fill(x1 - 1, F - 1, z1 - 1, x1 - 1, F - 1, z2 + 1, self.brick)
        self.fill(3385, F, -4107, 3385, F + 1, -4107, "air"); self.set(3385, F - 1, -4107, "polished_andesite"); self.set(3385, F + 2, -4107, "stone_bricks")
        for z in range(z1, z2 + 1):
            if z % 2: self.fill(3391, F + 1, z, 3391, F + 1, z, "skeleton_skull[rotation=4]"); self.set(3391, F + 2, z, "stone_bricks")
            self.set(3392, F + 1, z, "stone_bricks")
        for x in (3387, 3389): self.set(x, F + 1, -4112, "skeleton_skull[rotation=0]"); self.set(x, F + 1, -4113, "stone_bricks"); self.set(x, F, -4111, "bone_block[axis=x]")
        for x in (3388, 3389): self.set(x, F, -4106, "bone_block[axis=x]")
        self.candle(3388, F + 1, -4106, 3); self.set(3389, F + 1, -4106, "skeleton_skull[rotation=7]"); self.set(3390, F, -4111, "bone_block[axis=y]"); self.set(3390, F + 1, -4111, "skeleton_skull[rotation=2]")
        self.set(3388, F + 3, -4109, "soul_lantern[hanging=true]")
        # the heavy door, and the stair behind it
        for z, hinge in ((-4111, "right"), (-4110, "left")):
            for y, half in ((F, "lower"), (F + 1, "upper")): self.set(3385, y, z, f"dark_oak_door[facing=west,half={half},hinge={hinge},open=false]")
        for z in (-4111, -4110): self.set(3385, F - 1, z, "polished_andesite"); self.set(3385, F + 2, z, "chiseled_stone_bricks")
        self.sign(3386, F + 2, -4110, "east", "Below lie", "the old dead.", "Some of them", "lightly")
        for k in range(11):
            x, y = 3384 - k, 52 - k
            self.fill(x, y - 1, -4112, x, y + 4, -4109, self.worn); self.fill(x, y + 1, -4111, x, y + 3, -4110, "air"); self.fill(x, y, -4111, x, y, -4110, "stone_brick_stairs[facing=east]")
        for k in range(2, 11, 4): self.set(3384 - k, 52 - k + 3, -4111, "supplementaries:sconce_wall_soul[facing=south,lit=true]")

    def below(self):
        inside = {}
        def dig(x1, z1, x2, z2, high=4):
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1): inside[x, z] = max(high, inside.get((x, z), 0))
        dig(3371, -4111, 3373, -4090); dig(3371, -4092, 3390, -4090); dig(3371, -4107, 3390, -4105); dig(3388, -4107, 3390, -4090); dig(3359, -4100, 3371, -4098)  # the galleries
        hall = (3376, -4102, 3385, -4096); dig(*hall, 5); dig(3374, -4100, 3375, -4098, 3); dig(3386, -4100, 3387, -4098, 3)
        room = (3351, -4103, 3358, -4095); dig(*room, 4)
        keep = set(self.put)
        for (x, z), h in inside.items():
            for a in range(-1, 2):
                for b in range(-1, 2):
                    for y in range(D - 1, D + h + 1):
                        if (x + a, z + b) not in inside and (x + a, y, z + b) not in self.put: self.set(x + a, y, z + b, self.worn)
        for (x, z), h in inside.items():
            for y in range(D, D + 6):
                if y <= D + h and (x, y, z) not in keep: self.set(x, y, z, "air" if y < D + h else self.worn())
            self.set(x, D - 1, z, self.r.choice(["cobblestone", "mossy_cobblestone", "packed_mud", "cracked_stone_bricks", "andesite", "coarse_dirt"]))
        for z in (-4111, -4110): self.set(3373, D, z, "air"); self.set(3373, D + 1, z, "air"); self.set(3373, D + 2, z, "air"); self.set(3373, D + 3, z, "air")
        # places for the dead along the galleries: two one above the other, two long
        gallery = lambda x, z: not (hall[0] - 2 <= x <= hall[2] + 2 and hall[1] <= z <= hall[3]) and not (x <= room[2] + 1)
        n = Counter()
        for (x, z) in sorted(inside):
            if not gallery(x, z): continue
            for dx, dz, rot in ((1, 0, 4), (-1, 0, 12), (0, 1, 8), (0, -1, 0)):
                w, back = (x + dx, z + dz), (x + 2 * dx, z + 2 * dz); along = z if dx else x
                if along % 3 == 0 or w in inside or back in inside or any((w[0] + s * dz, w[1] + s * dx) in inside for s in (1, -1)) or (w[0], D + 1, w[1]) in keep or (back[0], D + 1, back[1]) in keep: continue
                if w[1] in (-4112, -4109) or w[0] > 3390 and w[1] < -4104: continue
                for y in range(D - 1, D + 5): self.set(back[0], y, back[1], self.worn)
                for y in (D + 1, D + 3):
                    t = self.r.random(); n["places"] += 1
                    if t < .12: continue  # walled up
                    what = "air" if t < .36 else f"skeleton_skull[rotation={rot}]" if t < .6 else f"bone_block[axis={'z' if dx else 'x'}]" if t < .8 else "supplementaries:urn" if t < .9 else "cobweb" if t < .96 else None
                    if what: self.set(w[0], y, w[1], what)
                    else: self.candle(w[0], y, w[1], 1); n["lights"] += 1
        # nobody can say who
        self.fill(3380, D, -4099, 3382, D, -4099, "polished_deepslate"); self.fill(3379, D - 1, -4100, 3383, D - 1, -4098, "polished_deepslate"); self.statue(3381, D + 1, -4099, "west", "king", LYING)
        self.sign(3379, D, -4099, "west", "Who lies here", "nobody wrote", "down. Nobody", "dared", wood="dark_oak")
        for z in (-4101, -4097): self.statue(3384, D, z, "west", "dark", HANDS); self.set(3377, D, z, "irons_spellbooks:brazier_soul[hanging=false,lit=true]")
        self.set(3385, D, -4099, "chest[facing=west]", '{LootTable:"minecraft:chests/stronghold_corridor"}')
        for x in (3376, 3385):
            for z in (-4102, -4096): self.fill(x, D, z, x, D + 4, z, "stone_bricks"); self.set(x, D + 3, z, "chiseled_stone_bricks")
        # the room at the end, where they get up again
        self.set(3352, D, -4099, "spawner", '{SpawnData:{entity:{id:"minecraft:skeleton"}},SpawnPotentials:[],SpawnCount:2s,SpawnRange:4s,MaxNearbyEntities:4s,RequiredPlayerRange:12s,MinSpawnDelay:300s,MaxSpawnDelay:800s,Delay:100s}')
        self.set(3351, D, -4101, "chest[facing=east]", '{LootTable:"minecraft:chests/simple_dungeon"}'); self.set(3351, D, -4097, "bone_block[axis=x]"); self.set(3351, D + 1, -4097, "skeleton_skull[rotation=12]")
        for x, z in ((3354, -4102), (3356, -4102), (3354, -4096), (3356, -4096)): self.fill(x, D, z, x, D, z, "smooth_stone_slab[type=double]"); self.set(x, D + 1, z, "skeleton_skull[rotation=%d]" % self.r.randrange(16)) if self.r.random() < .6 else None
        for x, y, z in ((3351, D + 3, -4103), (3358, D + 3, -4103), (3358, D + 3, -4095), (3390, D + 3, -4090), (3371, D + 3, -4090), (3388, D + 3, -4107), (3376, D + 3, -4107), (3384, D + 3, -4092)): self.set(x, y, z, "cobweb")
        # black water, behind a wall that fell
        for x in range(3391, 3401):
            for z in range(-4113, -4101):
                e = ((x - 3394.5) / 5.2) ** 2 + ((z + 4107) / 5.4) ** 2 + self.r.uniform(-.09, .09)
                if e > 1: continue
                top = D + 4 if e < .45 else D + 3 if e < .75 else D + 2
                for y in range(D, top + 1):
                    if (x, y, z) not in keep: self.set(x, y, z, "air")
                wet = "water" in self.was(x, D - 2, z) or "water" in self.was(x, D - 1, z); self.set(x, D - 1, z, "water" if wet else self.r.choice(["stone", "cobblestone", "mossy_cobblestone"]))
        for z in range(-4107, -4104):
            for y in range(D, D + 3): self.set(3391, y, z, "air")
            self.set(3391, D - 1, z, "cobblestone")
        self.set(3391, D, -4105, "mossy_cobblestone"); self.set(3391, D + 2, -4107, "cobblestone")
        self.notes = dict(n)

    def trades(self):
        """the walk of the trades: x 3316 to 3368, two high under the houses, three where the ground above allows"""
        W, N_, S_ = 61, -4104, -4100; high = lambda x: 3 if x <= 3356 else 2
        for x in range(3315, 3370):
            old = x < 3336; wall = self.worn if old else self.brick; h = high(x)
            for z in (N_, S_): self.fill(x, W - 1, z, x, W + h - 1, z, wall)
            if h == 3: self.fill(x, W + 3, N_, x, W + 3, S_, wall)
            if x < 3369: self.fill(x, W - 1, -4103, x, W - 1, -4101, lambda: self.r.choice(["cobblestone", "mossy_cobblestone", "cracked_stone_bricks", "coarse_dirt"] if old else ["stone_bricks", "stone_bricks", "cracked_stone_bricks", "cobblestone", "andesite"])); self.fill(x, W, -4103, x, W + h - 1, -4101, "air")
        # a door to the old room
        self.fill(3369, W - 1, -4103, 3369, W + 1, -4101, self.brick); self.fill(3369, W, -4102, 3369, W + 1, -4102, "air"); self.set(3370, W - 1, -4102, "cobblestone")
        for y, half in ((W, "lower"), (W + 1, "upper")): self.set(3370, y, -4102, f"dark_oak_door[facing=west,half={half},hinge=left,open=false]")
        # bays of three with a pier between
        names = list(TRADES); n = 0
        for x in range(3326, 3368, 4):
            h = high(x + 4)
            for z, d, face in ((N_, -1, "south"), (S_, 1, "north")):
                self.fill(x, W, z, x, W + h - 1, z, "polished_andesite")
                if h == 3: self.set(x, W + 2, z - d, f"stone_brick_stairs[facing={'north' if d < 0 else 'south'},half=top]")
                if x + 3 > 3368: continue
                self.fill(x + 1, W - 1, z + d, x + 3, W + h - 1, z + d, self.worn if x < 3336 else self.brick)
                for y in (W, W + 2)[:h - 1]:
                    what = ["supplementaries:urn", "supplementaries:urn", f"skeleton_skull[rotation={8 if d > 0 else 0}]", f"skeleton_skull[rotation={9 if d > 0 else 1}]", "potted_fern", "air", "cobweb" if x < 3336 else "air"]; self.r.shuffle(what)
                    for k in (1, 3): self.set(x + k, y, z, what[k])
                    lit = y == W and (n + (d > 0)) % 2 == 0; self.candle(x + 2, y, z, 2, facing=face) if lit else self.set(x + 2, y, z, what[2])
                self.fill(x + 1, W + 1, z, x + 3, W + 1, z, "stone_bricks")
                if (n + (d > 0)) % 2 and names: self.sign(x + 2, W + 1, z - d, face, *names.pop())
            if h == 3 and n % 2 == 1: self.set(x + 2, W + 2, -4102, "soul_lantern[hanging=true]")
            n += 1
        # the floor has gone: rubble to go down by, and through the wall into Miners' Rise
        self.fill(3315, F - 1, N_, 3324, W - 1, N_, self.worn); self.fill(3315, F - 1, S_, 3324, W - 1, S_, self.worn); self.fill(3315, F + 3, -4103, 3315, W + 3, -4101, self.worn)
        for k in range(8):
            x, y = 3323 - k, 60 - k
            self.fill(x, y + 1, -4103, x, 63, -4101, "air"); self.fill(x, y - 1, -4103, x, y - 1, -4101, self.worn)
            for z in (-4103, -4102, -4101): self.set(x, y, z, self.r.choice(["cobblestone_stairs", "mossy_cobblestone_stairs", "stone_brick_stairs"]) + "[facing=east]")
        for x in (3314, 3315): self.fill(x, F, -4103, x, F + 2, -4101, "air"); self.fill(x, F - 1, -4103, x, F - 1, -4101, "mossy_cobblestone")
        self.set(3314, F + 2, -4103, "mossy_stone_bricks"); self.set(3315, F, -4101, "cobblestone"); self.set(3315, F + 2, -4101, "cracked_stone_bricks"); self.set(3314, F, -4101, "mossy_cobblestone_slab[type=bottom]")
        for x, y in ((3319, 62), (3316, 59)): self.set(x, y, -4103, "cobweb")
        self.sign(3325, W + 1, -4103, "south", "FLOOR'S GONE", "past here.", "Goes down to", "the old works")

    def tight(self):
        """no water let in from the side or from above, no gravel let down"""
        for (x, y, z), b in list(self.put.items()):
            if b != "air": continue
            for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0)):
                p = (x + d[0], y + d[1], z + d[2])
                if p not in self.put and self.was(*p).split("[")[0] in ("water", "lava", "bubble_column", "gravel", "sand"): self.set(*p, "stone"); self.notes["stopped up"] = self.notes.get("stopped up", 0) + 1

    def all(self): self.stair(); self.hall(); self.bones(); self.below(); self.trades(); self.tight()

DOOR = {"name": "church crypt", "cells": [[x, y, -4098, "minecraft:" + ("mossy_stone_bricks" if y == F else "cracked_stone_bricks")] for x in (3373, 3372, 3371) for y in (F, F + 1)], "knock": [[3373, F + 1, -4097], [3371, F + 1, -4097]]}

if __name__ == "__main__":
    c = Crypt(sys.argv[1]); c.all(); assert c.doors[0] == DOOR, c.doors
    import re
    nat = re.compile(r"^(stone|deepslate|dirt|gravel|sand|clay|.*_ore|tuff|granite|diorite|andesite|air|cave_air|water|podzol|grass_block|coarse_dirt|rooted_dirt)$"); over = Counter()
    for p in c.put:
        n = c.was(*p).split("[")[0]
        if not nat.match(n): over[n, p if len(over) < 40 else 0] += 1
    print(len(c.put), c.notes); print("over:", over)
    pickle.dump({"put": c.put, "nbt": c.nbt}, open(sys.argv[2], "wb"))
