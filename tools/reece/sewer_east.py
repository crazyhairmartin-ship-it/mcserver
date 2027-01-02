"""The east of the sewer, and the town under the town (Dylan, 2027-01-01: "expand the sewers especially on the east side"; "I would like the sewers to
feel like their own version of the city where low lifes live and i would like there to be some intermingling and crime and secrets between above and below").

Part of sewer.py (class Sewer): the third round, after everything that stood before, with chances of its own, so that nothing laid earlier changes.
  the Sink      a hall on a canal under the corn fields: two rows of shacks, one over the other, galleries, a rope of light here and there, a pot on the fire
  the cistern   drowned pillars between Barn Street and Harvest Road; something swims in it
  the nest      behind a wall off Under Lane: where what goes missing in Reece is kept
  the drop      Cowherd Lane breaks off over the gorge
Ways in from above: a bale of hay in the Great Barn, a bookcase at the alchemist's, a bookcase in the observatory.
Who lives there and what they get up to: kubejs/server_scripts/under_life.js."""
import random

F = 53
sewer_MAINS, sewer_DRAINS = {}, {}  # the first round's, filled in by sewer.py
MAINS = {"Sink Canal": [(3530, -4171), (3600, -4171)], "East Road, on": [(3600, -4189), (3626, -4189)]}
DRAINS = {
    "Farm Lane": [(3474, -4185), (3497, -4185), (3497, -4167)], "Vine Lane": [(3440, -4196), (3474, -4196), (3474, -4185)],
    "Harvest Road": [(3526, -4222), (3530, -4222), (3530, -4189)], "Harvest Road, south": [(3530, -4171), (3530, -4140), (3500, -4140)],
    "Pasture Lane": [(3549, -4206), (3549, -4189)], "Thistle Way, south": [(3600, -4189), (3600, -4171)], "Under Lane": [(3600, -4171), (3626, -4171)],
    "Cowherd Lane": [(3626, -4189), (3626, -4108)], "Ridge Lane": [(3626, -4189), (3642, -4189)],
}
SINK = (3552, -4183, 3584, -4159)
SOUL = "soul_lantern[hanging=true]"


