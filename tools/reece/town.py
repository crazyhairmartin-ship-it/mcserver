"""Builds Reece's outskirts from town_plan.json: houses, shops, stores, stalls, streets, lamps, fields, pastures, mines and docks.

    python tools/reece/town.py WORLD_FOLDER CTOV_JAR

WORLD_FOLDER is a world where none of this has been built yet (the live one is only read). CTOV_JAR is ChoiceTheorem's
Overhauled Village, whose own houses are used. Writes
  kubejs/data/fotf/functions/reece/build_<n>.mcfunction   the blocks, one file per 48x48 tile
  tools/reece/town_sites.json                             where everything ended up; crew.py turns it into the roster

Rules: only natural blocks are ever replaced, never one that a player or the village put there, and nothing changes
within a block of a quest character. Streets and doorsteps never climb more than one block at a time, so workers can walk.
"""
import gzip
import heapq
import io
import json
import struct
import sys
import zipfile
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seams")]
import survey  # noqa: E402

PACK = HERE.parents[1]
FUNCTIONS = PACK / "kubejs/data/fotf/functions/reece"
SITES = HERE / "town_sites.json"
DIRS = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
TURN = ["north", "east", "south", "west"]
AIR = "minecraft:air"

SOIL = {"grass_block", "dirt", "podzol", "coarse_dirt", "rooted_dirt", "mud", "moss_block", "clay", "sand", "gravel", "stone",
        "andesite", "diorite", "granite", "tuff", "deepslate", "sandstone", "calcite", "dripstone_block", "snow_block", "water",
        "packed_mud", "coal_ore", "iron_ore", "copper_ore", "gold_ore", "emerald_ore", "lapis_ore", "redstone_ore"}
DEEP_ROCK = {"lava", "basalt", "smooth_basalt", "magma_block", "obsidian", "volcanic_ash", "ash_vent", "bedrock"}  # nature's too, far down
STREET = {"dirt_path", "cobblestone", "mossy_cobblestone"}
PLANTS = ("grass", "wild_", "fern", "flower", "bush", "sapling", "poppy", "dandelion", "tulip", "daisy", "bluet", "vine", "mushroom",
          "lavender", "allium", "orchid", "shrub", "clover", "sprout", "lily", "petal", "cattail", "leaves", "barley", "moss_carpet",
          "peony", "lilac", "bramble", "seagrass", "kelp", "reed", "sugar_cane", "wildflower", "snow", "root", "hydrangea", "cobweb",
          "pumpkin", "glow_lichen", "leaf")


def short(name):
    return name.split("[")[0].split(":")[-1]


def is_wood(name):
    s = short(name)
    return (s.endswith(("_log", "_branch", "_wood")) and "stripped" not in s)


def is_plant(name):
    s = short(name)
    return s != "grass_block" and "block" not in s and not s.startswith("potted") and any(k in s for k in PLANTS)


def soft(name):
    return name in survey.AIR or is_plant(name)


def natural(name):
    s = short(name)
    return soft(name) or is_wood(name) or s in SOIL or s.endswith("_ore")


def noise(x, y, z, salt=0):
    n = (x * 73856093 ^ y * 19349663 ^ z * 83492791 ^ salt * 2654435761) & 0xFFFFFFFF
    n = ((n ^ n >> 15) * 2246822519) & 0xFFFFFFFF
    return ((n ^ n >> 13) & 0xFFFF) / 65536


def stone(x, y, z):
    r = noise(x, y, z)
    return "minecraft:" + ("cracked_stone_bricks" if r < .3 else "mossy_stone_bricks" if r < .5 else "stone_bricks")


def paving(x, y, z):
    r = noise(x, 0, z, 5)
    return "minecraft:" + ("cobblestone" if r < .3 else "mossy_cobblestone" if r < .51 else "dirt_path")


def parse(state):
    if "[" not in state:
        return state, {}
    name, props = state[:-1].split("[")
    return name, dict(p.split("=") for p in props.split(","))


def join(name, props):
    return name + ("[" + ",".join(f"{k}={v}" for k, v in sorted(props.items())) + "]" if props else "")


def turn(state, r):
    """a block state turned r quarter turns clockwise"""
    name, props = parse(state)
    if not r or not props:
        return state
    out = {}
    for k, v in props.items():
        if k in TURN:
            k = TURN[(TURN.index(k) + r) % 4]
        elif v in TURN:
            v = TURN[(TURN.index(v) + r) % 4]
        elif k == "axis" and v in "xz" and r % 2:
            v = "z" if v == "x" else "x"
        elif k == "rotation":
            v = str((int(v) + 4 * r) % 16)
        out[k] = v
    return join(name, out)


# ---- the land ----

class Land:
    def __init__(self, world, keep):
        self.world, self.new, self.tops, self.keep = world, {}, {}, keep
        self.cut, self.kept_wood = set(), 0
        self.refused = {}

    def original(self, x, y, z):
        return self.world.name(x, y, z)

    def at(self, x, y, z):
        return self.new.get((x, y, z)) or self.world.name(x, y, z)

    def world_ground(self, x, z):
        """y of the top ground block before anything was built"""
        y = 150
        while soft(self.world.name(x, y, z)) or is_wood(self.world.name(x, y, z)):
            y -= 1
        return y

    def ground(self, x, z):
        """y of the top ground block, as things stand now (trees and plants don't count)"""
        if (x, z) not in self.tops:
            y = 150
            while soft(self.at(x, y, z)) or is_wood(self.at(x, y, z)):
                y -= 1
            self.tops[x, z] = y
        return self.tops[x, z]

    def put(self, x, y, z, state):
        if (x, z) in self.keep:
            return False
        there = self.world.name(x, y, z)
        if not natural(there) and not (short(there) in STREET and short(state) in STREET) and not (y < 40 and short(there) in DEEP_ROCK):
            self.refused[short(there)] = self.refused.get(short(there), 0) + 1
            return False
        self.new[x, y, z] = state if ":" in state else "minecraft:" + state
        self.tops.pop((x, z), None)
        return True

    def built(self, x, z):
        """a block here that isn't nature's, from just under the ground to well above it"""
        g = self.ground(x, z)
        return any(not natural(self.world.name(x, y, z)) for y in range(g - 1, g + 8))

    def fell(self, x, y, z):
        """removes the whole tree a log belongs to"""
        if not is_wood(self.at(x, y, z)):
            return
        part, queue, house = {(x, y, z)}, [(x, y, z)], False
        while queue and len(part) < 500:
            a, b, c = queue.pop()
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for k in (-1, 0, 1):
                        q = (a + i, b + j, c + k)
                        if q in part:
                            continue
                        name = self.at(*q)
                        house |= any(w in name for w in ("terracotta", "planks", "stone_brick", "quartz"))
                        if is_wood(name) and abs(q[0] - x) <= 9 and abs(q[2] - z) <= 9:
                            part.add(q)
                            queue.append(q)
        if house or len(part) >= 500:
            self.kept_wood += 1
            part = {(x, y, z)}
        for q in part:
            if self.put(*q, AIR):
                self.cut.add(q)

    def clear(self, x, z, low, high):
        for y in range(low, high + 1):
            name = self.at(x, y, z)
            if is_wood(name):
                self.fell(x, y, z)
            if self.at(x, y, z) not in survey.AIR:
                self.put(x, y, z, AIR)

    def level(self, x, z, y, top="minecraft:grass_block", fill="minecraft:dirt", head=5):
        """makes `y` the top ground block of a column"""
        g = self.ground(x, z)
        self.clear(x, z, y + 1, max(g, y) + head)
        for b in range(min(g, y), y):
            self.put(x, b, z, fill)
        if top:
            self.put(x, y, z, top)
        self.tops[x, z] = y

    def tidy(self):
        """leaves that belonged to felled trees go with them"""
        near = {(x + i, y + j, z + k) for x, y, z in self.cut for i in range(-5, 6) for j in range(-3, 6) for k in range(-5, 6)}
        for p in sorted(near):
            name = self.at(*p)
            if not short(name).endswith("leaves") or p in self.new:
                continue
            x, y, z = p
            held = any(is_wood(self.at(x + i, y + j, z + k)) for i in range(-3, 4) for j in range(-3, 4) for k in range(-3, 4))
            if not held:
                self.put(*p, AIR)


# ---- the village mod's buildings ----

def read_tag(f, kind):
    unpack = lambda fmt, n: struct.unpack(fmt, f.read(n))[0]
    if kind <= 6:
        return unpack(*[(">b", 1), (">h", 2), (">i", 4), (">q", 8), (">f", 4), (">d", 8)][kind - 1])
    if kind == 7:
        return f.read(unpack(">i", 4))
    if kind == 8:
        return f.read(unpack(">H", 2)).decode("utf-8", "replace")
    if kind == 9:
        inner, n = f.read(1)[0], unpack(">i", 4)
        return [read_tag(f, inner) for _ in range(n)]
    if kind == 10:
        out = {}
        while (k := f.read(1)[0]):
            name = read_tag(f, 8)
            out[name] = read_tag(f, k)
        return out
    return [unpack(*((">i", 4) if kind == 11 else (">q", 8))) for _ in range(unpack(">i", 4))]


class Template:
    cache = {}

    def __init__(self, jar, name):
        f = io.BytesIO(gzip.decompress(jar.read(f"data/ctov/structures/village/plains_fortified/{name}.nbt")))
        f.read(1), read_tag(f, 8)
        t = read_tag(f, 10)
        palette = t.get("palette") or t["palettes"][0]
        self.name, self.size, self.blocks, self.front = name, t["size"], {}, None
        for b in t["blocks"]:
            p, pos = palette[b["state"]], tuple(b["pos"])
            state = join(p["Name"], p.get("Properties", {}))
            if p["Name"] == "minecraft:jigsaw":
                side = p["Properties"]["orientation"].split("_")[0]
                if side in DIRS:
                    self.front = (pos, side)
                state = b["nbt"]["final_state"]
            self.blocks[pos] = state
        grassy = any(short(s) == "grass_block" for (x, y, z), s in self.blocks.items() if y == 0)
        # the layer that sits in the ground: the front connects at street level
        self.sink = 1 if grassy else self.front[0][1]

    def turned(self, r):
        """(width, depth), {pos: state}, front position and side after r quarter turns clockwise"""
        w, _, d = self.size
        move = [lambda x, z: (x, z), lambda x, z: (d - 1 - z, x), lambda x, z: (w - 1 - x, d - 1 - z), lambda x, z: (z, w - 1 - x)][r]
        blocks = {}
        for (x, y, z), s in self.blocks.items():
            a, c = move(x, z)
            blocks[a, y, c] = turn(s, r)
        (x, y, z), side = self.front
        a, c = move(x, z)
        return ((w, d) if r % 2 == 0 else (d, w)), blocks, (a, c), TURN[(TURN.index(side) + r) % 4]


