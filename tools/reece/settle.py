"""Puts the homes of homes.py on their plots in Reece, in place of the small houses that stand there.

    plan(world, name) -> Plan: every block that changes, worked out from the saved world. Nothing is changed by it.
    python tools/reece/settle.py <world> name [name ..]     what each would do, and what would be in its way

Built on the live world on 2026-12-31 (build_homes.py), with greens.py for the plots left empty. Who sleeps where after that is in roster.json (workers) and
reece_families.js (families); crew.py still knows only the cottages, so running it again would send the workers back to those.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import homes
import lettering  # noqa: E402
import shops  # noqa: E402
import survey  # noqa: E402
from homes import PATH, STONE  # noqa: E402
from draft import DIRS  # noqa: E402
from town import is_plant, is_wood, natural, noise, short, soft  # noqa: E402

STREET = ("dirt_path", "cobblestone", "mossy_cobblestone", "gravel")
AIR = "minecraft:air"
# at: the north west corner; front: the side of the street; old: what makes room (x, z, width, depth, eaves and all), floor: y of the street before the door


def farm_front(d):
    """the street is as high as the veranda: a level way to it, no steps; the last row would lie in the street"""
    for x in range(d.size[0]):
        d.blocks.pop((x, 0, 11), None)
    d.fill(4, 1, 10, 6, 1, 10, PATH)


def north_front(d):
    """the street is as high as the floor: a level way to the lower door and to the foot of the outer stair"""
    d.fill(2, 1, 10, 3, 1, 10, PATH), d.put(9, 1, 9, STONE), d.fill(8, 1, 10, 9, 1, 10, PATH)


def lake_front(d):
    """its front row is the edge of Lake Street: only the doorstep stands there"""
    for x in range(d.size[0]):
        for y in (0, 1):
            if (x, y) != (4, 1):
                d.blocks.pop((x, y, 10), None)


# at: the north west corner; front: the side of the street; ground: y of the ground before the door; old: what makes room (x, z, width, depth, eaves and
# all); start: where people come from, as cells of the drawing: a path is laid from there to the street; also: more blocks, in the world
PLOTS = {
    "oldlane": dict(at=(3330, -4108), front="north", ground=66, old=[(3329, -4108, 11, 10), (3339, -4107, 10, 9)], start=[(6, 9), (11, 9)], signs=[((7, 3, 8), 3, "Old Lane"), ((10, 3, 8), 1, "Old Lane")]),
    "lodge": dict(at=(3273, -4131), front="east", ground=70, old=[(3273, -4129, 9, 9)], start=[(8, 11)], signs=[((9, 3, 8), 1, "West Road")]),
    "shepherds": dict(at=(3553, -4188), front="north", ground=71, old=[(3555, -4186, 9, 9)], start=[(7, 8)], signs=[((8, 3, 7), 1, "East Road")]),
    "farmhouse": dict(at=(3561, -4166), front="east", ground=75, old=[(3563, -4164, 9, 9)], tweak=farm_front, also={(3572, 76, z): PATH(3572, 76, z) for z in (-4162, -4161, -4160)} | {(3572, 76, -4159): "minecraft:air"}, signs=[((5, 4, 8), 1, "Furrow Road")]),
    "osric": dict(at=(3390, -4213), front="south", ground=70, old=[(3392, -4208, 9, 9)], start=[(8, 15)], signs=[((7, 3, 9), 2, "Guild Street")]),
    "moss": dict(at=(3508, -4136), front="south", ground=69, old=[(3512, -4134, 9, 9)], start=[(7, 11)], signs=[((8, 3, 8), 2, "Well Lane")]),
    "northstreet": dict(at=(3406, -4180), front="west", ground=66, old=[(3407, -4177, 8, 7)], tweak=north_front, signs=[((2, 3, 8), 2, "North Street"), ((3, 7, 8), 4, "North Street")]),
    "highstreet": dict(at=(3465, -4164), front="north", ground=67, old=[(3466, -4163, 9, 7)], start=[(6, 9), (11, 9)], signs=[((7, 3, 8), 3, "High Street"), ((10, 3, 8), 1, "High Street")]),
    "marsh": dict(at=(3418, -4100), front="west", ground=62, old=[(3419, -4098, 9, 9)], tweak=lake_front, signs=[((3, 3, 10), 2, "Lake Street")]),
    "morcar": dict(at=(3442, -4136), front="north", ground=63, old=[(3443, -4134, 7, 8)], start=[(5, 10)], signs=[((4, 3, 9), 5, "Carter Street")]),
    "icecream": dict(at=(3382, -4067), front="north", ground=62, old=[(3383, -4067, 7, 7)], signs=[((6, 2, 8), 5, "Shore Street")], names=[((5, 4, 8), "The Merry Churn", "pixelify")]),
    "wineshop": dict(at=(3423, -4162), front="south", ground=66, old=[(3426, -4161, 9, 7)], signs=[((5, 3, 8), 2, "Merchant Row")], names=[((6, 5, 8), "The Crooked Cork", "jacquard")]),
    "teahouse": dict(at=(3381, -4124), front="south", ground=63, old=[(3381, -4125, 7, 8)], signs=[((3, 3, 6), 2, "School Lane")], names=[((4, 5, 6), "The Singing Kettle", "pixelify")]),
    "cheesery": dict(at=(3462, -4149), front="north", ground=66, old=[(3463, -4149, 9, 7)], signs=[((4, 3, 7), 5, "Merchant Row")], names=[((5, 5, 7), "The Ripe Wheel", "silkscreen")]),
    "flowershop": dict(at=(3478, -4132), front="west", ground=65, old=[(3478, -4131, 7, 7)], signs=[((3, 2, 8), 2, "Copperpot Lane")], names=[((4, 4, 8), "Petal & Thorn", "pixelify")]),
    "bookshop": dict(at=(3351, -4119), front="south", ground=66, old=[(3351, -4119, 9, 9)], signs=[((3, 3, 8), 4, "Old Lane")], names=[((4, 5, 8), "The Turned Leaf", "jacquard")]),
    "petshop": dict(at=(3358, -4105), front="east", ground=63, old=[(3360, -4105, 7, 9)], signs=[((1, 2, 8), 3, "Castle Street")], names=[((3, 4, 8), "Paw & Whisker", "pixelify")]),
}
# what was put right after Dylan had walked round them (2026-12-31): glass at the sides of the bays, no shelves or chimneys behind windows, landings before doors
TOUCHUPS = {n: {(x, y, z): b for x, y, z, b in v} for n, v in json.loads((HERE / "home_touchups.json").read_text()).items()}
LATE = re.compile(r"lantern|torch|carpet|_door|bed\[|candle|chain|flower_box|shutter|potted|tulip|allium|poppy|daisy|bluet|cornflower|fern\b|rose|campfire|banister|"
                  r"cooking_pot|skillet|ladder|lily|frame|sconce|azalea|_sign|sink|chimney|pressure|button|vine|grass\b|sapling|moss_carpet|petals|branch")


def number_sign(number, street):
    """as lettering.py writes them: the number large, the street under it, black on plain canvas"""
    return "{is_waxed:1b,front_text:{color:\"black\",has_glowing_text:0b,messages:" + lettering.number(str(number), street) + "}}"


def around(p, n):
    return [(p[0] + i, p[1] + j, p[2] + k) for i in range(-n, n + 1) for j in range(-n, n + 1) for k in range(-n, n + 1) if i or j or k]


class Plan:
    def __init__(self, world, name):
        self.world, self.name, self.put, self.warn, self.laid = world, name, {}, [], False
        p = PLOTS[name]
        home = {**homes.HOMES, **shops.SHOPS}[name]().bare()
        if "tweak" in p:
            p["tweak"](home)
        self.r = next(r for r in range(4) if home.turned(r)[3] == p["front"])
        (self.w, self.d), blocks, _, _ = home.turned(self.r)
        self.held, (self.x, self.z), self.y = home.held, p["at"], p["ground"]
        self.h = home.size[1]
        W, D = home.size[0], home.size[2]
        self.cell = lambda x, z: [(x, z), (D - 1 - z, x), (W - 1 - x, D - 1 - z), (z, W - 1 - x)][self.r]
        self.stands = {(self.x + a, self.z + c) for (a, y, c), s in blocks.items() if y < 2 and not s.endswith(":air")}  # the rest only hangs over
        self.new = {(self.x + a, self.z + c) for a in range(self.w) for c in range(self.d)}
        self.old = {(x + a, z + c) for x, z, w, d in p["old"] for a in range(w) for c in range(d)}
        self.clear_old()
        self.fell()
        self.lay(blocks)
        self.laid = True
        for at, state in [*p.get("also", {}).items(), *TOUCHUPS.get(name, {}).items()]:
            self.put[at] = state if ":" in state else "minecraft:" + state
        for (a, b, c), number, street in p.get("signs", ()):
            a, c = self.cell(a, c)
            at = (self.x + a, self.y + b, self.z + c)
            i, k = DIRS[p["front"]]
            if soft(self.name_at(at[0] - i, at[1], at[2] - k)) or self.name_at(*at) != AIR:
                self.warn.append((at, "no room for the number"))
            self.put[at] = f"farmersdelight:canvas_wall_sign[facing={p['front']}]" + number_sign(number, street)
        for (a, b, c), text, face in p.get("names", ()):  # what a shop is called, on a board under the eaves over its door
            a, c = self.cell(a, c)
            says = f"{{color:\"black\",has_glowing_text:0b,messages:{lettering.messages(text, 'hanging', face)}}}"
            self.put[self.x + a, self.y + b, self.z + c] = f"farmersdelight:hanging_canvas_sign[attached=false,rotation={4 * ['south', 'west', 'north', 'east'].index(p['front'])}]{{is_waxed:1b,front_text:{says},back_text:{says}}}"
        self.paths = [self.path(*cell) for cell in p.get("start", ())]

    def was(self, x, y, z):
        name, props = self.world.block(x, y, z)
        return name + ("[" + ",".join(f"{k}={v}" for k, v in sorted(props.items())) + "]" if props else "")

    def name_at(self, x, y, z):
        return self.put[x, y, z].split("[")[0].split("{")[0] if (x, y, z) in self.put else self.world.name(x, y, z)

    def surface(self, x, z):
        """y of the top ground block: no plants, no trees"""
        if self.laid and (x, z) in self.new and (x, z) not in self.stands:
            return next(y for y in range(self.y + 3, self.y - 20, -1) if not soft(self.name_at(x, y, z)) and not is_wood(self.name_at(x, y, z)))  # under the eaves
        y = self.y + 30
        while soft(self.name_at(x, y, z)) or is_wood(self.name_at(x, y, z)):
            y -= 1
        return y

    def turf(self, x, z):
        """what the ground is like round here"""
        kinds = [short(self.world.name(x + i, y, z + k)) for i in range(-6, 7) for k in range(-6, 7) if (x + i, z + k) not in self.old | self.new
                 for y in range(self.y - 3, self.y + 4) if short(self.world.name(x + i, y, z + k)) in ("grass_block", "podzol")]
        near = kinds.count("podzol") / max(len(kinds), 1)
        return "minecraft:podzol" if noise(x // 2, 0, z // 2, 9) < near else "minecraft:grass_block"

    def clear_old(self):
        """the houses that go: all that was built there, down to the ground. Leaves of the trees round about stay"""
        for x, z in self.old:
            for y in range(self.y + 1, self.y + 26):
                n = self.world.name(x, y, z)
                if n != AIR and "leaves" not in n and "branch" not in n and "small_oak_log" not in n:
                    self.put[x, y, z] = AIR
            if short(self.world.name(x, self.y, z)) not in STREET:
                y = self.y
                while self.world.name(x, y, z) == AIR or not natural(self.world.name(x, y, z)) or soft(self.world.name(x, y, z)):
                    self.put[x, y, z] = "minecraft:dirt"
                    y -= 1
                    if y < self.y - 8:
                        break
                self.put[x, self.y, z] = self.turf(x, z)

    def fell(self):
        """trees that stand in the new house go as a whole, with the leaves no other tree holds up"""
        wood = lambda p: is_wood(self.world.name(*p)) and self.put.get(p) != AIR
        self.felled, gone = [], set()
        for seed in [(x, y, z) for x, z in sorted(self.stands) for y in range(self.y, self.y + 12) if wood((x, y, z))]:
            if seed in gone:
                continue
            tree, todo = {seed}, [seed]
            while todo:
                x, y, z = todo.pop()
                for q in around((x, y, z), 1):
                    if q not in tree and wood(q):
                        tree.add(q)
                        todo.append(q)
            if max(p[1] for p in tree) > self.y + 6 and (min(tree, key=lambda p: p[1])[0], min(tree, key=lambda p: p[1])[2]) not in self.new:
                self.put[seed] = AIR  # its trunk stands beside the house: only that branch goes
                continue
            if len(tree) > 160 or any(not natural(self.name_at(*q)) for p in tree for q in around(p, 1)):
                self.warn.append((seed, "timber of something built"))
                continue
            gone |= tree
            foot = min(tree, key=lambda p: p[1])
            self.felled.append((foot, short(self.world.name(*foot)), len(tree)))
        for p in gone:
            self.put[p] = AIR
        for q in {q for p in gone for q in around(p, 3) if "leaves" in self.world.name(*q)}:
            if not any(is_wood(self.name_at(*o)) for o in around(q, 3)):
                self.put[q] = AIR

    def lay(self, blocks):
        for x, z in sorted(self.new):
            a, c = x - self.x, z - self.z
            top = self.surface(x, z)
            stands = (x, z) in self.stands
            mine = {self.y + y for y in range(self.h) if (a, y, c) in blocks}
            built = [y for y in range(self.y + 1, self.y + self.h) if not natural(self.world.name(x, y, z)) and (stands or y in mine)]
            if built and (x, z) not in self.old:
                self.warn.append(((x, built[0], z), short(self.world.name(x, built[0], z))))
            if stands and top < self.y:  # no holes under it, and stone where the foot of it shows
                rim = any((x + i, z + k) not in self.stands for i, k in DIRS.values())
                for y in range(top + 1, self.y + 1):
                    self.put[x, y, z] = "minecraft:" + STONE(x, y, z) if rim else "minecraft:dirt"
                if (a, 0, c) in blocks and short(blocks[a, 0, c]) in ("grass_block",) + STREET:
                    self.put[x, self.y, z] = self.turf(x, z)
            elif top > self.y:
                self.put[x, self.y, z] = self.turf(x, z)
            street = short(self.world.name(x, self.y, z)) in STREET and top == self.y
            for y in range(self.h):
                s = blocks.get((a, y, c))
                p = (x, self.y + y, z)
                here = self.name_at(*p)
                if y == 0:
                    if street or s is None:
                        continue
                    if short(s) == "grass_block":
                        s = self.turf(x, z)
                if s is None:
                    if (stands or natural(here) and top > self.y) and here != AIR and ("leaves" not in here or y < 4):
                        self.put[p] = AIR
                    continue
                self.put[p] = s + self.held.get((a, y, c), "")

    def path(self, x, z):
        """a way as those of the village, from that cell of the drawing to the nearest street: straight runs, a step where the ground rises"""
        a, c = self.cell(x, z)
        start = (self.x + a, self.z + c)
        if start not in self.new and self.surface(*start) < self.y and any("_stairs" in self.name_at(start[0] + i, self.y + 1, start[1] + k) for i, k in DIRS.values()):
            for y in range(self.surface(*start) + 1, self.y + 1):  # or the first step would be two high
                self.put[start[0], y, start[1]] = "minecraft:" + PATH(start[0], y, start[1])
            self.put[start[0], self.y + 1, start[1]] = AIR
        street = lambda q: short(self.world.name(q[0], self.surface(*q), q[1])) in STREET and (q not in self.new)
        best, todo = {(start, None): 0}, [(0, start, None, (start,))]
        while todo:
            todo.sort(key=lambda t: t[0])
            cost, at, way, line = todo.pop(0)
            if street(at):
                break
            if cost > 30:
                line = None
                break
            for side, (i, k) in DIRS.items():
                q = (at[0] + i, at[1] + k)
                if q in self.stands and q != start or abs(self.surface(*q) - self.surface(*at)) > 1 or not natural(self.name_at(q[0], self.surface(*q), q[1])) and not street(q):
                    continue
                if any(not soft(self.name_at(q[0], self.surface(*q) + j, q[1])) for j in (1, 2)):
                    continue
                n = cost + 1 + (way not in (None, side)) * 2
                if n < best.get((q, side), 99):
                    best[q, side] = n
                    todo.append((n, q, side, line + (q,)))
        else:
            line = None
        if line is None:
            self.warn.append((start, "no way to the street"))
            return []
        for q in line[:-1]:
            y = self.surface(*q)
            self.put[q[0], y, q[1]] = "minecraft:" + PATH(q[0], y, q[1])
            for j in (1, 2):
                if is_plant(self.name_at(q[0], y + j, q[1])) and "leaves" not in self.name_at(q[0], y + j, q[1]):
                    self.put[q[0], y + j, q[1]] = AIR
        for q, o in zip(line, line[1:]):  # a step up or down is a stair on the lower of the two
            d = self.surface(*o) - self.surface(*q)
            if d:
                low, high = (q, o) if d > 0 else (o, q)
                side = next(n for n, (i, k) in DIRS.items() if (low[0] + i, low[1] + k) == high)
                if low in line[:-1]:
                    self.put[low[0], self.surface(*low) + 1, low[1]] = f"minecraft:cobblestone_stairs[facing={side}]"
        return line

    def steps(self):
        """(before, after) in the order to do them: what hangs goes first and comes last"""
        ops = [(p, s) for p, s in self.put.items() if s.split("{")[0] != self.was(*p)]
        gone = [(p, s) for p, s in ops if s == AIR]
        gone.sort(key=lambda o: (not (LATE.search(self.world.name(*o[0]) + "[") or is_plant(self.world.name(*o[0]))), -o[0][1]))
        come = [(p, s) for p, s in ops if s != AIR]
        hangs = [(p, AIR) for p, s in come if LATE.search(self.world.name(*p) + "[") or "_door" in self.world.name(*p)]
        come.sort(key=lambda o: (bool(LATE.search(short(o[1].split("{")[0]) + "[")), o[0][1], "part=foot" in o[1] or "half=upper" in o[1]))
        return hangs + gone + come

    def things(self, what):
        return sorted(p for p, s in self.put.items() if re.search(what, s))


def main():
    survey.WORLD = Path(sys.argv[1])
    world = survey.World()
    for name in sys.argv[2:]:
        p = Plan(world, name)
        print(name, "box", p.x, p.z, p.w, p.d, "changes", len(p.steps()), "in the way", p.warn, "trees", p.felled, "\n  paths", p.paths)
        print("  doors", p.things(r"_door\[.*half=lower"), "\n  beds", p.things(r"bed\[.*part=head"), "\n  chimneys", p.things("brick_chimney"))
        edge = {}
        for x, z in p.new:
            for i, k in DIRS.values():
                q = (x + i, z + k)
                if q not in p.new:
                    edge[q] = p.surface(*q) - p.y
        print("  the ground round it, against the house:", {h: sum(v == h for v in edge.values()) for h in sorted(set(edge.values()))})


if __name__ == "__main__":
    main()
