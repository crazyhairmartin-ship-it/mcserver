"""What makes a street of Reece look lived in: lamps, shop signs, window boxes, carts and benches. Used by town.py."""
from draft import BACK, DIRS, TURN, Draft, mix, noise, short

AIR = "minecraft:air"
PATH = mix(("dirt_path", 5), ("cobblestone", 3), ("mossy_cobblestone", 2))
LAMP = ("stone_bricks", "stone_brick_wall", "oak_fence", "spruce_trapdoor", "lantern")


def old_pieces(world, x1=3230, z1=-4270, x2=3470, z2=-4030):
    """what the village was generated from: [(name, [x1, y1, z1, x2, y2, z2])]"""
    out = {}
    for cx in range(x1 >> 4, (x2 >> 4) + 1):
        for cz in range(z1 >> 4, (z2 >> 4) + 1):
            chunk = world.chunk("region", cx, cz) or {}
            for start in (chunk.get("structures") or {}).get("starts", {}).values():
                for c in start.get("Children") or []:
                    place = str((c.get("pool_element") or {}).get("location"))
                    if "plains_fortified/" in place:
                        out[tuple(c["BB"])] = place.split("plains_fortified/")[1]
    return sorted((name, list(box)) for box, name in out.items())


def thin_lamps(town, pieces, apart=15):
    """The village set its lamps shoulder to shoulder: keep one every `apart` blocks, the ones with more lanterns first"""
    land = town.land
    lamps = sorted((p for p in pieces if "deco/lamp_" in p[0]), key=lambda p: (-int(p[0][-1]) // 2, noise(p[1][0], 0, p[1][2])))
    kept, gone = [], 0
    for name, (x1, y1, z1, x2, y2, z2) in lamps:
        x, z = (x1 + x2) / 2, (z1 + z2) / 2
        if all(abs(x - a) + abs(z - c) >= apart for a, c in kept):
            kept.append((x, z))
            continue
        land.force = True
        for a in range(x1, x2 + 1):
            for c in range(z1, z2 + 1):
                for y in range(y2, y1 - 1, -1):
                    name = land.at(a, y, c)
                    if not any(short(name).endswith(k) for k in LAMP) and "stone_bricks" not in name:
                        continue
                    if y > y1:
                        land.put(a, y, c, AIR)
                    elif "stone_bricks" in name:  # its foot, level with the street
                        paved = sum(short(land.at(a + i, y1, c + k)) in ("dirt_path", "cobblestone", "mossy_cobblestone") for i, k in DIRS.values())
                        land.put(a, y, c, PATH(a, 0, c) if paved > 1 else land.turf(a, c))
        land.force = False
        gone += 1
    town.old_lamps = kept
    return len(kept), gone


def lamps(town):
    """the village's own lamp, one block taller: a trapdoor over every arm and a lantern hanging under it. On a corner it
    has an arm over each street"""
    land, middle, done = town.land, set(map(tuple, town.plan["streets"])), []
    for x, z in map(tuple, town.plan["lamps"]):
        if (x, z) not in middle or any(abs(x - a) + abs(z - c) < 10 for a, c in town.old_lamps):
            continue
        ways = [s for s, (i, k) in DIRS.items() if (x + i, z + k) in middle]
        corner = len(ways) > 2 or len(ways) == 2 and ways[1] != BACK[ways[0]]
        spots = []
        if corner:  # inside the bend: one arm over either street
            for a in ways:
                for b in ways:
                    if a in ("east", "west") and b in ("north", "south"):
                        i, k = DIRS[a][0], DIRS[b][1]
                        spots.append(((x + 2 * i, z + 2 * k), [(-i, 0), (0, -k)]))
        else:
            for s in sorted(TURN, key=lambda s: noise(x, TURN.index(s), z, 4)):
                if s not in ways:
                    i, k = DIRS[s]
                    spots.append(((x + 2 * i, z + 2 * k), [(-i, -k)]))
        for post, arms in spots:
            arms = [(i, k) for i, k in arms if (post[0] + i, post[1] + k) in town.streets]
            if not arms or post in town.streets or post in town.taken or post in town.open or post in land.keep or land.built(*post):
                continue
            y = town.streets[post[0] + arms[0][0], post[1] + arms[0][1]]
            if abs(land.ground(*post) - y) > 2 or any(abs(post[0] - a) + abs(post[1] - c) < 7 for a, c in done):
                continue
            land.level(*post, y, "minecraft:stone_bricks", "minecraft:cobblestone", head=7)
            land.put(post[0], y + 1, post[1], "minecraft:stone_brick_wall")
            for b in (2, 3, 4, 5):
                land.put(post[0], y + b, post[1], "minecraft:oak_fence")
            land.put(post[0], y + 6, post[1], "minecraft:spruce_trapdoor[half=bottom]")
            for i, k in arms:
                a, c = post[0] + i, post[1] + k
                land.clear(a, c, y + 1, y + 7)
                land.put(a, y + 5, c, "minecraft:oak_fence")
                land.put(a, y + 6, c, "minecraft:spruce_trapdoor[half=bottom]")
                land.put(a, y + 4, c, "minecraft:lantern[hanging=true]")
            done.append(post)
            town.taken.add(post)
            break
    return len(done)


# ---- shops and houses ----

SHOP_SIGNS = {"Orchard": ("The Crooked", "Apple"), "Tannery": ("Hide & Seek", "Leather goods"), "Cartographer": ("The Lost Corner", "Maps & charts"),
              "Alchemist": ("The Bubbling", "Retort"), "Vineyard": ("Old Vine", "Cellars"), "Smith": ("The Whetted", "Knife"),
              "Cook's bakery": ("Crust & Crumb", "Bakehouse"), "Market store": ("Market", "Storehouse"), "Wood store": ("Timber", "Store"),
              "Mine store": ("Miners'", "Store"), "North store": ("North", "Store"), "Farm store": ("The Full Sack", "Farm store"), "East barn": ("East Barn", ""),
              "Shore barn": ("Shore Barn", ""), "Stonemason": ("Chisel & Block", "Stonemason")}
OLD_SIGNS = {"jobsite/butcher": ("The Marrow Bone", "Butcher"), "jobsite/cartographer": ("Here Be", "Dragons"), "jobsite/chemist": ("Drops & Drams", "Apothecary"),
             "jobsite/fishing_hut": ("The Old Hook", ""), "jobsite/mason": ("Plumb & Level", "Masons")}


def shop_sign(town, front, side, words):
    """a sign hanging out over the street beside a door; front: the block outside the door (x, y, z)"""
    from town import sign_nbt
    land, (x, y, z), (i, k) = town.land, front, DIRS[side]
    a, c = abs(k), abs(i)
    while land.at(x - i, y, z - k) == AIR and land.at(x - i, y - 1, z - k) == AIR and abs(x - front[0]) + abs(z - front[2]) < 4:
        x, z = x - i, z - k  # up to the wall itself
    for up in (1, 2, 0):
        for s in (1, -1, 2, -2):
            p = (x + s * a, y + up, z + s * c)
            behind = land.at(p[0] - i, p[1], p[2] - k)
            if land.at(*p) == AIR and not any(w in behind for w in ("air", "pane", "door", "stairs", "sign", "slab", "grass", "leaves")):
                facing = "east" if a else "south"
                land.put(*p, f"minecraft:spruce_wall_hanging_sign[facing={facing}]" + sign_nbt(("", *words, "")[:4]))
                return True
    return False


def dress(town, box, seed, old=False):
    """window boxes, shutters, a smoking chimney, things by the door: a house gets two or three of them"""
    land, (x0, y0, z0, x1, y1, z1) = town.land, box
    pick = lambda n: noise(seed[0], n, seed[1], 51)
    boxes, shutters, smoke, porch = pick(1) < .55, pick(2) < .4, pick(3) < .45, pick(4) < .75
    wood = ("spruce", "oak")[int(pick(5) * 2)]
    flowers = [("poppy", "red_tulip"), ("cornflower", "azure_bluet"), ("allium", "pink_tulip"), ("oxeye_daisy", "dandelion"), ("fern", "white_tulip")][int(pick(6) * 5)]
    done = 0
    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            for y in range(y0 + 1, y1 + 1):
                n = short(land.at(x, y, z))
                if n == "glass_pane" and short(land.at(x, y - 1, z)) != "glass_pane" and (boxes or shutters):
                    for side, (i, k) in DIRS.items():
                        out = (x + i, z + k)
                        clear = lambda p, b: land.at(p[0], b, p[1]) == AIR and p not in town.streets
                        if not clear(out, y) or land.at(x + 2 * i, y, z + 2 * k) != AIR or land.at(x - i, y, z - k) in ("minecraft:glass_pane",):
                            continue
                        # outside is where the sky is
                        if any(land.at(out[0], b, out[1]) != AIR and "stairs" not in land.at(out[0], b, out[1]) and "slab" not in land.at(out[0], b, out[1])
                               for b in range(y + 2, y1 + 2)):
                            continue
                        if boxes and clear(out, y - 1) and y - 1 > land.ground(*out):
                            land.put(out[0], y - 1, out[1], f"minecraft:{wood}_trapdoor[facing={side},half=top]")
                            land.put(out[0], y, out[1], "minecraft:potted_" + flowers[(x + z) % 2])
                            done += 1
                        if shutters:
                            for s in (-1, 1):
                                q = (out[0] + s * abs(k), out[1] + s * abs(i))
                                wall = land.at(q[0] - i, y, q[1] - k)
                                if clear(q, y) and not any(w in wall for w in ("pane", "air", "door", "stairs", "slab")):
                                    for b in (y, y + 1):
                                        if clear(q, b) and "pane" in land.at(x, b, z):
                                            land.put(q[0], b, q[1], f"minecraft:{wood}_trapdoor[facing={side},half=bottom,open=true]")
                                    done += 1
                        break
                if porch and n.endswith("_door") and "half=lower" in land.at(x, y, z) or porch and n == "oak_door" and old and short(land.at(x, y + 1, z)) == "oak_door":
                    for side, (i, k) in DIRS.items():
                        if land.at(x + i, y, z + k) != AIR or land.at(x + 2 * i, y, z + 2 * k) != AIR:
                            continue
                        for s in (-2, 2, -1, 1):
                            q = (x + i + s * abs(k), z + k + s * abs(i))
                            g = land.ground(*q)
                            if q in town.streets or q in town.open or not y - 3 <= g < y or land.at(q[0], g + 1, q[1]) != AIR or land.built(*q) and not old:
                                continue
                            if land.at(q[0] - i, g + 1, q[1] - k) == AIR:
                                continue
                            r = noise(q[0], g, q[1], 52)
                            land.put(q[0], g + 1, q[1], "minecraft:" + ("barrel[facing=up]" if r < .3 else "composter" if r < .4 else "hay_block" if r < .5 else
                                                                       "potted_azalea_bush" if r < .7 else f"spruce_stairs[facing={BACK[side]}]" if r < .9 else "pumpkin"))
                            if r < .3:
                                land.put(q[0], g + 2, q[1], "minecraft:potted_" + flowers[0] if r < .15 else "minecraft:lantern")
                            done += 1
                        break
    if smoke and not old:
        x, z = x0 + 2 + int(pick(7) * 2), z0 + 2 + int(pick(8) * 2)
        y = y1 + 2
        while y > y0 + 5 and land.at(x, y, z) == AIR:
            y -= 1
        if "brick_stairs" in land.at(x, y, z):
            land.put(x, y, z, "minecraft:bricks")
            top = y + 2 + (noise(x, 1, z) < .5)
            for b in range(y + 1, top + 1):
                land.put(x, b, z, "minecraft:bricks")
            land.put(x, top + 1, z, "minecraft:campfire[lit=true]")
            done += 1
    return done


# ---- by the wayside ----

def prop(w, d, draw, h=8):
    """a small thing w by d, its front to the south"""
    t = Draft("prop", w, h, d, (0, 0, d - 1), "south")
    draw(t)
    return t


def cart(t):
    for x in range(1, 5):
        t.fill(x, 2, 0, x, 2, 2, "spruce_slab[type=bottom]")
        t.put(x, 2, 0, "spruce_trapdoor[facing=north,open=true,half=bottom]"), t.put(x, 2, 2, "spruce_trapdoor[facing=south,open=true,half=bottom]")
    t.put(1, 1, 0, "spruce_fence"), t.put(1, 1, 2, "spruce_fence"), t.put(4, 1, 1, "oak_fence"), t.fill(1, 1, 1, 3, 1, 1, "oak_planks")
    t.put(1, 2, 1, "hay_block"), t.put(2, 2, 1, "barrel[facing=up]"), t.put(3, 2, 1, "hay_block[axis=x]"), t.put(1, 3, 1, "hay_block[axis=x]"), t.put(4, 2, 1, "spruce_slab[type=bottom]"), t.put(5, 1, 1, "spruce_fence")


def logpile(t):
    for x in range(4):
        t.put(x, 1, 1, "oak_log[axis=z]"), t.put(x, 1, 0, "oak_log[axis=z]")
        if 0 < x < 3:
            t.put(x, 2, 0, "spruce_log[axis=z]"), t.put(x, 2, 1, "spruce_log[axis=z]")
    t.put(4, 1, 1, "stripped_oak_log[axis=y]"), t.put(0, 2, 0, "moss_carpet")


def bench(t):
    t.put(0, 1, 0, "barrel[facing=up]"), t.put(0, 2, 0, "potted_red_tulip"), t.put(1, 1, 0, "spruce_stairs[facing=north]"), t.put(2, 1, 0, "spruce_stairs[facing=north]"), t.put(3, 1, 0, "barrel[facing=up]"), t.put(3, 2, 0, "potted_cornflower")


def planter(t):
    t.ring(0, 1, 0, 2, 1, 2, "stone_brick_slab[type=bottom]"), t.put(1, 1, 1, "stone_bricks"), t.put(1, 1, 1, "grass_block"), t.put(1, 2, 1, "flowering_azalea")
    for x, z in ((0, 0), (2, 0), (0, 2), (2, 2)):
        t.put(x, 1, z, "stone_bricks"), t.put(x, 2, z, "potted_allium" if x == z else "potted_oxeye_daisy")


def crates(t):
    for x, y, z, b in ((0, 1, 0, "barrel[facing=up]"), (1, 1, 0, "barrel[facing=south]"), (0, 2, 0, "barrel[facing=east]"), (2, 1, 0, "composter"), (1, 1, 1, "hay_block"), (2, 1, 1, "spruce_trapdoor[half=bottom]"),
                       (1, 2, 0, "lantern"), (0, 1, 1, "spruce_slab[type=bottom]")):
        t.put(x, y, z, b)


def shrine(t):
    t.fill(0, 0, 0, 2, 0, 2, "mossy_stone_bricks"), t.put(1, 1, 0, "stone_bricks"), t.put(1, 2, 0, "chiseled_stone_bricks"), t.put(1, 3, 0, "stone_brick_wall"), t.put(1, 4, 0, "lantern")
    t.put(0, 1, 0, "stone_brick_stairs[facing=east]"), t.put(2, 1, 0, "stone_brick_stairs[facing=west]"), t.put(1, 1, 1, "candle[candles=3,lit=true]"), t.put(0, 1, 1, "potted_lily_of_the_valley"), t.put(2, 1, 1, "potted_poppy")


def campfire(t):
    t.fill(1, 0, 1, 3, 0, 3, "coarse_dirt"), t.put(2, 1, 2, "campfire[lit=true]")
    t.put(2, 1, 0, "stripped_oak_log[axis=x]"), t.put(1, 1, 0, "stripped_oak_log[axis=x]"), t.put(0, 1, 2, "stripped_oak_log[axis=z]"), t.put(0, 1, 3, "stripped_oak_log[axis=z]"), t.put(4, 1, 1, "spruce_stairs[facing=east]"), t.put(4, 1, 3, "barrel[facing=up]")


def pump(t):
    t.fill(0, 0, 0, 2, 0, 1, "cobblestone"), t.put(1, 1, 0, "stone_bricks"), t.put(1, 2, 0, "stone_brick_wall"), t.put(1, 3, 0, "spruce_trapdoor[half=bottom]"), t.put(1, 1, 1, "water_cauldron[level=3]"), t.put(1, 2, 1, "lever[face=wall,facing=south]"), t.put(0, 1, 1, "barrel[facing=up]"), t.put(2, 1, 0, "potted_fern")


def signpost(*words):
    def draw(t):
        t.put(1, 0, 0, "cobblestone"), t.fill(1, 1, 0, 1, 3, 0, "oak_fence"), t.put(1, 4, 0, "lantern")
        t.sign(1, 2, 1, "south", *words, wood="oak"), t.put(0, 1, 0, "fern"), t.put(2, 1, 0, "poppy")
    return draw


def sprig(t):
    """a young apple tree in a ring of stone"""
    t.ring(0, 1, 0, 4, 1, 4, "stone_brick_slab[type=bottom]"), t.fill(1, 0, 1, 3, 0, 3, "grass_block"), t.fill(2, 1, 2, 2, 4, 2, "oak_log[axis=y]")
    for x in range(5):
        for z in range(5):
            for y in (4, 5, 6):
                if abs(x - 2) + abs(z - 2) + (y == 6) <= 3 - (y == 4) and (x, y, z) not in t.blocks:
                    t.put(x, y, z, "oak_leaves[persistent=true]")
    t.put(1, 1, 1, "fern"), t.put(3, 1, 3, "azure_bluet"), t.put(1, 1, 3, "dandelion")


def orecart(t):
    t.fill(0, 0, 1, 4, 0, 1, "gravel"), t.fill(0, 1, 1, 4, 1, 1, "rail[shape=east_west]"), t.put(0, 1, 0, "coal_block"), t.put(1, 1, 0, "cobblestone"), t.put(3, 1, 0, "raw_iron_block"), t.put(4, 1, 0, "barrel[facing=up]"), t.put(1, 2, 0, "stone_brick_slab[type=bottom]"), t.put(2, 1, 0, "raw_copper_block")


def scarecrow(t):
    t.fill(1, 1, 0, 1, 2, 0, "oak_fence"), t.put(0, 2, 0, "oak_fence"), t.put(2, 2, 0, "oak_fence"), t.put(1, 3, 0, "carved_pumpkin[facing=south]"), t.put(1, 1, 1, "hay_block"), t.put(0, 1, 0, "hay_block[axis=x]")


def hives(t):
    t.put(0, 1, 0, "oak_log[axis=y]"), t.put(0, 2, 0, "beehive[facing=south]"), t.put(2, 1, 0, "oak_log[axis=y]"), t.put(2, 2, 0, "beehive[facing=south]"), t.put(1, 1, 0, "allium"), t.put(0, 1, 1, "cornflower"), t.put(2, 1, 1, "poppy"), t.put(1, 1, 1, "oxeye_daisy")


def ruin(t):
    s = mix(("mossy_stone_bricks", 3), ("cracked_stone_bricks", 2), ("mossy_cobblestone", 2))
    t.fill(0, 1, 0, 0, 3, 0, s), t.fill(4, 1, 0, 4, 2, 0, s), t.put(1, 3, 0, "stone_brick_stairs[facing=west,half=top]"), t.put(0, 4, 0, "mossy_stone_brick_slab[type=bottom]"), t.put(2, 1, 1, "mossy_cobblestone"), t.put(3, 1, 0, "mossy_stone_brick_stairs[facing=east]"), t.put(1, 1, 1, "fern")


TOWN = [(bench, 4, 1), (planter, 3, 3), (crates, 3, 2), (shrine, 3, 2), (pump, 3, 2), (cart, 6, 3), (sprig, 5, 5)]
FARM = [(cart, 6, 3), (scarecrow, 3, 2), (hives, 3, 2), (crates, 3, 2), (sprig, 5, 5), (pump, 3, 2), (logpile, 5, 2)]
WOODS = [(logpile, 5, 2), (campfire, 5, 4), (cart, 6, 3), (ruin, 5, 2), (hives, 3, 2)]
ROCKS = [(orecart, 5, 2), (crates, 3, 2), (ruin, 5, 2), (cart, 6, 3), (orecart, 5, 2)]
POSTS = [((3404, -4152), ("< Market", "Tavern >", "North gate ^")), ((3530, -4167), ("< Reece", "Farmland >", "Great barn ^")), ((3306, -4103), ("Mines <", "Market >", "")),
         ((3388, -4167), ("Forge", "Miners' Guild ^", "Market v")), ((3574, -4180), ("< Reece", "Furrow Farm v", "Observatory v")), ((3602, -4180), ("Sanctuary v", "High Fold ^", "")),
         ((3474, -4140), ("Tavern v", "The lake v", "")), ((3440, -4167), ("< Forge", "Fields >", "Manor ^"))]


def wayside(town, apart=15):
    """something to look at every few houses, off the street and out of everyone's way"""
    land, placed, count = town.land, [], {}
    middle = sorted(map(tuple, town.plan["streets"]), key=lambda c: noise(c[0], 0, c[1], 61))
    mines = [s["mouth"] for s in town.sites if s.get("mouth")]
    near = lambda c, spots, r: any(abs(c[0] - a) + abs(c[1] - b) < r for a, b in spots)

    def fits(cells, y):
        return all(p not in town.streets and p not in town.taken and p not in town.open and p not in land.keep and not land.built(*p) and
                   abs(land.ground(*p) - y) <= 1 and short(land.at(p[0], land.ground(*p), p[1])) != "water" for p in cells)

    def try_at(c, draw, w, d, name):
        x, z = c
        for side in sorted(TURN, key=lambda s: noise(x, TURN.index(s), z, 62)):  # the side of the street it stands on
            i, k = DIRS[side]
            r = {"north": 0, "east": 1, "south": 2, "west": 3}[side]  # its front looks back at the street
            (tw, td), blocks, _, _ = (t := prop(w, d, draw)).turned(r)
            ox = x + 2 if i > 0 else x - 1 - tw if i < 0 else x - tw // 2
            oz = z + 2 if k > 0 else z - 1 - td if k < 0 else z - td // 2
            y = town.streets.get((x + i, z + k))
            cells = [(ox + a, oz + b) for a in range(tw) for b in range(td)]
            if y is None or not fits(cells, y):
                continue
            for p in cells:
                land.level(*p, y, None, head=7)
                if short(land.at(p[0], y, p[1])) not in ("grass_block", "podzol", "coarse_dirt", "moss_block"):
                    land.put(p[0], y, p[1], land.turf(*p))
            for (a, b, e), s in sorted(blocks.items(), key=lambda q: q[0][1]):
                town.set_down(t, (ox + a, y + b, oz + e), s, r, 2, {})
            town.taken |= set(cells)
            placed.append(c)
            count[name] = count.get(name, 0) + 1
            return True
        return False

    for at, words in POSTS:
        for c in sorted(middle, key=lambda c: abs(c[0] - at[0]) + abs(c[1] - at[1]))[:16]:
            if try_at(c, signpost("", *words), 3, 2, "signpost"):
                break
    turn = 0
    for c in middle:
        if near(c, placed, apart):
            continue
        x, z = c
        kinds = ROCKS if near(c, mines, 34) else FARM if x > 3500 or x > 3455 and z < -4170 else WOODS if x < 3340 and z < -4140 or x < 3400 and z < -4195 else TOWN
        for n in range(len(kinds)):
            draw, w, d = kinds[(turn + n) % len(kinds)]
            if try_at(c, draw, w, d, draw.__name__):
                turn += n + 1
                break
    return count


# ---- the mouth of a mine ----

def portal(town, name, x, y, z, way):
    """timber and stone round the way into a hill, its name over it, rails and a heap of ore outside. y: the floor; way: into the hill"""
    from town import sign_nbt
    land, (i, k) = town.land, DIRS[way]
    a, c = abs(k), abs(i)
    at = lambda s, out: (x + s * a - i * out, z + s * c - k * out)  # s across, out towards the daylight
    wall = mix(("stone_bricks", 5), ("cracked_stone_bricks", 2), ("mossy_stone_bricks", 2), ("cobblestone", 2))

    def put(s, b, out, block):
        p = at(s, out)
        if p not in town.streets or b > 3:
            land.put(p[0], y + b, p[1], "minecraft:" + block)
    # the forecourt: the hill cut back nine wide, held up by low walls. It rises with the way out, which has been dug already
    mouth, y0 = y, y
    slope = {}
    for out in range(1, 8):
        g = land.ground(*at(0, out))
        y0 = slope[out] = min(max(g, y0 - 1), y0 + 1)
    for out in range(1, 8):
        y = slope[out]
        for s in range(-5, 6):
            p = at(s, out)
            if abs(s) <= 1:
                town.open.add(p)
                continue
            if p in town.streets or p in town.taken or p in land.keep or land.built(*p):
                continue
            g = land.ground(*p)
            if g <= y:
                continue
            if abs(s) == 5 or out == 7:
                for b in range(y, g + 1):
                    land.put(p[0], b, p[1], "minecraft:" + wall(p[0], b, p[1]))
                land.clear(p[0], p[1], g + 1, g + 4)
                land.put(p[0], g + 1, p[1], "minecraft:stone_brick_slab[type=bottom]" if (s + out) % 3 else "minecraft:stone_brick_wall")
                continue
            land.clear(p[0], p[1], y + 1, g + 8)
            land.level(*p, y, ("minecraft:gravel", "minecraft:coarse_dirt", "minecraft:cobblestone", "minecraft:andesite")[int(noise(p[0], y, p[1], 71) * 4)], head=6)
            town.open.add(p)
    y = mouth
    # a stone face, stepped down to the sides, thick enough to meet the hill
    for s in range(-6, 7):
        high = 8 if abs(s) <= 2 else 7 if abs(s) <= 4 else 6 if abs(s) == 5 else 4
        for b in range(0, high + 1):
            for deep in (0, -1):
                if abs(s) <= 1 and 1 <= b <= 3:
                    continue
                put(s, b, deep, wall(x + s, y + b, z))
        put(s, high + 1, 0, "stone_brick_slab[type=bottom]")
    # the frame standing before it
    for s in (-2, 2):
        for b in range(1, 5):
            put(s, b, 1, "oak_log[axis=y]")
        put(s, 0, 1, "cobblestone")
        put(s, 6, 1, "lantern")
    across = "x" if a else "z"
    for s in range(-3, 4):
        put(s, 5, 1, f"stripped_spruce_log[axis={across}]")
    for s, f in ((-1, ("west" if a else "north")), (1, ("east" if a else "south"))):
        put(s, 4, 1, f"spruce_stairs[facing={f},half=top]")
    p = at(0, 1)
    turned = {"south": 0, "west": 4, "north": 8, "east": 12}[BACK[way]]
    land.put(p[0], y + 4, p[1], f"minecraft:spruce_hanging_sign[rotation={turned}]" + sign_nbt(("", *MINE_NAMES[name], "")[:4]))
    for s in (-3, 3):
        put(s, 4, 1, "lantern[hanging=true]")
    # the yard: rails out of the dark, ore, props, a barrel
    rail = "north_south" if a else "east_west"
    for out in range(-3, 6):
        p = at(1, out)
        if short(land.at(p[0], y, p[1])) in ("cobblestone", "gravel", "dirt_path", "mossy_cobblestone") and land.at(p[0], y + 1, p[1]) == AIR and p not in town.streets:
            land.put(p[0], y + 1, p[1], f"minecraft:rail[shape={rail}]")
            if out == 3:
                town.carts.append([p[0], y + 1, p[1]])
    for s, out, blocks in ((-3, 2, ("coal_ore", "cobblestone")), (-4, 2, ("cobblestone",)), (-3, 3, ("raw_iron_block",)), (3, 2, ("barrel[facing=up]", "lantern")), (4, 2, ("oak_log[axis=y]", "oak_log[axis=y]")),
                           (4, 3, ("oak_log[axis=x]",)), (-4, 3, ("raw_copper_block",))):
        p = at(s, out)
        if p in town.streets or p in town.taken or land.built(*p):
            continue
        g = land.ground(*p)
        if abs(g - y) > 2:
            continue
        for n, b in enumerate(blocks, 1):
            land.put(p[0], g + n, p[1], "minecraft:" + b)
    return [x, z]


MINE_NAMES = {"Mine 1": ("The Deep Seam", "Mines 1 & 2"), "Mine 3": ("Old Grumbler", "Mines 3 & 4"), "Mine 5": ("Lantern Hollow", "Mine 5"), "Mine 6": ("The Long Dark", "Mine 6")}
