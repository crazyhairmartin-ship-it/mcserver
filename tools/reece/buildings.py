"""Draws Reece's new town buildings in the style of its own houses and writes them to roster.json's `build` list.

    python tools/reece/buildings.py            rewrite the `build` list (then restart, or /reload on the test server)
    python tools/reece/buildings.py commands NAME   print one building's commands

A Reece house: speckled stone brick base, oak log corners, pink or white terracotta walls, a brick stair roof with
spruce stair trim and a spruce slab ridge, and lanterns. Storage chests, crop field 1 and the animals are kept as they were.
"""
import json
import sys
from pathlib import Path

ROSTER = Path(__file__).resolve().parents[2] / "kubejs/data/fotf/reece/roster.json"
# placed after everything else because they need a block to hold on to
LATE = ("lantern", "_banner", "_door", "_bed", "carpet", "potted_", "lily_of_the_valley", "allium", "poppy", "trapdoor")


class Build:
    def __init__(self, name, check, clear=()):
        self.name, self.check, self.clear, self.blocks, self.extra = name, check, clear, {}, []

    def set(self, x, y, z, block):
        self.blocks[x, y, z] = block

    def box(self, x1, y1, z1, x2, y2, z2, block):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.set(x, y, z, block(x, y, z) if callable(block) else block)

    def ring(self, x1, z1, x2, z2, y1, y2, block):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    self.box(x, y1, z, x, y2, z, block)

    def commands(self):
        out = [f"fill {' '.join(map(str, c))} air" for c in self.clear]
        for late in (False, True):
            cells = {p: b for p, b in self.blocks.items() if any(k in b for k in LATE) == late}
            for p in sorted(cells, key=lambda p: (p[1], p[2], p[0])):
                if p not in cells:
                    continue
                (x, y, z), block = p, cells[p]
                x2 = x
                pair = "_door[" in block or "_bed[" in block or "chest[" in block
                while not pair and cells.get((x2 + 1, y, z)) == block:
                    x2 += 1
                z2 = z
                while not pair and all(cells.get((a, y, z2 + 1)) == block for a in range(x, x2 + 1)):
                    z2 += 1
                for a in range(x, x2 + 1):
                    for c in range(z, z2 + 1):
                        del cells[a, y, c]
                one = (x, z) == (x2, z2)
                out.append(f"setblock {x} {y} {z} {block}" if one else f"fill {x} {y} {z} {x2} {y} {z2} {block}")
        return out + self.extra

    def entry(self):
        return {"name": self.name, "check": self.check, "commands": self.commands()}


def stone(x, y, z):
    n = (x * 73856093 ^ y * 19349663 ^ z * 83492791) >> 3 & 7
    return "cracked_stone_bricks" if n in (0, 5) else "mossy_stone_bricks" if n in (2, 7) else "stone_bricks"


def gable_roof(b, x1, z1, x2, z2, y, wall, north=1, south=1, solid=False):
    """Ridge along z over walls x1..x2, z1..z2; eaves at height y, one block outside the walls."""
    mid, steps = (x1 + x2) // 2, (x2 - x1) // 2 + 1
    low, high = z1 - north, z2 + south
    for z in range(low, high + 1):
        edge = z < z1 or z > z2
        for i in range(steps):
            left, right, h = x1 - 1 + i, x2 + 1 - i, y + i
            kind = "spruce" if edge or i == 0 else "brick"
            b.set(left, h, z, f"{kind}_stairs[facing=east]")
            b.set(right, h, z, f"{kind}_stairs[facing=west]")
            if i == steps - 1:
                b.set(mid, h, z, "spruce_planks")
                b.set(mid, h + 1, z, "spruce_slab")
            elif edge:
                b.set(left + 1, h, z, "spruce_stairs[facing=west,half=top]")
                b.set(right - 1, h, z, "spruce_stairs[facing=east,half=top]")
            if i and (solid or z in (z1, z2)):
                for x in range(left + 1, right):
                    if i < steps - 1 or x != mid:
                        b.set(x, h, z, wall)
    return y + steps


def beams(b, x1, z1, x2, z2, y):
    b.box(x1, y, z1, x1, y, z2, "oak_log[axis=z]")
    b.box(x2, y, z1, x2, y, z2, "oak_log[axis=z]")
    b.box(x1, y, z1, x2, y, z1, "oak_log[axis=x]")
    b.box(x1, y, z2, x2, y, z2, "oak_log[axis=x]")


def posts(b, x1, z1, x2, z2, y1, y2):
    for x in (x1, x2):
        for z in (z1, z2):
            b.box(x, y1, z, x, y2, z, "oak_log")