COLOURS = [{"smooth_quartz": "pink_terracotta", "smooth_quartz_stairs": "pink_terracotta"},
           {"smooth_quartz": "white_terracotta", "smooth_quartz_stairs": "white_terracotta"}, {}]


def recolour(state, colour, x, y, z):
    name, s = parse(state)[0], short(state)
    if name == "minecraft:stone_bricks":
        return stone(x, y, z)
    if s in COLOURS[colour]:
        return "minecraft:" + COLOURS[colour][s]
    if colour == 2 and s == "smooth_quartz":
        r = noise(x, y, z, 9)
        return "minecraft:" + ("quartz_block" if r < .3 else "quartz_bricks" if r < .5 else "smooth_quartz")
    return state


# ---- the town ----

class Town:
    def __init__(self, world, jar, plan, characters):
        keep = {(x + i, z + k) for x, _, z in characters for i in (-1, 0, 1) for k in (-1, 0, 1)}
        self.land, self.jar, self.plan = Land(world, keep), jar, plan
        self.streets, self.taken = {}, set()
        self.sites, self.templates, self.boats = [], {}, []
        self.dug, self.growing, self.tunnels = [], [], []  # what the mines take up underground
        for p in plan["places"]:
            if p["kind"] != "wood":
                x, z, w, d = p["box"]
                self.taken |= {(a, c) for a in range(x, x + w) for c in range(z, z + d)}

    def template(self, name):
        if name not in self.templates:
            self.templates[name] = Template(self.jar, name)
        return self.templates[name]

    # -- streets --

    def plan_streets(self):
        """a height for every street block, at most one step from its neighbours, as close to the ground as that allows"""
        land = self.land
        cells = {(x + i, z + k) for x, z in map(tuple, self.plan["streets"]) for i in (-1, 0, 1) for k in (-1, 0, 1)} - self.taken
        fixed = {c for c in cells if short(land.original(c[0], land.ground(*c), c[1])) in STREET or land.built(*c)}
        ground = {c: land.ground(*c) for c in cells if short(land.original(c[0], land.ground(*c), c[1])) != "water"}
        # an old street's own blocks stay as they are, and so do blocks under old lamps and roofs
        old = {c for c in fixed & set(ground) if short(land.original(c[0], ground[c], c[1])) in STREET}

        def spread(start, step):
            best, queue = {}, [(step * h, c) for c, h in start.items()]
            heapq.heapify(queue)
            while queue:
                h, c = heapq.heappop(queue)
                if c in best:
                    continue
                best[c] = h
                for i, k in DIRS.values():
                    n = (c[0] + i, c[1] + k)
                    if n in ground and n not in best:
                        heapq.heappush(queue, (h + 1, n))
            return {c: step * h for c, h in best.items()}

        free = {c: h for c, h in ground.items() if not (c in fixed and c not in old)}
        lowest, highest = spread(free, 1), spread(free, -1)
        height = {c: (lowest.get(c, h) + highest.get(c, h)) // 2 for c, h in ground.items()}
        pins = {c: ground[c] for c in old}
        up, down = spread(pins, 1), spread(pins, -1)
        for c in height:
            height[c] = min(max(height[c], down.get(c, height[c])), up.get(c, height[c]))
        self.streets, self.old = height, fixed

    def pave(self):
        land = self.land
        middle = set(map(tuple, self.plan["streets"]))
        for (x, z), h in sorted(self.streets.items()):
            if (x, z) in self.old or (x, z) in land.keep:
                continue
            edge = (x, z) not in middle and noise(x, 1, z, 3) < .12
            land.level(x, z, h, "minecraft:grass_block" if edge else paving(x, h, z), head=4)

    def steep(self):
        return [(c, n) for c in self.streets for i, k in ((1, 0), (0, 1)) if (n := (c[0] + i, c[1] + k)) in self.streets
                and abs(self.streets[c] - self.streets[n]) > 1]

    def way(self, start, taken_ok=()):
        """shortest walk from a doorstep to a street: [cells], the last one on the street"""
        seen, queue = {start: None}, deque([start])
        while queue:
            c = queue.popleft()
            if c in self.streets:
                out = []
                while c is not None:
                    out.append(c)
                    c = seen[c]
                return out[::-1]
            for i, k in DIRS.values():
                n = (c[0] + i, c[1] + k)
                if n in seen or abs(n[0] - start[0]) + abs(n[1] - start[1]) > 22:
                    continue
                if n not in self.streets and (n in self.taken or self.land.built(*n) or n in self.land.keep):
                    continue
                seen[n] = c
                queue.append(n)
        return None

    def doorstep(self, way, y):
        """a path from a floor's own ground height y to the street, one step at a time"""
        if not way:
            return
        end = self.streets[way[-1]]
        for i, (x, z) in enumerate(way[:-1]):
            left = len(way) - 1 - i
            y = max(min(y, end + left), end - left)
            self.land.level(x, z, y, paving(x, y, z), head=4)

    # -- buildings --

    def building(self, place, template, colour, inside=None, sink=None):
        land, t = self.land, self.template(template)
        x0, z0, w, d = place["box"]
        best = None
        for r in range(4):
            (tw, td), blocks, (fx, fz), side = t.turned(r)
            if tw > w or td > d or side != place.get("front", side):
                continue
            ox, oz = x0 + (w - tw) // 2, z0 + (d - td) // 2
            i, k = DIRS[side]
            start = (ox + fx + i, oz + fz + k)
            while x0 <= start[0] < x0 + w and z0 <= start[1] < z0 + d:
                start = (start[0] + i, start[1] + k)
            way = self.way(start)
            score = len(way) if way else 99
            if best is None or score < best[0]:
                best = (score, r, ox, oz, tw, td, blocks, side, way, (ox + fx, oz + fz))
        if best is None:
            raise SystemExit(f"{template} doesn't fit {place['name']} {place['box']}")
        score, r, ox, oz, tw, td, blocks, side, way, front = best
        cells = [(x, z) for x in range(ox, ox + tw) for z in range(oz, oz + td)]
        heights = sorted(land.ground(x, z) for x, z in cells)
        ground = heights[len(heights) // 2]
        if way:
            street, far = self.streets[way[-1]], max(len(way) - 1, 0)
            ground = max(min(ground, street + far), street - far)
        base = ground + 1 - (t.sink if sink is None else sink)
        top = t.size[1]
        for x, z in cells:
            edge = x in (ox, ox + tw - 1) or z in (oz, oz + td - 1)
            g = land.ground(x, z)
            low = min(g, ground)
            land.clear(x, z, ground + 1, max(base + top, g + 1))
            for y in range(low, ground):
                land.put(x, y, z, stone(x, y, z) if edge and g < ground - 1 else "minecraft:dirt")
            land.put(x, ground, z, "minecraft:grass_block")
            land.tops[x, z] = ground
        for (a, y, c), state in sorted(blocks.items(), key=lambda b: b[0][1]):
            name = short(state)
            x, z = ox + a, oz + c
            if name in ("structure_void", "air", "empty") or not state.startswith(("minecraft:", "vinery:", "supplementaries:")):
                if name == "goddess_statue" or name.startswith(("red_picnic", "picnic")):
                    land.put(x, base + y, z, "minecraft:lantern" if name == "goddess_statue" else "minecraft:hay_block")
                continue
            land.put(x, base + y, z, recolour(state, colour, x, base + y, z))
        self.doorstep(way, ground)
        door = way[0] if way else front
        site = {"name": place["name"], "kind": place["kind"], "template": template, "box": [ox, oz, tw, td], "floor": ground + 2,
                "ground": ground, "door": [*door, side], "steps": len(way) - 1 if way else None}
        if inside:
            inside(site, side)
        self.sites.append(site)
        return site

    def fill_store(self, site, _side):
        """four double chests round the walls of a village warehouse, a lamp in the middle"""
        land, (x, z, _, _), y = self.land, site["box"], site["floor"]
        for a in range(2, 7):
            for c in range(2, 7):
                for b in (y, y + 1):
                    land.put(x + a, b, z + c, AIR)
        chests = self.wall_chests(site)
        for (a, b, c), state in chests.items():
            land.put(a, b, c, state)
        land.put(x + 4, y, z + 4, "minecraft:spruce_fence")
        land.put(x + 4, y + 1, z + 4, "minecraft:lantern")
        site["chests"] = [list(p) for p in chests]
        site["area"] = {"pos": [x + 6, y, z + 2], "size": [5, 2, 5]}

    def wall_chests(self, site):
        """keeps clear of the door: the two walls beside it and the one opposite"""
        x, z, _, _ = site["box"]
        y, side = site["floor"], site["door"][2]
        pair = {"south": [("south", "right", 0, 0), ("south", "left", 1, 0)], "north": [("north", "left", 0, 0), ("north", "right", 1, 0)],
                "east": [("east", "left", 0, 0), ("east", "right", 0, 1)], "west": [("west", "right", 0, 0), ("west", "left", 0, 1)]}
        spots = {"south": [(2, 2), (5, 2)], "north": [(2, 6), (5, 6)], "east": [(2, 4)], "west": [(6, 4)]}
        out = {}
        for facing, corners in spots.items():
            if TURN[(TURN.index(facing) + 2) % 4] == side:
                continue  # these would stand against the front wall
            for a, c in corners:
                for f, kind, i, k in pair[facing]:
                    p = (x + a + i, y, z + c + k)
                    if p not in out:
                        out[p] = f"minecraft:chest[facing={f},type={kind}]"
        # a half whose partner's place was already taken is a single chest
        for (a, b, c), s in list(out.items()):
            f, kind = parse(s)[1]["facing"], parse(s)[1]["type"]
            i, k = DIRS[TURN[(TURN.index(f) + (1 if kind == "left" else 3)) % 4]]
            mate = out.get((a + i, b, c + k), "")
            if f"facing={f}" not in mate:
                out[a, b, c] = f"minecraft:chest[facing={f}]"
        return out

    def fill_kitchen(self, site, side):
        land, (x, z, _, _), y = self.land, site["box"], site["floor"]
        for a in range(2, 7):
            for c in range(2, 7):
                for b in (y, y + 1):
                    land.put(x + a, b, z + c, AIR)
        i, k = DIRS[side]
        # along the wall across from the door, facing it
        row = [(x + 4 - 2 * i + s * abs(k), z + 4 - 2 * k + s * abs(i)) for s in range(-2, 3)]
        left = 1 if side in ("north", "east") else -1
        kinds = ["smoker[facing={f}]", "furnace[facing={f}]", "chest[facing={f},type=%s]" % ("left" if left == 1 else "right"),
                 "chest[facing={f},type=%s]" % ("right" if left == 1 else "left"), "crafting_table"]
        for (a, c), kind in zip(row, kinds):
            land.put(a, y, c, "minecraft:" + kind.format(f=side))
        land.put(x + 4, y, z + 4, "minecraft:spruce_slab[type=top]")
        land.put(x + 4, y + 1, z + 4, "minecraft:lantern")
        site["chests"] = [[*p[:1], y, p[1]] for p in row[2:4]]
        site["area"] = {"pos": [x + 6, y, z + 2], "size": [5, 3, 5]}

    def beds(self, site):
        """home area spots, best first: 3x3 floors with a bed's head in them and room to stand"""
        land, (x, z, w, d) = self.land, site["box"]
        out = []
        for y in (site["floor"], site["floor"] + 3, site["floor"] + 4, site["floor"] + 5):
            for a in range(x + 3, x + w - 1):
                for c in range(z + 1, z + d - 3):
                    cells = [(p, q) for p in range(a - 2, a + 1) for q in range(c, c + 3)]
                    here = [land.at(p, y, q) for p, q in cells]
                    if not any("_bed[" in s and "part=head" in s for s in here):
                        continue
                    room = sum(s == AIR and land.at(p, y + 1, q) == AIR for (p, q), s in zip(cells, here))
                    walls = sum(any(w in s for w in ("terracotta", "quartz", "log", "bricks")) for s in here)
                    if room:
                        out.append((-room + 2 * walls, [a, y, c]))
        return [p for _, p in sorted(out)]

    # -- small things --

    def lamps(self):
        land, done = self.land, 0
        middle, turns = set(map(tuple, self.plan["streets"])), 0
        for x, z in map(tuple, self.plan["lamps"]):
            if (x, z) not in self.streets:
                continue
            h, turns = self.streets[x, z], turns + 1
            order = TURN[turns % 4:] + TURN[:turns % 4]
            for side in order:
                i, k = DIRS[side]
                post, arm = (x + 2 * i, z + 2 * k), (x + i, z + k)
                if post in self.streets or post in self.taken or post in land.keep or land.built(*post) or arm not in self.streets:
                    continue
                if abs(land.ground(*post) - h) > 2 or land.built(*arm) or (x, z) not in middle:
                    continue
                if any((post[0] + a, post[1] + c) in self.lampposts for a in (-2, -1, 0, 1, 2) for c in (-2, -1, 0, 1, 2)):
                    continue
                y = self.streets[arm]
                if any(short(land.original(post[0] + a, y + b, post[1] + c)) == "lantern"
                       for a in range(-5, 6) for b in range(0, 7) for c in range(-5, 6)):
                    break  # the village already lights this spot
                land.level(*post, y, "minecraft:cobblestone", "minecraft:cobblestone", head=6)
                land.put(post[0], y + 1, post[1], stone(post[0], y + 1, post[1]))
                land.put(post[0], y + 2, post[1], "minecraft:stone_brick_wall")
                land.put(post[0], y + 3, post[1], "minecraft:oak_fence")
                land.put(post[0], y + 4, post[1], "minecraft:oak_fence")
                land.clear(arm[0], arm[1], y + 1, y + 5)
                land.put(arm[0], y + 4, arm[1], "minecraft:oak_fence")
                land.put(arm[0], y + 3, arm[1], AIR)
                land.put(arm[0], y + 5, arm[1], "minecraft:spruce_trapdoor[half=bottom]")
                land.put(post[0], y + 5, post[1], "minecraft:lantern")
                self.lampposts.add(post)
                self.taken.add(post)
                done += 1
                break
        return done

    lampposts = set()

    def feather(self, x0, z0, w, d, level):
        """eases the ground around a levelled plot"""
        for ring in (1, 2, 3):
            for x in range(x0 - ring, x0 + w + ring):
                for z in range(z0 - ring, z0 + d + ring):
                    if max(x0 - x, x - (x0 + w - 1), z0 - z, z - (z0 + d - 1)) != ring:
                        continue
                    if (x, z) in self.streets or (x, z) in self.taken or (x, z) in self.land.keep or self.land.built(x, z):
                        continue
                    base = level(min(max(x, x0), x0 + w - 1), min(max(z, z0), z0 + d - 1))
                    g = self.land.ground(x, z)
                    to = min(max(g, base - ring), base + ring)
                    if to != g and short(self.land.at(x, g, z)) != "water":
                        self.land.level(x, z, to)

    def field(self, place):
        """9x9 plots in steps of at most one block, water in each middle, a low hedge with gaps round the whole field.
        A field grows one crop, or the ones in its "crops" in turn: rows of plots going south, then the next column."""
        land, (x0, z0, w, d) = self.land, place["box"]
        sorts = place.get("crops") or [place["name"]]
        cols, rows = w // 9, d // 9
        level = {}
        for a in range(cols):
            for c in range(rows):
                hs = sorted(land.ground(x, z) for x in range(x0 + 9 * a, x0 + 9 * a + 9) for z in range(z0 + 9 * c, z0 + 9 * c + 9))
                level[a, c] = hs[len(hs) // 2]
        dist = lambda p, q: abs(p[0] - q[0]) + abs(p[1] - q[1])
        level = {p: (min(h + dist(p, q) for q, h in level.items()) + max(h - dist(p, q) for q, h in level.items())) // 2 for p in level}
        site = {"name": place["name"], "kind": "field", "box": place["box"], "plots": [], "crops": []}
        for n, ((a, c), y) in enumerate(sorted(level.items())):
            crop, ripe = CROPS[sorts[n % len(sorts)]]
            px, pz = x0 + 9 * a, z0 + 9 * c
            age = int(noise(px, 0, pz, 2) * 5) + 2
            for x in range(px, px + 9):
                for z in range(pz, pz + 9):
                    land.level(x, z, y, None, head=5)
                    land.put(x, y - 1, z, "minecraft:dirt")
                    if (x, z) == (px + 4, pz + 4):
                        land.put(x, y, z, "minecraft:spruce_slab[type=bottom,waterlogged=true]")
                    else:
                        land.put(x, y, z, "minecraft:farmland[moisture=7]")
                        grown = min(max(age + int(noise(x, 0, z, 4) * 3) - 1, 0), 7)
                        land.put(x, y + 1, z, f"{crop}[age={grown * ripe // 7}]")
            site["plots"].append([px + 8, y + 1, pz])
            site["crops"].append(sorts[n % len(sorts)])
        at = lambda x, z: level[(x - x0) // 9, (z - z0) // 9]
        self.feather(x0, z0, w, d, at)
        for x in range(x0 - 1, x0 + w + 1):
            for z in range(z0 - 1, z0 + d + 1):
                if x0 <= x < x0 + w and z0 <= z < z0 + d:
                    continue
                if (x, z) in self.streets or (x, z) in self.taken or (x, z) in land.keep or land.built(x, z):
                    continue
                corner = x in (x0 - 1, x0 + w) and z in (z0 - 1, z0 + d)
                gap = abs(x - (x0 + w // 2)) <= 1 or abs(z - (z0 + d // 2)) <= 1
                if gap and not corner:
                    continue
                g = land.ground(x, z)
                land.clear(x, z, g + 1, g + 2)
                land.put(x, g + 1, z, "minecraft:oak_log" if corner else "minecraft:oak_leaves[persistent=true]")
        self.sites.append(site)

    def pasture(self, place):
        """a fence that follows the hill, a gate towards the street, a trough and hay; the grass and its trees stay"""
        land, (x0, z0, w, d) = self.land, place["box"]
        x1, z1 = x0 + w - 1, z0 + d - 1
        ring = [(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if x in (x0, x1) or z in (z0, z1)]
        gates = [((x0 + w // 2, z1), "south"), ((x0 + w // 2, z0), "north"), ((x1, z0 + d // 2), "east"), ((x0, z0 + d // 2), "west")]
        best = None
        for (x, z), side in gates:
            i, k = DIRS[side]
            way = self.way((x + i, z + k))
            if way and (best is None or len(way) < len(best[2])):
                best = ((x, z), side, way)
        (gx, gz), side, way = best or (*gates[0], None)
        i, k = DIRS[side]
        g = land.ground(gx, gz)
        for step in (1, 0, -1, -2):  # flat ground right through the gate
            if (gx + i * step, gz + k * step) not in self.streets:
                land.level(gx + i * step, gz + k * step, g)
        if way:
            self.doorstep(way, g)
        # read before the first post goes in: a fence would count as ground for the next one
        around = {(x + a, z + c): land.ground(x + a, z + c) for x, z in ring for a in (-1, 0, 1) for c in (-1, 0, 1)}
        for x, z in ring:
            here = around[x, z]
            if (x, z) == (gx, gz):
                land.clear(x, z, here + 1, here + 3)
                land.put(x, here + 1, z, f"minecraft:oak_fence_gate[facing={side}]")
                continue
            high = max(here, *(around[x + a, z + c] for a in (-1, 0, 1) for c in (-1, 0, 1) if not land.built(x + a, z + c)))
            high = min(high, here + 3)
            for y in range(here + 1, max(high, here) + 2):
                if is_wood(land.at(x, y, z)):
                    continue
                land.put(x, y, z, "minecraft:oak_fence")
            if (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)) and soft(land.at(x, high + 2, z)):
                land.put(x, high + 2, z, "minecraft:lantern")
        # trough and hay beside the gate, inside
        for n, block in ((2, "minecraft:water_cauldron[level=3]"), (3, "minecraft:hay_block")):
            x, z = gx - i * 3 + n * abs(k), gz - k * 3 + n * abs(i)  # well clear of the fence, or it makes a step over it
            if x0 + 1 < x < x1 - 1 and z0 + 1 < z < z1 - 1 and not is_wood(land.at(x, land.ground(x, z) + 1, z)):
                y = land.ground(x, z)
                land.clear(x, z, y + 1, y + 2)
                land.put(x, y + 1, z, block)
        hs = [land.ground(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)]
        mid = (x0 + w // 2, z0 + d // 2)
        spots = []
        for x in range(x0 + 2, x1 - 1, 2):
            for z in range(z0 + 2, z1 - 1, 2):
                y = land.ground(x, z)
                if all(soft(land.at(x, y + b, z)) for b in (1, 2)) and short(land.at(x, y, z)) != "water" and "leaves" not in land.at(x, y + 1, z):
                    spots.append((noise(x, 0, z, 8), [x, y + 1, z]))
        self.sites.append({"name": place["name"], "kind": "pasture", "animal": place["name"],
                           "box": place["box"], "area": {"pos": [x1, min(hs), z0], "size": [w, max(hs) - min(hs) + 5, d]},
                           "gate": [gx, land.ground(gx, gz) + (0 if "gate" in land.at(gx, land.ground(gx, gz), gz) else 1), gz], "spots": [p for _, p in sorted(spots)[:6]], "middle": [mid[0], land.ground(*mid) + 1, mid[1]]})

    def secure(self, site):
        """walks out of a pasture the way an animal would, and puts another rail on the fence wherever that works"""
        land, (x0, z0, w, d) = self.land, site["box"]
        gate, raised = tuple(site["gate"]), 0

        def height(x, y, z):
            s = land.at(x, y, z)
            n = short(s)
            if s in survey.AIR or n == "water" or n.endswith("carpet"):
                return 0
            if "fence" in n or n.endswith("_wall"):
                return 1.5
            if "lantern" in n or "slab" in n and "type=bottom" in s:
                return .5
            return 0 if is_plant(s) and "leaves" not in n and "mushroom" not in n else 1

        def step(x, z, h):
            """where someone at height h ends up in the next column, or None"""
            for y in range(int(h) + 1, int(h) - 5, -1):
                t = height(x, y, z)
                if t:
                    return y + t if y + t <= h + 1.01 and not height(x, y + 1, z) else None
            return None

        def way_out():
            seen, queue = {gate[::2]}, deque()  # the gate is shut
            for x, y, z in site["spots"]:
                seen.add((x, z))
                queue.append((x, z, float(y)))
            while queue:
                x, z, h = queue.popleft()
                for i, k in DIRS.values():
                    n = (x + i, z + k)
                    to = None if n in seen else step(*n, h)
                    if to is None:
                        continue
                    if n[0] in (x0, x0 + w - 1) or n[1] in (z0, z0 + d - 1):
                        return n, to
                    seen.add(n)
                    queue.append((*n, to))
            return None

        while (out := way_out()) and raised < 200:
            (x, z), h = out
            y = int(h)
            if "lantern" in land.at(x, y, z):  # the lamp on a corner post goes one up
                land.put(x, y + 1, z, "minecraft:lantern")
            land.put(x, y, z, "minecraft:oak_fence")
            raised += 1
        return raised

    def stall(self, place, colour, label):
        """five by five: log posts, a sloping striped awning, a counter to the lane, chests at the back"""
        land, (x0, z0, w, d) = self.land, place["box"]
        front = "south" if z0 < -4146 else "north"
        hs = sorted(land.ground(x, z) for x in range(x0, x0 + w) for z in range(z0, z0 + d))
        g = hs[len(hs) // 2]
        zed = (lambda n: z0 + n) if front == "south" else (lambda n: z0 + d - 1 - n)  # 0 = back row, 4 = front row
        back = "north" if front == "south" else "south"
        for x in range(x0, x0 + w):
            for z in range(z0, z0 + d):
                land.level(x, z, g, "minecraft:spruce_planks", head=7)
        for x in (x0, x0 + 4):
            for n, tall in ((0, 4), (4, 3)):
                for y in range(1, tall + 1):
                    land.put(x, g + y, zed(n), "minecraft:oak_log")
        for x in range(x0 + 1, x0 + 4):
            for y in (1, 2, 3):
                land.put(x, g + y, zed(0), "minecraft:spruce_planks" if y == 1 else "minecraft:white_terracotta" if y == 2 else "minecraft:oak_fence")
        for x in range(x0, x0 + 5):
            cloth = f"minecraft:{colour}_wool" if x % 2 == x0 % 2 else "minecraft:white_wool"
            for n in range(5):
                land.put(x, g + (5 if n < 2 else 4), zed(n), cloth)
        for x in (x0 + 1, x0 + 3):
            land.put(x, g + 1, zed(4), "minecraft:barrel[facing=up]")
        land.put(x0 + 2, g + 1, zed(4), "minecraft:spruce_slab[type=top]")
        for n in (1, 2, 3):
            if n != 2:
                land.put(x0, g + 1, zed(n), "minecraft:spruce_slab[type=top]")
        land.put(x0 + 2, g + 3, zed(2), "minecraft:lantern[hanging=true]")
        words = [f"'{{\"text\":\"{t}\"}}'" for t in ("", *label, "", "")][:4]
        sign = f"minecraft:oak_wall_sign[facing={front}]{{front_text:{{messages:[{','.join(words)}]}}}}"
        out = zed(4) + (1 if front == "south" else -1)
        land.clear(x0 + 2, out, land.ground(x0 + 2, out) + 1, g + 2)
        land.put(x0 + 2, g + 1, out, sign)
        # the way in is the open side; goods stand in a double chest against the back wall
        kinds = ("right", "left") if front == "south" else ("left", "right")
        chests = [[x0 + 2, g + 1, zed(1)], [x0 + 3, g + 1, zed(1)]]
        for p, kind in zip(chests, kinds):
            land.put(*p, f"minecraft:chest[facing={front},type={kind}]")
        chests += [[x0 + 1, g + 1, zed(4)], [x0 + 3, g + 1, zed(4)]]  # the merchant fills the counter's barrels too
        self.sites.append({"name": place["name"], "kind": "stall", "box": place["box"], "chests": chests, "back": back,
                           "area": {"pos": [x0 + 4, g + 1, z0], "size": [5, 3, 5]}, "stand": [x0 + 1, g + 1, zed(2)]})

    # -- mines --

    def tunnel(self, cells, start, floor):
        """three wide and three high, one step at a time from the street's height to the mine's floor"""
        land, y = self.land, start
        wide = {}
        for n, (x, z) in enumerate(cells):
            y += (floor > y) - (floor < y) if n else 0
            for i in (-1, 0, 1):
                for k in (-1, 0, 1):
                    wide.setdefault((x + i, z + k), y)
        inside = 0
        for (x, z), f in sorted(wide.items()):
            if (x, z) in self.streets or land.built(x, z) and land.ground(x, z) < f + 6:
                continue
            for b in (1, 2, 3):
                if is_wood(land.at(x, f + b, z)):
                    land.fell(x, f + b, z)
                land.put(x, f + b, z, AIR)
            if soft(land.at(x, f, z)) or short(land.at(x, f, z)) in ("water", "gravel", "sand"):
                land.put(x, f, z, "minecraft:cobblestone")
            land.put(x, f, z, "minecraft:gravel" if noise(x, f, z) < .3 and not soft(land.original(x, f - 1, z)) else "minecraft:cobblestone")
            land.tops.pop((x, z), None)
        y, frames = start, 0
        for n, (x, z) in enumerate(cells):
            y += (floor > y) - (floor < y) if n else 0
            nxt = cells[min(n + 1, len(cells) - 1)]
            prv = cells[max(n - 1, 0)]
            covered = not soft(land.at(x, y + 4, z)) and not soft(land.at(x, y + 5, z))
            inside += covered
            straight = nxt[0] == prv[0] or nxt[1] == prv[1]
            if not covered or not straight or n in (0, len(cells) - 1) or (inside - 1) % 5:
                continue
            i, k = (1, 0) if nxt[0] == prv[0] else (0, 1)  # across the tunnel
            sides = [(x + 2 * s * i, z + 2 * s * k) for s in (-1, 1)]
            if any(p in wide for p in sides):
                continue
            for a, c in sides:
                for b in (1, 2, 3):
                    land.put(a, y + b, c, "minecraft:oak_log")
            for s in range(-2, 3):
                land.put(x + s * i, y + 4, z + s * k, f"minecraft:stripped_spruce_log[axis={'x' if i else 'z'}]")
            land.put(x, y + 3, z, "minecraft:lantern[hanging=true]")
            frames += 1
        return y, frames

    def dig(self, first, y, block, most, ways=None):
        """The rooms a mine grows by, each through a short tunnel from one before it: 16x16 and 8 high on a grid with four blocks
        of rock between, nearest first. Only where there is mostly rock, nothing built, and on the hill a roof over it.
        first: {(0, 0): (low x, low z)}; block(x1, z1, x2, z2): keep out; ways: the first steps allowed."""
        ox, oz = first
        fine = {}

        def fits(a, c):
            if (a, c) not in fine:
                x1, z1 = ox + 20 * a, oz + 20 * c
                x2, z2 = x1 + 15, z1 + 15
                fine[a, c] = not block(x1, z1, x2, z2) and (
                    y < 0 or all(self.land.world_ground(x, z) >= y + 11 for x in range(x1 - 1, x2 + 2, 3) for z in range(z1 - 1, z2 + 2, 3)))
                hollow = wet = 0
                for b in range(y - 1, y + 9):
                    for x in range(x1 - 1, x2 + 2):
                        if not fine[a, c]:
                            break
                        for z in range(z1 - 1, z2 + 2):
                            n = short(self.land.original(x, b, z))
                            hollow += n in ("air", "cave_air")
                            wet += n in ("water", "lava")
                            if any(k in n for k in MADE):
                                fine[a, c] = False
                fine[a, c] = fine[a, c] and hollow < 1100 and wet < 160
            return fine[a, c]

        rooms, seen = [], {(0, 0)}
        queue = [((0, 0), None)]
        while queue and len(rooms) < most:
            queue.sort(key=lambda q: abs(q[0][0]) + abs(q[0][1]))
            (a, c), side = queue.pop(0)
            x1, z1 = ox + 20 * a, oz + 20 * c
            x2, z2 = x1 + 15, z1 + 15
            # side: where it lies from the room before it. The way in comes out at a corner, which is where a miner starts.
            corner, facing, door = {"west": ((x2, z1), "south", (x2 - 1, z1, x2 + 4, z1 + 2)), "east": ((x1, z1), "east", (x1 - 4, z1, x1 + 1, z1 + 2)),
                                    "north": ((x1, z2), "north", (x1, z2 - 1, x1 + 2, z2 + 4)), "south": ((x1, z1), "east", (x1, z1 - 4, x1 + 2, z1 + 1)),
                                    None: (None, None, None)}[side]
            rooms.append({"room": [x1, y, z1, x2, y + 7, z2], "corner": corner and [corner[0], y, corner[1]], "facing": facing, "door": door})
            for way, (i, k) in DIRS.items():
                n = (a + i, c + k)
                if n not in seen and (ways is None or side is not None or way in ways) and fits(*n):
                    seen.add(n)
                    queue.append((n, way))
        return rooms

    def lift(self, name, corner, dx, dz, top):
        """a lift house at the end of a mine's tunnel, a ladder shaft, and a hall with a store at the bottom of the world"""
        land = self.land
        cx, cz = corner[0] + 4 * dx, corner[1] + 4 * dz
        lx, lz = cx + 3 * dx, cz - 4  # the ladder, away from the way in
        y0, y1 = DEEP, top
        for x in range(lx - 1, lx + 2):
            for z in range(lz - 1, lz + 2):
                for y in range(y0 - 1, y1):
                    land.put(x, y, z, "minecraft:ladder[facing=south]" if (x, z) == (lx, lz) and y >= y0 else "minecraft:cobbled_deepslate" if y < 4 else "minecraft:cobblestone")
        for floor in (y0, y1):
            wall = "minecraft:deepslate_bricks" if floor == y0 else "minecraft:cobblestone"
            for x in range(cx - 5, cx + 6):
                for z in range(cz - 5, cz + 6):
                    edge = max(abs(x - cx), abs(z - cz)) == 5
                    for y in range(floor - 1, floor + 7):
                        if y in (floor - 1, floor + 6):
                            if (x, z) != (lx, lz) or floor == y1 and y == floor + 6:  # the ladder goes through
                                r = noise(x, y, z, 3)
                                land.put(x, y, z, "minecraft:gravel" if r < .15 and y < floor and floor > 0 else wall)
                        elif not edge:
                            land.put(x, y, z, AIR)
                        elif floor == y0 or soft(land.original(x, y, z)):
                            # leave the tunnel's way in open
                            if floor == y1 and land.new.get((x, y, z)) == AIR:
                                continue
                            land.put(x, y, z, wall)
            for i in (-4, 4):
                for k in (-4, 4):
                    if (cx + i, cz + k) in (corner, (lx, lz)):
                        continue
                    for y in range(floor, floor + 6):
                        land.put(cx + i, y, cz + k, "minecraft:spruce_log")
            for i in range(-4, 5):
                for k in (-2, 2):
                    if (cx + i, cz + k) != (lx, lz):
                        land.put(cx + i, floor + 5, cz + k, "minecraft:stripped_spruce_log[axis=x]")
            for i in (-3, 3):
                for k in (-2, 2):
                    land.put(cx + i, floor + 4, cz + k, "minecraft:lantern[hanging=true]")
            # the cage: iron bars at the corners, a plank floor and roof, a chain up into the rock
            for i in (-1, 0, 1):
                for k in (-1, 0, 1):
                    land.put(cx + i, floor - 1, cz + k, "minecraft:spruce_planks")
                    land.put(cx + i, floor + 3, cz + k, "minecraft:spruce_slab[type=bottom]")
                    if i and k:
                        for y in range(floor, floor + 3):
                            land.put(cx + i, y, cz + k, "minecraft:iron_bars")
            for y in (floor + 4, floor + 5):
                land.put(cx, y, cz, "minecraft:chain[axis=y]")
        for y in range(y0, y0 + 6):
            land.put(lx, y, lz, "minecraft:ladder[facing=south]")
        land.put(lx, y1 - 1, lz, "minecraft:spruce_trapdoor[facing=south,half=top]")
        # one row: the mod only sees a container with air above it
        chests = [[cx - 3 + n, y0, cz + 4] for n in range(6)]
        for x, y, z in chests:
            land.put(x, y, z, "minecraft:barrel[facing=north]")
        self.sites.append({"name": name + " store", "kind": "store", "box": [cx - 4, cz - 4, 9, 9], "floor": y0, "chests": chests,
                           # its corner is where workers walk to first, so not on a post
                           "area": {"pos": [cx + 2, y0, cz - 2], "size": [6, 3, 7]}, "door": [cx, cz, "south"], "homes": []})
        # and up here, along the far wall, the store of the mine in the hill next to it
        row = [[cx + 4 * dx, y1, cz - 2 + n] for n in range(6)]
        for x, y, z in row:
            land.put(x, y, z, f"minecraft:barrel[facing={'west' if dx > 0 else 'east'}]")
        if name != "Mine 6":  # Mine 5 is too far a walk from its lift, and has its own (yard)
            self.sites.append({"name": f"Mine {int(name[5:]) - 1} store", "kind": "store", "box": [cx - 4, cz - 4, 9, 9], "floor": y1, "chests": row,
                               "area": {"pos": [cx + 4 if dx > 0 else cx - 2, y1, cz - 2], "size": [3, 3, 6]}, "door": [cx, cz, "south"], "homes": []})
        return [cx, y1, cz], [cx, y0, cz]

    def yard(self, name, x, y, z):
        """a mine's store where its tunnel turns: three barrels in the wall west of (x, z)"""
        row = [[x - 2, y, z + k] for k in (-1, 0, 1)]
        for a, b, c in row:
            self.land.put(a, b, c, "minecraft:barrel[facing=east]")
            self.land.put(a, b + 1, c, AIR)
            self.land.put(a, b + 2, c, "minecraft:stripped_spruce_log[axis=z]")
        self.dug.append((x - 3, z - 2, x + 1, z + 2))
        self.sites.append({"name": name + " store", "kind": "store", "box": [x - 2, z - 1, 3, 3], "floor": y, "chests": row,
                           "area": {"pos": [x - 1, y, z - 1], "size": [2, 3, 3]}, "door": [x, z, "east"], "homes": []})

    def mine(self, name, cells, start, corner, facing, room_y, deep=None):
        """facing: the way the room runs from its corner; the corner is where the miner walks in.
        deep: the way the rooms start from the hall at the bottom of a lift, for a mine that has one"""
        end, frames = self.tunnel(cells, start, room_y - 1)
        fx, fz, sx, sz = {"north": (0, -1, 1, 0), "south": (0, 1, -1, 0), "west": (-1, 0, 0, -1), "east": (1, 0, 0, 1)}[facing]
        cx, cz = corner
        far = (cx + 15 * (fx + sx), cz + 15 * (fz + sz))
        x1, x2 = sorted((cx, far[0]))
        z1, z2 = sorted((cz, far[1]))
        # step in from the tunnel's end, wide enough for the miner to turn
        door = []
        for a in range(3):
            for b in range(3):
                x, z = cx + a * (fx + sx), cz + b * (fz + sz)
                door.append((x, z))
        lx, lz = cells[-1]
        x, z = lx, lz
        while (x, z) != (cx, cz):
            x += (cx > x) - (cx < x)
            if (x, z) != (cx, cz):
                z += (cz > z) - (cz < z)
            door.append((x, z))
            door.append((x, z + 1) if fz + sz > 0 or facing == "south" else (x, z - 1))
        for x, z in door:
            for b in range(3):
                self.land.put(x, room_y + b, z, AIR)
            if soft(self.land.at(x, room_y - 1, z)):
                self.land.put(x, room_y - 1, z, "minecraft:cobblestone")
        wet = [(x, y, z) for x in range(x1 - 1, x2 + 2) for z in range(z1 - 1, z2 + 2) for y in range(room_y - 1, room_y + 9)
               if short(self.land.original(x, y, z)) in ("water", "lava")]
        holes = sum(self.land.original(x, y, z) in survey.AIR for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)
                    for y in range(room_y, room_y + 8))
        site = {"name": name, "kind": "mine", "wet": len(wet), "holes": holes, "end": end, "frames": frames, "vein": "deep" if deep else "hill"}
        self.sites.append(site)
        if not deep:
            self.dug.append((x1, z1, x2, z2))
            first = {"room": [x1, room_y, z1, x2, room_y + 7, z2], "corner": [cx, room_y, cz], "facing": facing,
                     # as far as two blocks out into the tunnel, or closing the rock round the room would close the way in
                     "door": [*(min(p[i] for p in door if x1 - 2 <= p[0] <= x2 + 2 and z1 - 2 <= p[1] <= z2 + 2) for i in (0, 1)),
                              *(max(p[i] for p in door if x1 - 2 <= p[0] <= x2 + 2 and z1 - 2 <= p[1] <= z2 + 2) for i in (0, 1))]}
            self.growing.append((site, (x1, z1), room_y, [first]))
            return
        top, foot = self.lift(name, corner, fx + sx, fz + sz, room_y)
        site["lift"] = {"top": top, "foot": foot}
        self.dug.append((top[0] - 6, top[2] - 6, top[0] + 6, top[2] + 6))
        # the hall counts as the room before the first one: nine wide, so the grid's origin sits where its doors line up
        ox, oz = {"west": (foot[0] - 24, foot[2] - 2), "east": (foot[0] + 9, foot[2] - 2), "north": (foot[0] - 2, foot[2] - 24)}[deep]
        self.growing.append((site, (ox, oz), DEEP, []))
        site["start"] = deep

    def grow(self):
        """plans every mine's rooms, once all of them have their place"""
        for site, origin, y, rooms in self.growing:
            # workers only look for their store 64 blocks to each side
            sx, _, sz = next(s["area"]["pos"] for s in self.sites if s["name"] == site["name"] + " store")
            near = lambda x1, z1, x2, z2: max(abs(x1 - sx), abs(x2 - sx), abs(z1 - sz), abs(z2 - sz)) > 61 or \
                any(x1 - 5 <= c and a <= x2 + 5 and z1 - 5 <= d and b <= z2 + 5 for a, b, c, d in taken)
            if site["vein"] == "hill":
                taken = [d for d in self.dug if d != (*origin, origin[0] + 15, origin[1] + 15)] + \
                    [tuple(m["room"][i] for i in (0, 2, 3, 5)) for s in self.sites if s["kind"] == "mine" for m in s.get("rooms", [])]
                tunnels = {(x, z) for x, z in self.tunnels}
                block = lambda *b: near(*b) or any(b[0] - 3 <= x <= b[2] + 3 and b[1] - 3 <= z <= b[3] + 3 for x, z in tunnels)
                rooms += self.dig(origin, y, block, 12)[1:]
            else:
                taken = [(p[0] - 5, p[2] - 5, p[0] + 5, p[2] + 5) for p in [site["lift"]["foot"]]]
                grown = self.dig(origin, y, near, 16)
                x1, _, z1, x2, _, z2 = grown[0]["room"]
                corner, facing, door = {"west": ((x2, z1), "south", (x2 - 1, z1, x2 + 5, z1 + 2)), "east": ((x1, z1), "east", (x1 - 5, z1, x1 + 1, z1 + 2)),
                                        "north": ((x1, z2), "north", (x1, z2 - 1, x1 + 2, z2 + 5))}[site["start"]]
                grown[0].update(corner=[corner[0], y, corner[1]], facing=facing, door=door)
                rooms += grown
            site["rooms"] = rooms

    # -- docks --

    # The main decks stand two blocks above the water on pilings, railed; steps lead down to walkways right at the waterline.

    def over(self, boxes):
        cells = {(x, z) for x0, z0, w, d in boxes for x in range(x0, x0 + w) for z in range(z0, z0 + d)}
        return {(x, z) for x, z in cells if short(self.land.original(x, 62, z)) in WET}

    def piling(self, x, z, top, glow=False):
        """a log post from the bed of the lake up to `top`; `glow` sets a sea lantern in it under water"""
        y = top
        while y > 45 and (y > 62 or short(self.land.original(x, y, z)) in WET):
            self.land.put(x, y, z, "minecraft:sea_lantern" if glow and y == 60 else "minecraft:spruce_log")
            y -= 1

    def deck(self, boxes, gaps=(), bare=(), lanes=()):
        """a raised deck: planks with a paler lane down the middle, posts on pilings every five blocks and rails between them.
        gaps: edge blocks left open for steps; bare: boxes whose edge something else closes off"""
        land, cells = self.land, self.over(boxes)
        closed = {(x, z) for x0, z0, w, d in bare for x in range(x0, x0 + w) for z in range(z0, z0 + d)}
        lane = {c for box in lanes for c in self.over([box])}
        for x, z in sorted(cells):
            out_x = [i for i in (-1, 1) if (x + i, z) not in cells]
            out_z = [k for k in (-1, 1) if (x, z + k) not in cells]
            inner = not out_x and not out_z and any((x + i, z + k) not in cells for i in (-1, 1) for k in (-1, 1))
            if (x, z) in lane:
                land.put(x, 64, z, "minecraft:stripped_oak_log[axis=z]" if (x, z - 1) in lane and (x, z + 1) in lane or
                         (x - 1, z) not in lane and (x + 1, z) not in lane else "minecraft:stripped_oak_log[axis=x]")
            elif out_x or out_z:
                land.put(x, 64, z, f"minecraft:stripped_spruce_log[axis={'z' if out_x else 'x'}]")
            else:
                land.put(x, 64, z, "minecraft:spruce_slab[type=top]")
            if not (out_x or out_z or inner):
                continue
            beside = any((x + i, z + k) in gaps for i, k in DIRS.values())
            post = inner or (out_x and out_z) or beside or (x + z) % 5 == 0
            if (x, z) in gaps:
                continue
            if post:
                self.piling(x, z, 63)
            if (x, z) in closed:
                continue
            if not post:
                land.put(x, 65, z, "minecraft:spruce_fence")
                continue
            land.put(x, 64, z, "minecraft:spruce_log")
            land.put(x, 65, z, "minecraft:spruce_log")
            land.put(x, 66, z, "minecraft:lantern" if beside or (x + z) // 5 % 2 else "minecraft:spruce_trapdoor[half=bottom]")

    def landing(self, boxes, posts=(), glow=()):
        """a walkway at the waterline, skirted with trapdoors, with squat posts and lights under water"""
        land, cells = self.land, self.over(boxes)
        for x, z in sorted(cells):
            land.put(x, 62, z, "minecraft:spruce_slab[type=top,waterlogged=true]")
            for side, (i, k) in DIRS.items():
                n = (x + i, z + k)
                if n not in cells and short(land.original(n[0], 62, n[1])) in WET and (n[0], 62, n[1]) not in land.new:
                    land.put(n[0], 62, n[1], f"minecraft:spruce_trapdoor[facing={side},half=top,open=true,waterlogged=true]")
        for n, (x, z) in enumerate(posts):
            self.piling(x, z, 63, glow=(x, z) in glow)
            land.put(x, 64, z, "minecraft:lantern" if n % 2 == 0 else "minecraft:spruce_trapdoor[half=bottom]")

    def steps(self, cells, up):
        """two steps between the waterline (62) and the raised deck (64); `cells` are the upper ones, `up` the way they climb"""
        i, k = DIRS[up]
        down = TURN[(TURN.index(up) + 2) % 4]
        for x, z in cells:
            self.land.put(x, 64, z, f"minecraft:spruce_stairs[facing={up}]")
            self.land.put(x, 63, z, f"minecraft:spruce_stairs[facing={down},half=top]")
            self.land.put(x - i, 63, z - k, f"minecraft:spruce_stairs[facing={up}]")
            if short(self.land.original(x - i, 62, z - k)) in WET:
                self.land.put(x - i, 62, z - k, "minecraft:spruce_slab[type=top,waterlogged=true]")

    def arch(self, one, two, facing, words):
        """two tall posts and a slim roof over the way in, with a hanging sign and two lanterns"""
        (x1, z1), (x2, z2) = one, two
        i, k = int(x1 != x2), int(z1 != z2)
        for x, z in (one, two):
            self.piling(x, z, 65)
            for y in (66, 67):
                self.land.put(x, y, z, "minecraft:spruce_fence")
        for x, z in line([(x1 - i, z1 - k), (x2 + i, z2 + k)]):
            self.land.put(x, 68, z, f"minecraft:stripped_spruce_log[axis={'x' if i else 'z'}]")
            self.land.put(x, 69, z, "minecraft:dark_oak_slab[type=bottom]")
        for x, z in ((x1 - i, z1 - k), (x2 + i, z2 + k)):
            self.land.put(x, 67, z, "minecraft:lantern[hanging=true]")
        text = ",".join(f"'{{\"text\":\"{t}\"}}'" for t in ("", *words, "", "")[:4])
        turned = {"south": 0, "west": 4, "north": 8, "east": 12}[facing]
        self.land.put((x1 + x2) // 2, 67, (z1 + z2) // 2, f"minecraft:spruce_hanging_sign[rotation={turned}]{{front_text:{{messages:[{text}]}}}}")

    def dock_lamp(self, x, z, side):
        """the village's own lamp, standing on a post of the rail"""
        i, k = DIRS[side]
        self.piling(x, z, 65)
        self.land.put(x, 66, z, "minecraft:stone_brick_wall")
        for y in (67, 68):
            self.land.put(x, y, z, "minecraft:oak_fence")
        self.land.put(x + i, 68, z + k, "minecraft:oak_fence")
        self.land.put(x + i, 67, z + k, "minecraft:lantern[hanging=true]")
        for a, c in ((x, z), (x + i, z + k)):
            self.land.put(a, 69, c, "minecraft:spruce_trapdoor[half=bottom]")

    def roof(self, x0, z0, w, d, y, gable):
        """a wooden roof one block wider than the walls all round; `w` is odd. Gable: ridge north to south, ends boarded up"""
        land, x1, z1 = self.land, x0 + w - 1, z0 + d - 1
        for ring in range((w + 1) // 2):
            a, b, c, e, h = x0 - 1 + ring, x1 + 1 - ring, z0 - 1 + ring, z1 + 1 - ring, y + ring
            if gable:
                for z in range(z0 - 1, z1 + 2):
                    wood = "spruce" if z in (z0 - 1, z1 + 1) else "dark_oak"
                    land.put(a, h, z, f"minecraft:{wood}_stairs[facing=east]")
                    land.put(b, h, z, f"minecraft:{wood}_stairs[facing=west]")
                    if z in (z0, z1) and ring:
                        for x in range(a + 1, b):
                            land.put(x, h, z, "minecraft:spruce_planks")
                continue
            wood = "dark_oak" if ring else "spruce"
            for x in range(a + 1, b):
                land.put(x, h, c, f"minecraft:{wood}_stairs[facing=south]")
                land.put(x, h, e, f"minecraft:{wood}_stairs[facing=north]")
            for z in range(c + 1, e):
                land.put(a, h, z, f"minecraft:{wood}_stairs[facing=east]")
                land.put(b, h, z, f"minecraft:{wood}_stairs[facing=west]")
            for x, z, f in ((a, c, "east"), (b, c, "south"), (b, e, "west"), (a, e, "north")):
                land.put(x, h, z, f"minecraft:{wood}_stairs[facing={f},shape=outer_right]")
        mid, top = x0 + w // 2, y + (w + 1) // 2
        for z in range(z0 - 1, z1 + 2) if gable else [z0 + d // 2]:
            land.put(mid, top, z, "minecraft:spruce_planks")
            land.put(mid, top + 1, z, "minecraft:spruce_slab[type=bottom]")
        for x in (x0 - 1, x1 + 1):
            for z in (z0 - 1, z1 + 1):
                land.put(x, y - 1, z, "minecraft:lantern[hanging=true]")
        return mid, top

    def hut(self, x0, z0):
        """the fisherman's hut, 7 by 6: stone footing, plastered walls, a hatch and a doorway to the east, a smoking chimney"""
        land, x1, z1 = self.land, x0 + 6, z0 + 5
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                land.put(x, 64, z, "minecraft:spruce_planks")
                corner = x in (x0, x1) and z in (z0, z1)
                if not (x in (x0, x1) or z in (z0, z1)):
                    continue
                if corner:
                    self.piling(x, z, 63)
                for y in (65, 66, 67):
                    land.put(x, y, z, "minecraft:spruce_log" if corner else stone(x, y, z) if y == 65 else "minecraft:red_terracotta")
                land.put(x, 68, z, f"minecraft:stripped_spruce_log[axis={'z' if x in (x0, x1) and not corner else 'x'}]")
        for y in (66, 67):
            for z in (z0 + 1, z0 + 4):
                land.put(x0, y, z, "minecraft:glass_pane")
            land.put(x0 + 4, y, z1, "minecraft:glass_pane")
        # the hatch: a counter under a striped awning; and the doorway
        for n, z in enumerate((z0 + 1, z0 + 2, z0 + 3)):
            land.put(x1, 65, z, "minecraft:spruce_planks")
            land.put(x1, 66, z, AIR)
            land.put(x1, 67, z, AIR)
            land.put(x1 + 1, 67, z, f"minecraft:{('blue', 'white', 'blue')[n]}_carpet")
            land.put(x1 + 1, 66, z, "minecraft:spruce_trapdoor[half=top]")
        for y in (65, 66, 67):
            land.put(x1, y, z0 + 4, AIR)
        # colours and a name on the side people walk up to
        for x, colour in ((x0 + 1, "light_blue"), (x0 + 2, "orange"), (x0 + 4, "blue"), (x0 + 5, "white")):
            land.put(x, 67, z0 - 1, f"minecraft:{colour}_wall_banner[facing=north]")
        text = ",".join(f"'{{\"text\":\"{t}\"}}'" for t in ("", "Reece", "Fishing Hut", ""))
        land.put(x0 + 3, 69, z0 - 1, f"minecraft:spruce_wall_sign[facing=north]{{front_text:{{messages:[{text}]}}}}")
        mid, top = self.roof(x0, z0, 7, 6, 68, gable=True)
        land.put(mid, top - 1, z0 + 2, "minecraft:chain[axis=y]")
        land.put(mid, top - 2, z0 + 2, "minecraft:lantern[hanging=true]")
        # hearth and chimney in the back corner
        cx, cz = x0 + 2, z1 - 1
        land.put(cx, 65, cz, "minecraft:smoker[facing=north]")
        for y in range(66, 74):
            land.put(cx, y, cz, "minecraft:cobblestone" if noise(cx, y, cz) < .6 else "minecraft:mossy_cobblestone")
        land.put(cx, 74, cz, "minecraft:hay_block")
        land.put(cx, 75, cz, "minecraft:campfire[lit=true,signal_fire=true]")
        for side, (i, k) in DIRS.items():
            for y in (74, 75):
                land.put(cx + i, y, cz + k, f"minecraft:spruce_trapdoor[facing={side},half=bottom,open=true]")
        chests = [[x0 + 1, 65, z0 + 1 + n] for n in range(4)]
        for n, spot in enumerate(chests):
            land.put(*spot, f"minecraft:chest[facing=east,type={'left' if n % 2 == 0 else 'right'}]")
        land.put(x0 + 4, 65, z1 - 1, "minecraft:crafting_table")
        return chests

    def racks(self, x, zs):
        """frames for drying the catch"""
        for z in zs:
            for a in (x, x + 3):
                for y in (65, 66):
                    self.land.put(a, y, z, "minecraft:spruce_fence")
            for a in range(x, x + 4):
                self.land.put(a, 67, z, "minecraft:spruce_fence")
            for a in (x + 1, x + 2):
                self.land.put(a, 66, z, "minecraft:chain[axis=y]")

    def cargo(self, x, y, z, stacked=True):
        """crates and barrels, waiting to be carried off"""
        for i, b, k, block in ((0, 0, 0, "barrel[facing=up]"), (1, 0, 0, "composter"), (0, 0, 1, "barrel[facing=east]"), (0, 1, 0, "barrel[facing=south]"),
                               (1, 1, 0, "spruce_trapdoor[half=bottom]"), (0, 1, 1, "potted_fern")):
            if stacked or not b:
                self.land.put(x + i, y + b, z + k, "minecraft:" + block)

    def fishing_dock(self):
        """a railed pier to the fisherman's hut out over deep water, a floating mooring beside it and a landing in front to fish from"""
        land = self.land
        # Gil stands on the shore right here; planks over the water next to them are the one exception to leaving characters' surroundings alone
        shore = {(x, -4055) for x in (3406, 3407, 3408)}
        guarded, land.keep = land.keep, land.keep - shore
        for x, z in shore:
            land.put(x, 62, z, "minecraft:spruce_slab[type=top,waterlogged=true]")
        land.keep = guarded
        self.steps([(x, -4053) for x in (3406, 3407, 3408)], "south")
        gaps = {(x, -4052) for x in (3406, 3407, 3408)} | {(3409, z) for z in (-4049, -4048, -4047)} | {(x, -4036) for x in (3406, 3407, 3408)}
        self.deck([(3405, -4052, 5, 8), (3397, -4044, 17, 9)], gaps, bare=[(3405, -4052, 5, 1)], lanes=[(3407, -4052, 1, 17)])
        self.arch((3405, -4052), (3409, -4052), "north", ("Reece", "Fishing Dock"))
        self.dock_lamp(3405, -4047, "east")
        chests = self.hut(3398, -4043)
        self.racks(3409, (-4042, -4040))
        self.cargo(3411, 65, -4038)
        # the floating mooring: a walkway with a crosspiece
        self.steps([(3410, z) for z in (-4049, -4048, -4047)], "west")
        self.landing([(3412, -4049, 5, 3), (3415, -4051, 2, 7)], posts=[(3416, -4051), (3416, -4045)], glow=[(3416, -4045)])
        # the landing to fish from
        self.steps([(x, -4035) for x in (3406, 3407, 3408)], "north")
        self.landing([(3404, -4033, 7, 4)], posts=[(3404, -4030), (3410, -4033), (3410, -4030), (3404, -4033)], glow=[(3404, -4030), (3410, -4030)])
        land.put(3405, 63, -4033, "minecraft:barrel[facing=up]")
        land.put(3410, 63, -4032, "minecraft:spruce_stairs[facing=east]")
        land.put(3410, 63, -4031, "minecraft:spruce_stairs[facing=east]")
        self.sites.append({"name": "Dock store", "kind": "store", "box": [3398, -4043, 7, 6], "chests": chests, "floor": 65,
                           "door": [3405, -4039, "east"], "area": {"pos": [3401, 65, -4042], "size": [3, 2, 4]}})
        self.sites.append({"name": "Fishing water", "kind": "fish", "spots": [[3406, 63, -4031], [3408, 63, -4031]],  # where they stand to fish
                           "area": {"pos": [3410, 63, -4031], "size": [7, 2, 14]}})
        self.boats += [[3413, -4051, 180, "oak"], [3418, -4048, 0, "spruce"], [3402, -4031, 20, "dark_oak"]]

    def boat_landing(self):
        """two railed piers round a small harbour, a pavilion where they meet, and floating walkways with boats between them"""
        land = self.land
        for x, z in self.over([(3420, -4070, 2, 3)]):
            land.put(x, 62, z, "minecraft:spruce_slab[type=top,waterlogged=true]")
        self.steps([(3423, z) for z in (-4070, -4069, -4068)], "east")
        gaps = {(3424, z) for z in (-4070, -4069, -4068)} | {(x, -4067) for x in (3426, 3427, 3428)} | {(x, -4066) for x in (3434, 3435, 3436)}
        self.deck([(3424, -4071, 8, 5), (3432, -4072, 7, 7)], gaps, bare=[(3424, -4071, 1, 5)], lanes=[(3424, -4069, 12, 1)])
        self.arch((3424, -4071), (3424, -4067), "west", ("Reece", "Boat Landing"))
        self.dock_lamp(3429, -4071, "south")
        # the pavilion
        for x in (3433, 3437):
            for z in (-4071, -4067):
                for y in (65, 66, 67):
                    land.put(x, y, z, "minecraft:spruce_log")
        for n in range(5):
            for z in (-4071, -4067):
                land.put(3433 + n, 68, z, "minecraft:stripped_spruce_log[axis=x]")
            for x in (3433, 3437):
                land.put(x, 68, -4071 + n, "minecraft:stripped_spruce_log[axis=z]")
        mid, top = self.roof(3433, -4071, 5, 5, 68, gable=False)
        land.put(mid, top - 1, -4069, "minecraft:lantern[hanging=true]")
        for z in (-4070, -4069, -4068):
            land.put(3437, 65, z, "minecraft:spruce_stairs[facing=east]")
        self.cargo(3425, 65, -4070, stacked=False)
        # two floating walkways, a boat on each side
        self.steps([(x, -4066) for x in (3426, 3427, 3428)], "north")
        self.landing([(3426, -4064, 3, 6)], posts=[(3426, -4059), (3428, -4059)], glow=[(3426, -4059)])
        self.steps([(x, -4065) for x in (3434, 3435, 3436)], "north")
        self.landing([(3434, -4063, 3, 5)], posts=[(3434, -4059), (3436, -4059)], glow=[(3434, -4059)])
        self.boats += [[3424, -4061, 0, "oak"], [3431, -4061, 0, "spruce"], [3438, -4061, 0, "dark_oak"]]


def line(points):
    out = [tuple(points[0])]
    for x, z in points[1:]:
        while out[-1] != (x, z):
            a, c = out[-1]
            out.append((a + (x > a) - (x < a), c) if a != x else (a, c + (z > c) - (z < c)))
    return out


HOUSES = {(9, 9): ["small_3", "big_1"], (9, 11): ["big_3"], (9, 7): ["small_2"], (11, 7): ["med_1"], (7, 7): ["small_1"], (9, 8): ["med_2"],
          (13, 9): ["big_2"], (7, 8): ["small_4"]}
SHOPS = {"Orchard": "orchard", "Library": "library", "Tannery": "tannery", "Cartographer": "cartographer", "Alchemist": "alchemist",
         "Vineyard": "vineyard", "Smith": "butcher"}  # the mod's smithy is too big for its plot
STALLS = {"Produce": ("lime", ("Reece", "Produce")), "Bakery": ("yellow", ("Reece", "Bakery")), "Butcher": ("red", ("Reece", "Butcher")),
          "Dairy & eggs": ("light_blue", ("Dairy", "and eggs")), "Fish": ("blue", ("Reece", "Fish")), "Wool": ("pink", ("Reece", "Wool")),
          "Timber": ("brown", ("Reece", "Timber")), "Stone & coal": ("gray", ("Stone", "and coal"))}
DEEP = -56  # floor of the deep mines: diamonds are commonest just above the bedrock
MADE = ("planks", "brick", "chest", "spawner", "fence", "cobweb", "rail", "sculk", "stairs", "slab", "wool", "log", "torch", "lantern", "door",
        "mossy", "chiseled", "polished", "bone", "portal", "tiles", "vault", "amethyst")
MINES = [  # name, tunnel corners, room corner, the way the room runs, floor y, and for a deep mine which way it starts at the bottom
    ("Mine 1", [(3283, -4087), (3272, -4087), (3272, -4081)], (3269, -4081), "west", 80),
    ("Mine 2", [(3272, -4081), (3272, -4076)], (3269, -4076), "south", 80, "west"),
    ("Mine 3", [(3349, -4215), (3349, -4242)], (3347, -4241), "west", 76),
    ("Mine 4", [(3349, -4241), (3349, -4242)], (3352, -4241), "north", 76, "north"),
    ("Mine 5", [(3552, -4238), (3552, -4247), (3561, -4247)], (3564, -4247), "north", 72),
    ("Mine 6", [(3612, -4229), (3612, -4238), (3604, -4238)], (3604, -4241), "north", 72, "west"),
]
WET = ("water", "seagrass", "kelp", "kelp_plant", "tall_seagrass")
CROPS = {  # name on the plan: (block, the age to plant up to). Flax grows a second block above age 3, so it starts low.
    "Wheat": ("minecraft:wheat", 7), "Carrots": ("minecraft:carrots", 7), "Potatoes": ("minecraft:potatoes", 7),
    "Beetroot": ("minecraft:beetroots", 3), "Corn": ("farm_and_charm:corn_crop", 4), "Barley": ("farm_and_charm:barley_crop", 4),
    "Oats": ("farm_and_charm:oat_crop", 5), "Lettuce": ("farm_and_charm:lettuce_crop", 3),
    "Strawberries": ("farm_and_charm:strawberry_crop", 5), "Onions": ("farmersdelight:onions", 7),
    "Cabbages": ("farmersdelight:cabbages", 7), "Flax": ("supplementaries:flax", 3), "Tea": ("herbalbrews:tea_plant", 3),
    "Coffee": ("herbalbrews:coffee_plant", 3), "Ginger": ("snowyspirit:ginger", 7),
}
LATE = ("lantern", "_banner", "_door[", "_bed[", "carpet", "potted_", "trapdoor", "torch",
        "_sign", "ladder", "cake", "button", "lever", "vine", "fern", "flower", "poppy", "rail")


def commands(blocks, order):
    """fill and setblock commands for {pos: state}, runs merged"""
    out, left = [], dict(blocks)
    for p in sorted(left, key=order):
        if p not in left:
            continue
        (x, y, z), state = p, left[p]
        single = any(k in state for k in ("_door[", "_bed[", "chest[", "{"))
        x2, z2 = x, z
        while not single and left.get((x2 + 1, y, z)) == state and x2 - x < 30:
            x2 += 1
        while not single and all(left.get((a, y, z2 + 1)) == state for a in range(x, x2 + 1)) and z2 - z < 30:
            z2 += 1
        for a in range(x, x2 + 1):
            for c in range(z, z2 + 1):
                del left[a, y, c]
        block = state.removeprefix("minecraft:")
        out.append(f"setblock {x} {y} {z} {block}" if (x, z) == (x2, z2) else f"fill {x} {y} {z} {x2} {y} {z2} {block}")
    return out


def write(land, lifts):
    """lifts: (x, z) of each. What lies deep under one goes into a single file: built in parts, lava would run in between."""
    FUNCTIONS.mkdir(parents=True, exist_ok=True)
    for old in (*FUNCTIONS.glob("build_*.mcfunction"), *FUNCTIONS.glob("crops_*.mcfunction")):
        old.unlink()
    changed = {}
    for p, state in land.new.items():
        name, props = land.world.block(*p)
        if state == AIR and name in survey.AIR or state == name and not props:
            continue
        x, z = min(lifts, key=lambda c: abs(c[0] - p[0]) + abs(c[1] - p[2])) if p[1] < 40 else (p[0], p[2])
        changed.setdefault((x // 48, z // 48), {})[p] = state
    total, files, grown = 0, [], {block for block, _ in CROPS.values()}
    for n, (tile, blocks) in enumerate(sorted(changed.items()), 1):
        # crops need light, which only settles after the ground has been cleared: they go in on a second round
        crops = {p: s for p, s in blocks.items() if s.split("[")[0] in grown}
        if crops:
            (FUNCTIONS / f"crops_{n}.mcfunction").write_text("\n".join(commands(crops, lambda p: (p[1], p[2], p[0]))) + "\n",
                                                             encoding="utf-8", newline="\n")
        blocks = {p: s for p, s in blocks.items() if p not in crops}
        # clear from the top down, so nothing hangs in the air and drops; then build up; then what needs a block to hold on to
        gone = {p: s for p, s in blocks.items() if s == AIR}
        late = {p: s for p, s in blocks.items() if any(k in s for k in LATE)}
        rest = {p: s for p, s in blocks.items() if p not in gone and p not in late}
        lines = commands(gone, lambda p: (-p[1], p[2], p[0])) + commands(rest, lambda p: (p[1], p[2], p[0])) + \
            commands(late, lambda p: (p[1], p[2], p[0]))
        (FUNCTIONS / f"build_{n}.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        total += len(lines)
        files.append(n)
    print(f"{sum(map(len, changed.values()))} blocks, {total} commands, {len(files)} files")
    return len(files)


def main():
    survey.WORLD = Path(sys.argv[1])
    world, jar = survey.World(), zipfile.ZipFile(sys.argv[2])
    plan = json.loads((HERE / "town_plan.json").read_text(encoding="utf-8"))
    roster = json.loads((PACK / "kubejs/data/fotf/reece/roster.json").read_text(encoding="utf-8"))
    # Gil and Halloway move onto the docks once those are built (crew.py); in WORLD_FOLDER they still stand on the shore
    stood = {**roster["fq_npc_positions"], "gil": [3408, 63, -4056], "halloway": [3417, 63, -4068]}
    town = Town(world, jar, plan, list(stood.values()))
    land = town.land

    town.plan_streets()
    print("street blocks", len(town.streets), "old ones kept", len(town.old), "steps over one block", town.steep()[:8])
    town.pave()
    homes = 0
    for p in plan["places"]:
        kind, name = p["kind"], p["name"]
        size = tuple(p["box"][2:])
        if kind in ("house", "home") and name != "Cook's bakery" or name == "Fisher's house":
            kinds = HOUSES.get(size) or HOUSES[size[::-1]]
            homes += 1
            site = town.building(p, "house/" + kinds[homes % len(kinds)], homes % 3)
            site["homes"] = town.beds(site)
        elif name == "Cook's bakery":
            town.building(p, "jobsite/bakery", 1, town.fill_kitchen)
        elif kind == "store":
            town.building(p, "jobsite/warehouse", 1, town.fill_store)
        elif kind == "shop":
            town.building(p, "jobsite/" + SHOPS[name], len(name) % 3)
        elif name == "Stonemason":
            town.building(p, "jobsite/mason", 1)
        elif name == "Statue":
            town.building(p, "deco/goddess_statue", 2)
        elif name == "Picnic lawn":
            town.building(p, "deco/picnic_mat", 2)
        elif kind == "deco":
            town.building(p, "deco/fountain" if name == "Fountain" else "deco/well", 2)
        elif kind == "stall":
            town.stall(p, *STALLS[name])
    for p in plan["places"]:
        if p["kind"] == "field":
            town.field(p)
    for p in plan["places"]:
        if p["kind"] == "past":
            town.pasture(p)
        elif p["kind"] == "wood":
            x, z, w, d = p["box"]
            hs = [land.ground(a, c) for a in range(x, x + w) for c in range(z, z + d)]
            town.sites.append({"name": p["name"], "kind": "wood", "box": p["box"],
                               "area": {"pos": [x + w - 1, min(hs), z], "size": [w, max(hs) - min(hs) + 12, d]}})
    for name, corners, corner, facing, y, *deep in MINES:
        cells = line(corners)
        town.tunnels += cells
        near = min(town.streets, key=lambda c: abs(c[0] - cells[0][0]) + abs(c[1] - cells[0][1]))
        start = town.streets[near] if name not in ("Mine 2", "Mine 4") else y - 1
        town.mine(name, cells, start, corner, facing, y, *deep)
        if name == "Mine 5":
            town.yard(name, 3552, y, -4247)
    town.grow()
    town.fishing_dock()
    town.boat_landing()
    FUNCTIONS.mkdir(parents=True, exist_ok=True)
    boats = [f'summon boat {x}.5 63 {z}.5 {{Rotation:[{turned}f,0f],Type:"{wood}",Tags:["reece_town"]}}' for x, z, turned, wood in town.boats]
    (FUNCTIONS / "boats.mcfunction").write_text("\n".join(boats) + "\n", encoding="utf-8", newline="\n")

    lamps = town.lamps()
    print("rails added to pastures", {tuple(s["box"]): town.secure(s) for s in town.sites if s["kind"] == "pasture"})
    land.tidy()
    count = write(land, [s["lift"]["top"][::2] for s in town.sites if "lift" in s])
    street = {f"{x},{z}": h for (x, z), h in town.streets.items()}
    SITES.write_text(json.dumps({"files": count, "sites": town.sites, "middle": plan["streets"],
                                 "street": street}, separators=(",", ":")).replace('{"name"', '\n{"name"') + "\n", encoding="utf-8", newline="\n")
    print("lamps", lamps, "trees that touch something built, only trimmed", land.kept_wood, "left alone", land.refused)
    for s in town.sites:
        if s["kind"] == "mine":
            print(s["name"], len(s["rooms"]), "rooms", s.get("lift", ""), {k: s[k] for k in ("wet", "holes", "end", "frames")})
        elif s.get("template") and (s["steps"] is None or "homes" in s and not s["homes"]):
            print("!!", s["name"], s["template"], "steps", s["steps"], "homes", s.get("homes", [])[:1])


if __name__ == "__main__":
    main()