class East:
    def more_tunnels(self, mains, drains):
        """as tunnels(), joined to what is there"""
        near = {}
        for wide, lines in ((3, mains), (2, drains)):
            for line in lines.values():
                for (xa, za), (xb, zb) in zip(line, line[1:]):
                    n = max(abs(xb - xa), abs(zb - za))
                    for i in range(n + 1):
                        x, z = round(xa + (xb - xa) * i / n), round(za + (zb - za) * i / n)
                        for dx in range(-wide, wide + 1):
                            for dz in range(-wide, wide + 1):
                                k = near.setdefault((x + dx, z + dz), {3: 9, 2: 9}); k[wide] = min(k[wide], max(abs(dx), abs(dz)))
        inside = {c for c, k in near.items() if k[3] <= 2 or k[2] <= 1}; channel = {c for c, k in near.items() if k[3] <= 1 or (k[2] == 0 and k[3] > 2)}
        deep = {c for c, k in near.items() if k[3] <= 1}; bridge = {c for c, k in near.items() if k[3] == 2 and k[2] == 0}
        drop = lambda x, z: x >= 3622 and z >= -4112  # open over the gorge
        for (x, z), k in near.items():
            if (x, z) in self.near or drop(x, z): continue
            main = k[3] <= 3
            for y in range(F - 3 if main else F - 2, (F + 4 if main else F + 3) + 1): self.set(x, y, z, self.brick(x, z, y <= F))
        for (x, z) in inside - self.inside:
            if drop(x, z) and self.airy(x, F - 1, z): continue
            main = near[x, z][3] <= 2
            for y in range(F, F + (4 if main else 3)): self.set(x, y, z, "air")
            self.set(x, F - 1, z, self.r.choice(["stone_bricks", "stone_bricks", "mossy_stone_bricks", "cobblestone", "mossy_cobblestone", "andesite"]))
            if (x, z) in channel:
                self.set(x, F - 1, z, "water")
                if (x, z) in deep: self.set(x, F - 2, z, "water"); self.set(x, F - 3, z, self.r.choice(["mud", "mud", "gravel", "clay", "mossy_cobblestone", "stone_bricks"]))
                else: self.set(x, F - 2, z, self.r.choice(["mud", "gravel", "mossy_stone_bricks", "stone_bricks"]))
        for y in (F, F + 1): self.set(3644, y, -4189, "air")  # Ridge Lane ends in a cave
        link = {c for c in channel & self.inside if c not in self.channel} | (bridge - self.channel)
        for (x, z) in link: self.set(x, F - 1, z, "stone_brick_slab[type=top,waterlogged=true]"); self.set(x, F - 2, z, "stone_bricks")
        fresh = inside - self.inside
        for c, k in near.items():
            o = self.near.setdefault(c, {3: 9, 2: 9}); o[3] = min(o[3], k[3]); o[2] = min(o[2], k[2])
        self.channel |= (channel & fresh) - bridge; self.deep |= deep & fresh - bridge; self.bridge |= link; self.inside |= inside
        for (x, z) in fresh - channel:
            main = near[x, z][3] <= 2; y = F + 3 if main else F + 2
            walls = [f for f, dx, dz in (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1)) if (x + dx, z + dz) not in self.inside]
            if walls: self.set(x, y, z, f"{self.r.choice(['stone_brick', 'stone_brick', 'mossy_stone_brick'])}_stairs[facing={walls[0]},half=top]")

    # ---- the hall ----
    def shack(self, x, back, front, y, kind, door):
        """six wide with shared walls; its back at the wall of the hall, its door to the gallery or the street"""
        s = 1 if front > back else -1; r = self.r; out = "south" if s > 0 else "north"; wall = "north" if s > 0 else "south"
        pal = r.choice([["spruce_planks", "spruce_planks", "stripped_spruce_wood"], ["dark_oak_planks", "spruce_planks"], ["oak_planks", "stripped_oak_wood", "spruce_planks"], ["spruce_planks", "mossy_cobblestone", "dark_oak_planks"]])
        for z in range(min(back, front), max(back, front) + 1):
            for a in (x, x + 5):
                for h in range(3):
                    if (a, y + h, z) not in self.shacks: self.set(a, y + h, z, r.choice(pal)); self.shacks.add((a, y + h, z))
        for a in range(x + 1, x + 5):
            for h in range(3): self.set(a, y + h, front, r.choice(pal))
            for z in range(min(back, front - s), max(back, front - s) + 1):
                for h in range(3): self.set(a, y + h, z, "air")
        for a in (x, x + 5):
            for h in range(3): self.set(a, y + h, front, "spruce_log")
        for h in (0, 1): self.set(x + 2, y + h, front, f"spruce_door[facing={wall},half={'lower' if h == 0 else 'upper'},hinge=left,open=false]" if door else "air")
        self.set(x + 4, y + 1, front, r.choice(["iron_bars", "iron_bars", "glass_pane", f"spruce_trapdoor[facing={out},half=bottom,open=true]"]))
        b0, b1, b2 = back, back + s, back + 2 * s; L, M, N, R = x + 1, x + 2, x + 3, x + 4; table = "another_furniture:spruce_table[facing=north]"; candle = lambda n=2: f"supplementaries:candle_holder[face=floor,facing={out},candles={n},lit=true]"
        put = lambda a, h, z, b: self.set(a, y + h, z, b)
        def bag(z, colour): put(L, 0, z, f"camping:sleeping_bag_{colour}[facing=west,part=head]"); put(M, 0, z, f"camping:sleeping_bag_{colour}[facing=west,part=foot]")
        if kind == "home":
            bag(b0, r.choice(["brown", "gray", "green", "red"])); put(R, 0, b0, "barrel[facing=up]"); put(R, 1, b0, candle()); put(R, 0, b2, table); put(R, 1, b2, r.choice(["handcrafted:wood_crockery_combo[facing=west]", "brewery:beer_mug[facing=west]", "supplementaries:jar"])); put(N, 0, b2, "another_furniture:spruce_chair[facing=east]"); put(L, 0, b1, r.choice(["supplementaries:sack", "farmersdelight:wooden_basket[facing=up]", "flower_pot"])); put(N, 0, b1, r.choice(["brown_carpet", "gray_carpet", "farmersdelight:canvas_rug"]))
        elif kind == "bunks":
            bag(b0, "gray"); bag(b2, "brown"); put(R, 0, b0, "barrel[facing=up]"); put(R, 1, b0, candle(1)); put(R, 0, b1, "supplementaries:sack"); put(N, 0, b0, "chest[facing=%s]" % out)
        elif kind == "kitchen":
            put(L, 0, b0, f"farmersdelight:stove[facing={out},lit=true]"); put(M, 0, b0, f"farmersdelight:stove[facing={out},lit=true]"); put(L, 1, b0, f"farmersdelight:cooking_pot[facing={out},support=none]"); put(M, 1, b0, f"farmersdelight:skillet[facing={out}]"); put(N, 0, b0, f"handcrafted:spruce_counter[facing={out},type=1,counter=spruce_planks]"); put(N, 1, b0, "cake"); put(R, 0, b0, "barrel[facing=up]"); put(R, 1, b0, "farmersdelight:rice_bag"); put(R, 0, b1, "farmersdelight:potato_crate"); put(R, 0, b2, "water_cauldron[level=3]"); put(L, 0, b2, table); put(L, 1, b2, candle(3))
        elif kind == "rags":
            for a, c in ((L, "brown_wool"), (M, "gray_wool"), (N, "light_gray_wool")): put(a, 0, b0, c)
            put(L, 1, b0, "red_wool"); put(M, 1, b0, "brown_carpet"); put(R, 0, b0, f"loom[facing={out}]"); put(R, 0, b2, table); put(R, 1, b2, candle()); put(L, 0, b2, "supplementaries:sack[open=true]"); put(L, 0, b1, "white_wool")
        elif kind == "rats":
            for a in (L, M, R): put(a, 0, b0, "supplementaries:cage")
            put(L, 1, b0, "supplementaries:cage"); put(N, 0, b0, "barrel[facing=up]"); put(N, 1, b0, candle()); put(R, 0, b2, "composter[level=3]"); put(R, 1, b0, "cobweb"); bag(b2, "green")
        elif kind == "fortune":
            put(M, 0, b1, "another_furniture:dark_oak_table[facing=north]"); put(M, 1, b1, f"supplementaries:globe_sepia[facing={out}]"); put(M, 0, b0, f"another_furniture:dark_oak_chair[facing={out}]"); put(L, 0, b0, "bookshelf"); put(L, 1, b0, "skeleton_skull[rotation=%d]" % (0 if s > 0 else 8)); put(R, 0, b0, "purple_wool"); put(R, 1, b0, candle(4)); put(N, 0, b0, "purple_carpet"); put(R, 0, b2, "decorated_pot[facing=%s]" % out); put(L, 0, b2, "potted_dead_bush")
        elif kind == "forger":
            put(L, 0, b0, "handcrafted:spruce_desk[facing=%s,type=1]" % out if False else table); put(M, 0, b0, table); put(L, 1, b0, candle(3)); put(M, 1, b0, f"handcrafted:stackable_book[books=3,facing={out},seed=1]"); put(M, 0, b1, f"another_furniture:spruce_chair[facing={wall}]"); put(R, 0, b0, "bookshelf"); put(R, 1, b0, "bookshelf"); put(N, 0, b0, "cartography_table"); put(R, 0, b2, "barrel[facing=up]")
        elif kind == "pawn":
            for a in (M, N, R): put(a, 0, b1, f"handcrafted:dark_oak_counter[facing={out},type=1,counter=spruce_planks]")
            put(N, 1, b1, "supplementaries:hourglass[facing=up]"); put(R, 1, b1, candle()); put(L, 0, b0, f"supplementaries:safe[facing={out},open=false]"); put(M, 0, b0, "air"); put(R, 0, b0, "barrel[facing=up]"); put(R, 1, b0, f"supplementaries:globe[facing={out}]"); put(N, 0, b0, "chest[facing=%s]" % out)

    def sink(self):
        x1, z1, x2, z2 = SINK; top = F + 10; self.shacks = set(); r = self.r
        keep = {(x, y, z): self.put.get((x, y, z)) for x in (x1 - 1, x2 + 1) for z in range(-4173, -4168) for y in range(F - 3, F + 4)}  # where the canal comes in
        self.fill(x1 - 1, F - 4, z1 - 1, x2 + 1, top, z2 + 1, lambda: self.brick(low=True))
        for p, b in keep.items(): b and self.set(*p, b)
        self.fill(x1, F, z1, x2, top - 1, z2, "air"); self.fill(x1, F - 1, z1, x2, F - 1, z2, lambda: r.choice(["cobblestone", "mossy_cobblestone", "stone_bricks", "packed_mud", "packed_mud", "coarse_dirt", "gravel"]))
        self.fill(x1, F - 2, -4172, x2, F - 1, -4170, "water"); self.fill(x1, F - 3, -4172, x2, F - 3, -4170, lambda: r.choice(["mud", "gravel", "clay"]))
        for z in (-4173, -4169): self.fill(x1, F - 1, z, x2, F - 1, z, lambda: r.choice(["stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks"]))
        for x in range(x1 + 4, x2, 8):  # ribs under the vault, on posts along the canal
            self.fill(x, top - 1, z1, x, top - 1, z2, "stone_bricks")
            for z in (-4173, -4169): self.fill(x, F, z, x, top - 2, z, "stone_brick_wall"); self.set(x, top - 2, z, "chiseled_stone_bricks")
        for z in (-4172, -4170):
            for x in range(x1, x2 + 1, 3): self.r.random() < .5 and self.set(x, top - 1, z, "mossy_stone_brick_slab[type=top]")
        # the two rows
        north = [(3552, "kitchen", "bunks"), (3557, "home", "home"), (3562, "rags", "home"), (3567, "home", "forger"), (3572, "rats", "bunks")]
        south = [(3559, "pawn", "home"), (3564, "home", "bunks"), (3569, "fortune", "home"), (3574, "home", "home"), (3579, "bunks", "home")]
        for row, back, front, gal, rail in ((north, z1, z1 + 4, z1 + 5, z1 + 6), (south, z2, z2 - 4, z2 - 5, z2 - 6)):
            a0, a1 = row[0][0], row[-1][0] + 5; s = 1 if front > back else -1
            for x, low, high in row:
                self.shack(x, back, front, F, low, low not in ("kitchen", "pawn", "rags"))
                self.fill(x, F + 3, min(back, front), x + 5, F + 3, max(back, front), lambda: r.choice(["spruce_planks", "spruce_planks", "dark_oak_planks"])); self.shack(x, back, front, F + 4, high, r.random() < .6)
                for z in range(min(back, front), max(back, front) + 1):
                    for a in range(x, x + 6): self.set(a, F + 7, z, r.choice(["spruce_slab[type=bottom]", "spruce_slab[type=bottom]", "dark_oak_slab[type=bottom]", "mossy_cobblestone_slab[type=bottom]"]))
            for x in range(a0, a1 + 1):  # the gallery
                self.set(x, F + 3, gal, r.choice(["spruce_slab[type=top]", "spruce_slab[type=top]", "dark_oak_slab[type=top]"])); self.set(x, F + 3, rail, "spruce_slab[type=top]"); self.set(x, F + 4, rail, "spruce_fence")
                if (x - a0) % 5 == 0: self.fill(x, F, rail, x, F + 2, rail, "spruce_fence"); self.set(x, F + 3, rail, "stripped_spruce_log")
            up = range(a1 + 1, a1 + 5) if s > 0 else range(a0 - 1, a0 - 5, -1)  # and the steps to it
            for n, x in enumerate(up):
                h = F + 3 - n; self.set(x, h, gal, f"spruce_stairs[facing={'west' if s > 0 else 'east'},half=bottom]"); self.set(x, h, rail, f"spruce_stairs[facing={'west' if s > 0 else 'east'},half=bottom]")
                for q in range(F, h): self.set(x, q, gal, "spruce_planks"); self.set(x, q, rail, "spruce_planks")
            self.set(up[0], F + 4, rail, "air")
        # over the water: a high bridge between the galleries, and planks below
        for z in range(z1 + 6, z2 - 5):
            for x in (3564, 3565, 3566): self.set(x, F + 3, z, "spruce_slab[type=top]")
            for x in (3564, 3566): self.set(x, F + 4, z, "spruce_fence")
            self.set(3565, F + 4, z, "air")
        for z in (-4173, -4169): self.fill(3565, F, z, 3565, F + 2, z, "spruce_fence") if False else None
        for x in (3557, 3574):
            for z in (-4172, -4171, -4170): self.fill(x, F - 1, z, x + 1, F - 1, z, "spruce_slab[type=top,waterlogged=true]")
        # the square by the steps, north: the pot everybody eats from
        cx, cz = 3581, -4180
        self.set(cx, F, cz, "campfire[facing=north,lit=true]"); self.set(cx, F + 1, cz, "farmersdelight:cooking_pot[facing=south,support=handle]")
        for x, z, f in ((cx - 2, cz, "west"), (cx + 2, cz, "east"), (cx, cz - 2, "north"), (cx - 2, cz - 1, "west"), (cx + 2, cz - 1, "east")): self.set(x, F, z, f"spruce_stairs[facing={f}]")
        self.set(3584, F, -4183, "barrel[facing=up]"); self.set(3583, F, -4183, "barrel[facing=west]"); self.set(3584, F + 1, -4183, "barrel[facing=west]"); self.set(3579, F, -4183, "supplementaries:sack"); self.set(3584, F, -4182, "supplementaries:sack")
        self.set(3584, F + 1, -4179, "supplementaries:notice_board[facing=west,has_book=false]"); self.set(3584, F, -4179, "spruce_planks"); self.sign(3584, F + 2, -4179, "west", "THE SINK", "What falls,", "lands here.")
        # south west: a patch of mushrooms, and where the boats tie up
        for x in range(3552, 3554):
            for z in range(-4161, -4158): self.set(x, F - 1, z, r.choice(["mycelium", "podzol"])); self.set(x, F, z, r.choice(["brown_mushroom", "red_mushroom", "brown_mushroom", "farmersdelight:brown_mushroom_colony[age=3]"]))
        for z in range(-4162, -4158): self.set(3554, F, z, "spruce_fence" if z != -4160 else "spruce_fence_gate[facing=east]")
        self.fill(3552, F, -4162, 3553, F, -4162, "spruce_fence")
        self.set(3557, F, -4159, "composter[level=6]"); self.set(3556, F, -4159, "barrel[facing=up]")
        # stalls on the street, awnings, rags on a line
        for x, c, g in ((3559, "brown", "farmersdelight:carrot_crate"), (3570, "gray", "supplementaries:jar")):
            self.set(x, F, -4175, "barrel[facing=up]"); self.set(x + 1, F, -4175, f"handcrafted:spruce_counter[facing=south,type=1,counter=dark_oak_planks]"); self.set(x + 1, F + 1, -4175, g); self.set(x, F + 1, -4175, "supplementaries:sack")
        for x in (3578, 3584): self.set(x, F, -4167, "barrel[facing=up]")
        self.set(3584, F, -4165, "supplementaries:sack"); self.set(3562, F, -4167, "supplementaries:sack"); self.set(3572, F, -4167, "spruce_stairs[facing=south]"); self.set(3573, F, -4167, "spruce_stairs[facing=south]")
        for x in (3560, 3569, 3577):  # washing
            for z in range(-4176, -4165): self.set(x, F + 7, z, "supplementaries:rope[north=true,south=true]")
            for z in (-4175, -4173, -4170, -4168): self.set(x, F + 6, z, r.choice(["brown", "gray", "light_gray", "red", "green"]) + "_wool") if r.random() < .0 else None
        # light: warm under the galleries, cold over the water
        for x, z in ((3556, -4178), (3571, -4178), (3568, -4164), (3583, -4164)): self.set(x, F + 2, z, "lantern[hanging=true]")
        for x, z in ((3561, -4171), (3580, -4171), (3571, -4171)): self.set(x, top - 2, z, "chain"); self.set(x, top - 1, z, "chain"); self.set(x, top - 3, z, SOUL)
        for x, z, f in ((3557, -4176, "south"), (3567, -4176, "south"), (3577, -4176, "south"), (3564, -4166, "north"), (3574, -4166, "north"), (3584, -4166, "north")): self.set(x, F + 1, z, f"supplementaries:candle_holder[face=wall,facing={f},candles=3,lit=true]")
        for x, z in ((3559, -4174), (3572, -4167)): self.set(x, F, z, "barrel[facing=up]"); self.set(x, F + 1, z, "supplementaries:candle_holder[face=floor,facing=north,candles=4,lit=true]")
        page = lambda *l: "'" + '{"text":"' + "\\\\n".join(l) + '"}' + "'"
        pages = [page("WHAT IS OWED", "", "Kept by me, Nape.", "Paid is struck out.", "Nothing is struck out."), page("Hob: 41, and a boot", "Yorick A.: 6, for drink", "R. Barrow: 12, and Mabel is not to hear of it", "Perkin W.: 3, dice"), page("A watchman, unnamed: 9. Looks the other way at 1 each.", "", "Coll: pays in his own coin. Refused."), page("The one who comes veiled: nothing. Lends to ME.")]
        self.set(3560, F, -4161, "lectern[facing=east,has_book=true]", '{Page:0,Book:{id:"minecraft:written_book",Count:1b,tag:{title:"What Is Owed",author:"Nape",pages:[' + ",".join(pages) + "]}}}")

    def cistern(self):
        x1, z1, x2, z2 = 3507, -4162, 3523, -4146; h = 8; r = self.r
        self.fill(x1 - 1, F - 6, z1 - 1, x2 + 1, F + h, z2 + 1, lambda: self.brick(low=True)); self.fill(x1, F, z1, x2, F + h - 1, z2, "air"); self.fill(x1, F - 5, z1, x2, F - 1, z2, "water"); self.fill(x1, F - 6, z1, x2, F - 6, z2, lambda: r.choice(["mud", "gravel", "clay", "mossy_stone_bricks"]))
        walk = lambda x, z: x in (x1, x2) or z in (z1, z2) or z == -4154 and not 3512 <= x <= 3513
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if walk(x, z): self.set(x, F - 1, z, r.choice(["stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "mossy_cobblestone"])); self.fill(x, F - 2, z, x, F - 5, z, lambda: self.brick(low=True)) if x in (x1, x2) or z in (z1, z2) else self.set(x, F - 2, z, "stone_brick_stairs[facing=north,half=top,waterlogged=true]")
        for x in (3511, 3515, 3519):
            for z in (-4158, -4150):
                self.fill(x, F - 5, z, x, F + h - 1, z, lambda: self.brick(low=True)); self.set(x, F + h - 2, z, "chiseled_stone_bricks")
                for a, b, f in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")): self.set(x + a, F + h - 1, z + b, f"stone_brick_stairs[facing={f},half=top]")
        for x, z in ((3515, -4154), (3511, -4161), (3519, -4147)): self.set(x, F + h - 1, z, "chain"); self.set(x, F + h - 2, z, "chain"); self.set(x, F + h - 3, z, SOUL)
        # an island with a box on it, if one dares to swim
        self.fill(3517, F - 5, -4148, 3518, F - 1, -4148, lambda: self.brick(low=True)) ; self.chest(3518, F, -4148, "north", "minecraft:chests/shipwreck_treasure"); self.set(3517, F, -4148, "skeleton_skull[rotation=12]")
        for x, z in ((3508, -4157), (3521, -4152), (3513, -4148), (3516, -4160)): self.set(x, F, z, "lily_pad")
        for x, z, b in ((3523, -4150, "barrel[facing=up]"), (3523, -4149, "supplementaries:sack"), (3507, -4160, "barrel[facing=up]")): self.set(x, F, z, b)
        for z in (-4154,):  # doors to Barn Street and Harvest Road
            for xa, xb in ((3502, 3506), (3524, 3528)):
                self.fill(xa, F - 1, z - 1, xb, F + 3, z + 1, lambda: self.brick(low=True)) if False else None
                for x in range(xa, xb + 1):
                    for y in range(F - 1, F + 4):
                        for d in (-1, 0, 1):
                            if (x, y, z + d) not in self.put: self.set(x, y, z + d, self.brick(low=True))
                    for y in range(F, F + 3): self.set(x, y, z, "air")
        self.gators.append({"at": [3515, F - 2, -4152], "box": [x1, z1, x2, z2]}); self.rats.append([3507, F, -4150])
        # the alchemist's: the bookcase, down to a ledge, and down the wall of the cistern
        self.doors.append({"name": "alchemist", "cells": [[3521, y, -4164, self.was(3521, y, -4164)] for y in (70, 71)], "knock": [[3521, 70, -4164], [3521, 71, -4164]]})
        self.pipe(3521, -4164, "west", F + 6, 69); self.set(3521, F + 5, -4164, "stone_bricks"); self.fill(3521, F + 6, -4163, 3521, F + 7, -4163, "air"); self.set(3521, F + 5, -4163, "stone_bricks")
        self.fill(3521, F, -4162, 3521, F + 5, -4162, "ladder[facing=south]")

    def pipe(self, x, z, wall, low, high):
        """a ladder in a brick shaft from low to high"""
        dx, dz = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}[wall]; face = {"east": "west", "west": "east", "south": "north", "north": "south"}[wall]
        for y in range(low, high + 1):
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (a or b) and y < high - 1 and (x + a, y, z + b) not in self.put: self.set(x + a, y, z + b, self.brick(low=True))
            self.set(x, y, z, f"ladder[facing={face}]")

    def magpies(self):
        """what goes missing above"""
        x1, z1, x2, z2 = 3606, -4184, 3619, -4175; r = self.r
        self.room(x1, z1, x2, z2, 5, floor=lambda: r.choice(["spruce_planks", "dark_oak_planks", "dark_oak_planks"]), roof="dark_oak_planks")
        self.secret("magpies", [(3612, y, z) for y in (F, F + 1) for z in (-4174, -4173)], (3613, F + 1, -4173), (3613, F + 1, -4174))
        for x in (3606, 3610, 3615, 3619): self.fill(x, F, z1, x, F + 4, z1, "dark_oak_log")
        self.set(3607, F, z1, "supplementaries:safe[facing=south,open=false]"); self.set(3608, F, z1, "barrel[facing=up]"); self.set(3608, F + 1, z1, "supplementaries:globe[facing=south]"); self.chest(3609, F, z1, "south", "minecraft:chests/village/village_weaponsmith")
        self.set(3611, F, z1, "bookshelf"); self.set(3612, F, z1, "supplementaries:clock_block[facing=south,two_faced=false]"); self.set(3613, F, z1, "bookshelf"); self.set(3611, F + 1, z1, "supplementaries:hourglass[facing=up]"); self.set(3613, F + 1, z1, "supplementaries:candle_holder[face=floor,facing=south,candles=4,lit=true]")
        self.set(3616, F, z1, "barrel[facing=up]"); self.set(3617, F, z1, "barrel[facing=up]"); self.set(3616, F + 1, z1, "farmersdelight:carrot_crate"); self.set(3618, F, z1, "supplementaries:sack"); self.chest(3619, F, -4182, "west", "minecraft:chests/village/village_cartographer")
        for x in range(3610, 3615): self.set(x, F, -4180, "another_furniture:dark_oak_table[facing=north]")
        for x, b in ((3610, "brewery:beer_mug[facing=north]"), (3612, "supplementaries:candle_holder[face=floor,facing=north,candles=3,lit=true]"), (3613, "supplementaries:goblet"), (3614, "handcrafted:stackable_book[books=2,facing=north,seed=1]")): self.set(x, F + 1, -4180, b)
        for x in (3610, 3612, 3614): self.set(x, F, -4179, "another_furniture:dark_oak_chair[facing=north]")
        self.set(3612, F, -4181, "another_furniture:dark_oak_chair[facing=south]")
        for z, c in ((-4178, "red"), (-4176, "brown")): self.set(3619, F, z, f"camping:sleeping_bag_{c}[facing=east,part=head]"); self.set(3618, F, z, f"camping:sleeping_bag_{c}[facing=east,part=foot]")
        self.set(3606, F, -4177, "target"); self.set(3606, F + 1, -4177, "target"); self.set(3606, F, -4176, "supplementaries:sack"); self.set(3606, F, -4180, "supplementaries:cage"); self.set(3606, F, -4181, "decorated_pot[facing=east]")
        for x in (3609, 3616): self.set(x, F + 4, -4178, "chain"); self.set(x, F + 3, -4178, SOUL)
        self.sign(3608, F + 1, -4175, "north", "Take from one,", "never from all.", "Never twice", "the same door.", wood="dark_oak")

    def ways_up(self):
        # the Great Barn: under the hay at the back of the aisle
        y = 71; self.pipe(3526, -4223, "north", F, y - 1)
        for q in range(F, F + 3): self.set(3526, q, -4224, "mossy_stone_bricks")
        self.set(3526, y, -4223, "ladder[facing=south]"); self.hay("barn", 3526, y + 1, -4223, (3526, y + 1, -4224), (3526, y + 2, -4225))
        # the observatory: a bookcase again, and a long ladder to the Sink
        self.doors.append({"name": "observatory", "cells": [[3586, y, -4168, self.was(3586, y, -4168)] for y in (78, 79)], "knock": [[3586, 78, -4168], [3586, 79, -4168]]})
        self.pipe(3586, -4168, "east", F, 77); self.fill(3585, F, -4168, 3585, F + 1, -4168, "air"); self.set(3586, F - 1, -4168, "stone_bricks")
        self.fill(3584, F, -4168, 3584, F + 1, -4168, "air")

    def more_grates(self):
        """the tunnels have no other light ("no lanterns in the main sewer, just moss and grates above, look really good"), so there are more of them"""
        put = [(x, z) for (x, y, z), b in self.put.items() if b.startswith("iron_trapdoor") and y > F + 5]; old = len(put)
        self.line_sets = [(sewer_MAINS, sewer_DRAINS), (MAINS, DRAINS)]
        for name, main, axis, steps in self.lines():
            for x, z in steps[4:-4]:
                if self.old(x, z) or any(abs(x - a) + abs(z - b) < (13 if main else 18) for a, b in put) or SINK[0] - 2 <= x <= SINK[2] + 2 and SINK[1] - 2 <= z <= SINK[3] + 2: continue
                y = self.top(x, z)
                if "path" not in self.was(x, y, z) or not all(self.airy(x, y + k, z) for k in range(1, 5)): continue
                low = F + 5 if main else F + 4
                if any(self.airy(x + a, q, z + b) or "water" in self.was(x + a, q, z + b) for q in range(low, y - 1) for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
                if any((x + a, q, z + b) in self.put for q in range(low, y) for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
                put.append((x, z))
                for q in range(low - 1, y):
                    self.set(x, q, z, "air")
                    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        if low <= q < y - 1: self.set(x + a, q, z + b, self.brick(low=True))
                self.set(x, y, z, "iron_trapdoor[facing=north,half=top,open=false]")
        for x1, z1, x2, z2, roof, most in (SINK + (F + 10, 4), (3507, -4162, 3523, -4146, F + 8, 2)):
            had = len(put)
            for x in range(x1 + 2, x2 - 1):
                for z in range(z1 + 1, z2):
                    y = self.top(x, z)
                    if len(put) - had >= most or "path" not in self.was(x, y, z) or any(abs(x - a) + abs(z - b) < 9 for a, b in put) or not all(self.airy(x, y + k, z) for k in range(1, 5)): continue
                    if self.put.get((x, roof - 1, z)) != "air" or any(self.airy(x + a, q, z + b) for q in range(roof + 1, y - 1) for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
                    put.append((x, z))
                    for q in range(roof, y):
                        self.set(x, q, z, "air")
                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            if roof < q < y - 1: self.set(x + a, q, z + b, self.brick(low=True))
                    self.set(x, y, z, "iron_trapdoor[facing=north,half=top,open=false]")
        self.notes.append(f"grates: {old} before, {len(put)} now: {put[old:]}")

    def leaves(self):
        """dead leaves in the shafts under the grates, so that the light falls in flecks (Dylan's own find). Light fades under leaves: in a deep shaft they hang lower"""
        n = 0
        for (x, y, z), b in list(self.put.items()):
            if not b.startswith("iron_trapdoor") or y <= F + 5 or any(self.put.get((x, q, z)) != "air" for q in range(F + 3, y)): continue
            low = next(q for q in range(y - 1, F, -1) if self.put.get((x + 1, q - 1, z)) == "air" or q == F + 4)
            self.set(x, max(low, min(y - 1, F + 8)), z, "biomesoplenty:dead_leaves[persistent=true]"); n += 1
        self.notes.append(f"leaves under grates: {n}")

    def moss(self):
        """green where the lanterns were: cushions on the walks, curtains on the walls, and the lichen that glows a little"""
        r = random.Random("moss"); n = 0
        for x, z in sorted(self.inside):
            if (x, z) in self.channel or self.old(x, z) or self.put.get((x, F, z)) != "air": continue
            floor = self.put.get((x, F - 1, z), ""); main = self.near[x, z][3] <= 2
            if not any(floor.endswith(w) for w in ("bricks", "cobblestone", "andesite")): continue
            t = r.random()
            if t < .16: self.set(x, F, z, "moss_carpet"); n += 1
            if r.random() < .12 and "mossy" not in floor: self.set(x, F - 1, z, "moss_block")
            for f, a, b in (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1)):
                wall = self.put.get((x + a, F + 1, z + b), "")
                if (x + a, z + b) in self.inside or not (wall.endswith("bricks") or wall.endswith("cobblestone")) or self.put.get((x, F + 1, z)) != "air": continue
                t = r.random()
                if t < .07: self.set(x, F + 1, z, f"glow_lichen[{f}=true]")
                elif t < .15: self.set(x, F + 1, z, f"vine[{f}=true]"); main and self.put.get((x, F + 2, z)) == "air" and self.set(x, F + 2, z, f"vine[{f}=true]")
                break
        self.notes.append(f"moss cushions: {n}")

    def boards(self):
        """arrow boards flat on the walls, blank: the wood is the colour ("i want signpost signs placed on the walls not actual signposts"). Before each
        place where tunnels meet, on every arm of it; two to a block. Only to what is open to all"""
        meet = {c for w in self.line_sets for line in list(w[0].values()) + list(w[1].values()) for c in line}
        spines = [set(steps) for _, _, _, steps in self.lines()]; meet |= {c for i, a in enumerate(spines) for b in spines[:i] for c in a & b}
        marks = {"mangrove": (150, [(3383, -4085)]), "cherry": (150, [(3414, -4100)]), "warped": (150, [(3418, -4087)]), "acacia": (190, [(3552, -4173), (3584, -4173)]),
                 "birch": (80, [(3429, -4153), (3473, -4123), (3384, -4131), (3348, -4140), (3501, -4123), (3411, -4070), (3526, -4221), (3530, -4154)])}
        ways = {w: (far, self.ways([self.walk_near(*g) for g in goals])) for w, (far, goals) in marks.items()}
        yaw = {"south": 90, "west": 0, "north": -90, "east": -180}; n = 0; done = []
        solid = lambda b: b and any(b.endswith(w) for w in ("bricks", "stone", "andesite", "cobblestone")) and "chiseled" not in b
        for mx, mz in sorted(meet):
            if self.old(mx, mz): continue
            arms = [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (mx + 6 * a, mz + 6 * b) in self.channel]
            if len(arms) < 3: continue
            for a, b in arms:
                place = None
                for far in (4, 5, 6):
                    for side in ((1, -1) if (mx + mz + a) % 2 else (-1, 1)):
                        for d in (2, 1):
                            x, z = (mx + a * far, mz + side * d) if a else (mx + side * d, mz + b * far); wx, wz = (x, z + side) if a else (x + side, z)
                            if (x, z) in self.inside and (x, z) not in self.channel and (wx, wz) not in self.inside and self.put.get((x, F + 1, z)) in ("air", "glow_lichen") and solid(self.put.get((wx, F + 1, wz))) and not any(abs(x - p) + abs(z - q) < 7 for p, q in done): place = place or (x, z, wx - x, wz - z)
                if not place: continue
                x, z, i, k = place; facing = {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[i, k]; fi, fk = -i, -k; rows = []
                for wood, (far, way) in ways.items():
                    if (x, z) not in way or not 6 < way[x, z][0] < far: continue
                    c = (x, z)
                    while way[c][1] and max(abs(c[0] - x), abs(c[1] - z)) < 3: c = way[c][1]
                    dx, dz = (c[0] - x, 0) if a else (0, c[1] - z)
                    if dx or dz: rows.append((way[x, z][0], wood, dx * -fk + dz * fi > 0))
                rows = sorted(rows)[:4]
                if not rows: continue
                arm = lambda q: f"{{Active:1b,Left:{int(q[2])}b,Yaw:{yaw[facing]}.0f,WoodType:\"minecraft:{q[1]}\"}}"
                high = self.put.get((x, F + 2, z)) == "air" and solid(self.put.get((x + i, F + 2, z + k))) ; groups = [rows[:2], rows[2:]] if high and len(rows) > 2 else [rows[:2]]
                for g, y in zip(groups if len(groups) == 1 else groups, (F + 2, F + 1) if len(groups) == 2 else (F + 1,)):
                    if g: self.set(x, y, z, f"supplementaries:sign_post_wall[facing={facing}]", "{Waxed:1b,SignUp:" + arm(g[0]) + (",SignDown:" + arm(g[1]) if len(g) > 1 else "") + "}"); n += len(g)
                done.append((x, z))
        self.notes.append(f"arrow boards: {n} in {len(done)} places")

    def soul_light(self):
        """"i only want soul lanterns and candles, moss, and skylights to light the sewers": nothing hangs in the tunnels, soul lanterns and candles in the
        rooms. The cellars of the houses (they lie higher) keep their lamps. That nothing comes up in the dark is seen to by under_life.js"""
        gone = 0; back = {"north": "south", "south": "north", "east": "west", "west": "east"}
        for p, b in list(self.put.items()):
            x, y, z = p; n = b.split("[")[0]
            if n == "light": self.set(*p, "air")
            elif n == "glowstone":
                self.set(*p, "mossy_stone_bricks")
                if self.put.get((x, y + 1, z)) == "water": self.set(x, y + 1, z, "glow_lichen[down=true,waterlogged=true]")
            elif y >= F + 5 and not SINK[0] <= x <= SINK[2]: self.set(*p, SOUL) if b == "lantern[hanging=true]" and (x, z) in ((3429, -4158),) and y < 60 else None
            elif n in ("lantern", "soul_lantern") and (x, z) in self.inside and not (SINK[0] <= x <= SINK[2] and SINK[1] <= z <= SINK[3]): self.set(*p, "air"); gone += 1
            elif n == "lantern": self.set(*p, "soul_" + b)
            elif "sconce_wall" in n: self.set(*p, f"supplementaries:candle_holder[face=wall,facing={b.split('facing=')[1].split(',')[0].rstrip(']')},candles=3,lit=true]")
            elif n == "campfire": self.set(*p, "soul_" + b)
            elif n == "farmersdelight:stove": self.set(*p, b.replace("lit=true", "lit=false"))
            elif n == "lava_cauldron": self.set(*p, "cauldron")
        self.notes.append(f"lanterns out of the tunnels: {gone}")

    def quiet(self):
        """where nothing evil comes up by itself: squares of 8 x 8, all but the old works, the crypt, the spiders' and the broken end"""
        bad = lambda x, z: self.old(x, z) or x < 3324 and z > -4144 or self.gloom[0] <= x <= self.gloom[2] and self.gloom[1] <= z <= self.gloom[3] or x > 3594 and z < -4214 or x > 3618 and z > -4126
        self.calm = sorted({(x >> 3, z >> 3) for (x, y, z), b in self.put.items() if y == F and b == "air" and not bad(x, z)})

    def beats(self):
        """where the Blackguards walk (under_life.js): to and fro between these places, a stop every dozen steps, on the walks beside the water"""
        out = []
        for name, *by in (("Rook", (3382, -4167), (3463, -4167)), ("Crake", (3470, -4167), (3526, -4171), (3546, -4173)), ("Thorne", (3590, -4173), (3600, -4187), (3626, -4187), (3626, -4130)),
                          ("Hask", (3412, -4138), (3498, -4138)), ("Sable", (3335, -4087), (3414, -4087)), ("Ulf", (3404, -4196), (3472, -4196), (3474, -4186), (3496, -4184)),
                          ("Dreng", (3500, -4130), (3500, -4160)), ("Mordan", (3369, -4112), (3369, -4134), (3380, -4138), (3375, -4156))):
            stops = [self.walk_near(*p) for p in by]; line = [stops[0]]
            for goal in stops[1:]:
                way = self.ways([goal]); c = line[-1]; assert c in way, (name, goal)
                while way[c][1]: c = way[c][1]; line.append(c)
            dry = lambda c: c not in self.channel and self.put.get((*(c[0], F, c[1]),)) in ("air", "moss_carpet", "redstone_wire")
            beat = []
            for i, c in enumerate(line):
                if dry(c) and (not beat or i - last >= 12 or i == len(line) - 1): beat.append([c[0], F, c[1]]); last = i
            out.append([name, beat])
        self.patrols = out

    def third(self):
        self.r = self.r2 = random.Random("sewer, the east")
        self.line_sets = [(MAINS, DRAINS)]; self.more_tunnels(MAINS, DRAINS); pass
        self.lamps(); self.dress(); self.cistern(); self.sink(); self.magpies(); self.ways_up(); self.clear_walks(); self.more_grates()
        self.gators.append({"at": [3620, F - 2, -4189], "box": [3602, -4192, 3628, -4186]}); self.rats += [[3580, F, -4175], [3612, F, -4172], [3530, F, -4200], [3485, F, -4184], [3626, F, -4150]]