def market():
    # chests stand along z -4142 with the back wall behind them, so their lids have room
    x1, z1, x2, z2 = 3367, -4143, 3371, -4138
    b = Build("market stall", [3369, 70, -4138, "minecraft:oak_log"], [(3366, 67, -4144, 3372, 75, -4137)])
    b.ring(x1, z1, x2, z2, 64, 66, stone)
    b.box(x1 + 1, 66, z1 + 1, x2 - 1, 66, z2 - 1, "spruce_planks")
    b.box(x1, 67, z1, x2, 69, z1, "pink_terracotta")
    b.box(3369, 68, z1, 3369, 69, z1, "glass_pane")
    posts(b, x1, z1, x2, z2, 67, 69)
    beams(b, x1, z1, x2, z2, 70)
    gable_roof(b, x1, z1, x2, z2, 70, "pink_terracotta")
    b.box(x1 + 1, 70, -4140, x2 - 1, 70, -4140, "oak_log[axis=x]")
    b.set(3369, 69, -4140, "lantern[hanging=true]")
    # counters down both sides, cloth in the town's colours, goods between them
    for x, inward in ((x1, 1), (x2, -1)):
        b.box(x, 67, -4141, x, 67, -4139, "spruce_slab[type=top]")
        b.set(x, 68, -4140, "potted_allium" if inward == 1 else "potted_lily_of_the_valley")
        b.set(x, 68, -4141, "pink_carpet")
        b.set(x, 68, -4139, "white_carpet")
    b.set(3368, 67, z2, "hay_block")
    b.set(3370, 67, z2, "pumpkin")
    for x in (x1, x2):
        b.set(x, 69, z2 + 1, "pink_wall_banner[facing=south]")
    b.set(3368, 67, -4142, "chest[facing=south,type=right]")
    b.set(3369, 67, -4142, "chest[facing=south,type=left]")
    b.set(3370, 67, -4142, "chest[facing=south]")
    return b


def hiring_hall():
    x1, z1, x2, z2 = 3372, -4136, 3378, -4130
    b = Build("hiring hall", [3375, 70, -4133, "minecraft:oak_log"], [(3371, 67, -4136, 3379, 76, -4129)])
    b.ring(x1, z1, x2, z2, 62, 66, stone)
    b.box(x1 + 1, 66, z1 + 1, x2 - 1, 66, z2 - 1, "spruce_planks")
    b.box(3374, 66, -4134, 3376, 66, -4132, "pink_terracotta")
    posts(b, x1, z1, x2, z2, 67, 69)
    b.box(x1 + 1, 67, z1, x2 - 1, 67, z1, "oak_fence")
    b.box(x2, 67, z1 + 1, x2, 67, z2 - 1, "oak_fence")
    beams(b, x1, z1, x2, z2, 70)
    b.box(x1 + 1, 70, -4133, x2 - 1, 70, -4133, "oak_log[axis=x]")
    gable_roof(b, x1, z1, x2, z2, 70, "white_terracotta", north=0)
    b.set(3375, 71, z2, "glass_pane")
    for x in (3373, 3375, 3377):
        b.set(x, 69, -4133, "lantern[hanging=true]")
    for x in (x1, x2):
        b.set(x, 69, z2 + 1, "pink_wall_banner[facing=south]")
    b.box(3374, 65, z2 + 1, 3376, 65, z2 + 1, stone)
    b.box(3374, 66, z2 + 1, 3376, 66, z2 + 1, "stone_brick_stairs[facing=north]")
    return b


def kitchen():
    x1, z1, x2, z2 = 3381, -4131, 3385, -4126
    b = Build("kitchen", [3383, 68, -4126, "minecraft:oak_log"], [(3380, 65, -4133, 3386, 75, -4125)])
    b.ring(x1, z1, x2, z2, 61, 64, stone)
    b.box(x1 + 1, 64, z1 + 1, x2 - 1, 64, z2 - 1, "spruce_planks")
    b.box(x1, 65, z1, x2, 67, z1, "bricks")
    for x in (x1, x2):
        b.box(x, 65, z1 + 1, x, 65, z2 - 1, "white_terracotta")
        b.box(x, 66, -4129, x, 67, -4128, "glass_pane")
        b.box(x, 66, -4130, x, 67, -4130, "white_terracotta")
        b.box(x, 66, -4127, x, 67, -4127, "white_terracotta")
    posts(b, x1, z1, x2, z2, 65, 67)
    beams(b, x1, z1, x2, z2, 68)
    gable_roof(b, x1, z1, x2, z2, 68, "white_terracotta")
    b.box(3383, 61, -4132, 3383, 72, -4132, "bricks")
    b.set(3383, 73, -4132, "campfire")
    for x, z in ((3382, -4132), (3384, -4132), (3383, -4133), (3383, -4131)):
        b.set(x, 73, z, "spruce_slab")
        b.set(x, 72, z, "bricks")
    b.box(x1 + 1, 68, -4128, x2 - 1, 68, -4128, "oak_log[axis=x]")
    b.set(3383, 67, -4128, "lantern[hanging=true]")
    b.set(3382, 65, -4127, "hay_block")
    b.box(3382, 63, z2 + 1, 3384, 63, z2 + 1, stone)
    b.box(3382, 64, z2 + 1, 3384, 64, z2 + 1, "stone_brick_stairs[facing=north]")
    b.set(3382, 65, -4130, "smoker[facing=south]")
    b.set(3383, 65, -4130, "furnace[facing=south]")
    b.set(3384, 65, -4130, "chest[facing=south]")
    return b


def farmhouse():
    x1, z1, x2, z2 = 3378, -4154, 3382, -4150
    b = Build("home of animal_farmer", [3380, 71, -4152, "minecraft:white_terracotta"],
              [(3377, 67, -4156, 3383, 78, -4148)])
    b.box(x1, 65, z1, x2, 66, z2, stone)
    b.box(x1 + 1, 66, z1 + 1, x2 - 1, 66, z2 - 1, "spruce_planks")
    b.ring(x1, z1, x2, z2, 67, 71, "white_terracotta")
    b.box(x1 + 1, 71, z1 + 1, x2 - 1, 71, z2 - 1, "white_terracotta")
    posts(b, x1, z1, x2, z2, 67, 71)
    for x in (x1, x2):
        b.box(x, 68, -4152, x, 69, -4152, "glass_pane")
    gable_roof(b, x1, z1, x2, z2, 71, "white_terracotta", solid=True)
    b.box(3380, 66, z1 - 1, 3380, 75, z1 - 1, "bricks")
    b.set(3380, 76, z1 - 1, "campfire")
    for x, z in ((3379, z1 - 1), (3381, z1 - 1), (3380, z1 - 2), (3380, z1)):
        b.set(x, 76, z, "spruce_slab")
        b.set(x, 75, z, "bricks")
    b.set(3380, 67, z2, "oak_door[half=lower,facing=north]")
    b.set(3380, 68, z2, "oak_door[half=upper,facing=north]")
    b.set(3379, 67, -4153, "pink_bed[part=head,facing=north]")
    b.set(3379, 67, -4152, "pink_bed[part=foot,facing=north]")
    b.set(3381, 67, -4153, "chest[facing=south]")
    b.set(3380, 70, -4152, "lantern[hanging=true]")
    b.box(x1, 66, z2 + 1, x2, 66, z2 + 1, "grass_block")
    b.set(3380, 66, z2 + 1, "dirt_path")
    for x, flower in ((3378, "allium"), (3379, "lily_of_the_valley"), (3381, "lily_of_the_valley"), (3382, "allium")):
        b.set(x, 67, z2 + 1, flower)
    return b


def pen(old, x1, z1, x2, z2, y, gate_x):
    """The old pen (grass, fence, gate, animals) plus lantern posts and an open feeding shelter in the north-east corner."""
    b = Build(old["name"], old["check"])
    keep = old["commands"]
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2), (gate_x - 1, z2), (gate_x + 1, z2)):
        b.box(x, y, z, x, y + 1, z, "oak_log")
        b.set(x, y + 2, z, "lantern")
    sx, sz = x2 - 4, z1 + 1
    for x in (sx, x2 - 1):
        b.box(x, y, sz + 2, x, y + 1, sz + 2, "oak_fence")
        b.box(x, y, sz, x, y + 1, sz, "oak_log")
    b.box(sx - 1, y + 2, sz + 3, x2 - 1, y + 2, sz + 3, "spruce_stairs[facing=north]")
    b.box(sx - 1, y + 2, sz + 2, x2 - 1, y + 2, sz + 2, "spruce_planks")
    b.box(sx - 1, y + 3, sz + 1, x2 - 1, y + 3, sz + 2, "brick_stairs[facing=north]")
    b.box(sx - 1, y + 3, sz + 1, x2 - 1, y + 3, sz + 1, "brick_slab")
    b.box(sx - 1, y + 3, sz, x2 - 1, y + 3, sz, "brick_slab")
    b.box(sx + 1, y, sz, x2 - 2, y, sz, "hay_block")
    blocks = b.commands()
    first_summon = next(i for i, c in enumerate(keep) if c.startswith("summon"))
    return {"name": old["name"], "check": old["check"], "commands": keep[:first_summon] + blocks + keep[first_summon:]}


def lamp(b, x, y, z):
    """The town's street lamp; y is the first block above the ground."""
    b.set(x, y - 1, z, "mossy_stone_bricks")
    b.set(x, y, z, "stone_brick_wall")
    b.box(x, y + 1, z, x, y + 3, z, "oak_fence")
    b.set(x, y + 4, z, "spruce_trapdoor[facing=east]")
    for dx, dz, facing in ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")):
        b.set(x + dx, y + 3, z + dz, "oak_fence")
        b.set(x + dx, y + 2, z + dz, "lantern[hanging=true]")
        b.set(x + dx, y + 4, z + dz, f"spruce_trapdoor[facing={facing}]")


def field_trim():
    b = Build("crop field 1 trim", [3411, 65, -4143, "minecraft:hay_block"], [(3410, 64, -4143, 3412, 66, -4143)])
    for x in (3406, 3416):
        for z in (-4142, -4132):
            b.box(x, 64 if z == -4142 or x == 3416 else 63, z, x, 65, z, "oak_log")
            b.set(x, 66, z, "lantern")
    b.set(3411, 63, -4143, "grass_block")
    b.set(3411, 64, -4143, "oak_fence")
    b.set(3411, 65, -4143, "hay_block")
    b.set(3411, 66, -4143, "carved_pumpkin[facing=south]")
    b.set(3410, 65, -4143, "oak_fence")
    b.set(3412, 65, -4143, "oak_fence")
    return b


def lamps(spots):
    b = Build("street lamps", [spots[0][0], spots[0][1], spots[0][2], "minecraft:stone_brick_wall"])
    for x, y, z in spots:
        lamp(b, x, y, z)
    return b


def main():
    roster = json.loads(ROSTER.read_text(encoding="utf-8"))
    old = {s["name"]: s for s in roster["build"]}
    builds = [old["crop field 1"], field_trim().entry(), farmhouse().entry(), old["storage chests"], kitchen().entry(),
              market().entry(), hiring_hall().entry(),
              pen(PENS["sheep pen"], 3383, -4162, 3394, -4151, 67, 3388),
              pen(PENS["chicken pen"], 3391, -4173, 3400, -4164, 68, 3396),
              pen(PENS["cow pen"], 3406, -4164, 3415, -4155, 67, 3411),
              lamps(LAMPS).entry()]
    # groundwork.py owns these two; trees go first so nothing is built into one
    builds = [old[n] for n in ("trees",) if n in old] + builds + [old[n] for n in ("paths",) if n in old]
    if sys.argv[1:2] == ["commands"]:
        print("\n".join(next(s for s in builds if s["name"] == sys.argv[2])["commands"]))
        return
    roster["build"] = builds
    ROSTER.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(sum(len(s["commands"]) for s in builds), "commands in", len(builds), "builds")


def plain_pen(name, x1, z1, x2, z2, y, gate_x, animal, spots):
    return {"name": name, "check": [x1, y, z2, "minecraft:oak_log"], "commands": [
        f"fill {x1} {y} {z1} {x2} {y + 7} {z2} air",
        f"fill {x1} {y - 1} {z1} {x2} {y - 1} {z2} grass_block",
        f"fill {x1} {y} {z1} {x2} {y} {z1} oak_fence", f"fill {x1} {y} {z2} {x2} {y} {z2} oak_fence",
        f"fill {x1} {y} {z1} {x1} {y} {z2} oak_fence", f"fill {x2} {y} {z1} {x2} {y} {z2} oak_fence",
        f"setblock {gate_x} {y} {z2} oak_fence_gate[facing=south]",
        *(f"summon minecraft:{animal} {x}.5 {y} {z}.5 {{PersistenceRequired:1b}}" for x, z in spots)]}


# the ground each stands on was measured on the world copy
PENS = {
    "sheep pen": plain_pen("sheep pen", 3383, -4162, 3394, -4151, 67, 3388, "sheep",
                           ((3386, -4157), (3388, -4156), (3387, -4154), (3386, -4159))),
    "chicken pen": plain_pen("chicken pen", 3391, -4173, 3400, -4164, 68, 3396, "chicken",
                             ((3394, -4168), (3396, -4167), (3393, -4169), (3395, -4166))),
    "cow pen": plain_pen("cow pen", 3406, -4164, 3415, -4155, 67, 3411, "cow",
                         ((3409, -4159), (3411, -4158), (3408, -4160), (3410, -4157))),
}
LAMPS = [[3374, 67, -4146], [3385, 67, -4148], [3378, 64, -4125], [3392, 64, -4126]]

if __name__ == "__main__":
    main()
