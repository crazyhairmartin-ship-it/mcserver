"""Works out the two site-dependent builds and stores them in roster.json: "trees" (whole trees that a building cuts into)
and "paths" (dirt paths that follow the ground). Reads saved region files only; run buildings.py first.

    python -I tools/reece/groundwork.py WORLD_FOLDER     the world to measure (the live one is only read)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seams")]
import survey  # noqa: E402
from buildings import ROSTER  # noqa: E402

PATHS = [  # x, z corners; each leg is about two blocks wide
    [(3375, -4128), (3367, -4128), (3366, -4116)],
    [(3375, -4128), (3380, -4125), (3383, -4124), (3386, -4118)],
    [(3366, -4128), (3365, -4137), (3370, -4137)],
    [(3365, -4137), (3365, -4146), (3373, -4147), (3380, -4148), (3388, -4149), (3396, -4162), (3403, -4153), (3411, -4153)],
    [(3384, -4124), (3390, -4128), (3400, -4134), (3405, -4137)],
]
SOIL = {"minecraft:podzol", "minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt"}
PLANTS = ("grass", "fern", "bush", "shrub", "poppy", "dandelion", "flower", "allium", "tulip", "daisy", "carpet", "leaves",
          "lily_of_the_valley", "bluet", "clover", "sprout")


def wood(name):
    return name == "minecraft:oak_log" or name.endswith(("small_oak_log", "oak_branch"))


def runs(cells, block):
    """Merge cells into fill commands, columns first (tree trunks), then rows."""
    cells, out = set(cells), []
    for p in sorted(cells):
        if p not in cells:
            continue
        for d in ((0, 1, 0), (0, 0, 1), (1, 0, 0)):
            end = p
            while tuple(a + b for a, b in zip(end, d)) in cells:
                end = tuple(a + b for a, b in zip(end, d))
            if end != p:
                break
        q = p
        while True:
            cells.discard(q)
            if q == end:
                break
            q = tuple(a + b for a, b in zip(q, d))
        out.append(f"setblock {p[0]} {p[1]} {p[2]} {block}" if p == end else
                   f"fill {p[0]} {p[1]} {p[2]} {end[0]} {end[1]} {end[2]} {block}")
    return out


def cleared_boxes(roster):
    for s in roster["build"]:
        for c in s["commands"]:
            t = c.split()
            if s["name"] not in ("trees", "paths") and t[0] == "fill" and t[7] == "air":
                yield tuple(map(int, t[1:7]))


def trees(world, roster):
    gone = set()
    for x1, y1, z1, x2, y2, z2 in cleared_boxes(roster):
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    if (x, y, z) in gone or not wood(world.name(x, y, z)):
                        continue
                    part, queue, house = {(x, y, z)}, [(x, y, z)], False
                    while queue and len(part) < 600:
                        a, b, c = queue.pop()
                        for i in (-1, 0, 1):
                            for j in (-1, 0, 1):
                                for k in (-1, 0, 1):
                                    q = (a + i, b + j, c + k)
                                    name = world.name(*q)
                                    house |= "terracotta" in name or "planks" in name or "stone_brick" in name
                                    if q not in part and wood(name):
                                        part.add(q)
                                        queue.append(q)
                    if house or len(part) >= 600:
                        print("left alone: wood at", x, y, z, "touches a building or is huge")
                    else:
                        gone |= part
    return runs(gone | hanging(world, roster, gone), "air")


def hanging(world, roster, gone):
    """Logs near the cut trees that nothing but leaves holds up once those trees and the cleared boxes are gone."""
    boxes = list(cleared_boxes(roster))
    left = lambda p: p not in gone and not any(b[0] <= p[0] <= b[3] and b[1] <= p[1] <= b[4] and b[2] <= p[2] <= b[5]
                                               for b in boxes)
    log = lambda p: left(p) and (wood(world.name(*p)) or world.name(*p).endswith(("_log", "_wood")))
    cut = gone | {(x, y, z) for b in boxes for x in (b[0], b[3]) for z in (b[2], b[5]) for y in range(b[1], b[4] + 1)}
    near = {(x + i, y + j, z + k) for x, y, z in cut for i in range(-2, 3) for j in range(-1, 3) for k in range(-2, 3)}
    seen, loose = set(), set()
    for p in near:
        if p in seen or not log(p):
            continue
        part, queue, held = {p}, [p], False
        while queue:
            a, b, c = queue.pop()
            under = (a, b - 1, c)
            name = world.name(*under)
            held |= left(under) and not log(under) and name not in survey.AIR and not name.endswith("leaves")
            for q in ((a + i, b + j, c + k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)):
                if q not in part and log(q):
                    part.add(q)
                    queue.append(q)
        seen |= part
        if not held:
            loose |= part
    return loose


def paths(world, roster):
    built = set()
    for s in roster["build"]:
        for c in s["commands"]:
            t = c.split()
            if s["name"] not in ("trees", "paths") and t[0] in ("fill", "setblock") and "air" not in t:
                p = list(map(int, t[1:7] if t[0] == "fill" else t[1:4] * 2))
                built |= {(x, z) for x in range(p[0], p[3] + 1) for z in range(p[2], p[5] + 1)}
    ground, plants = set(), set()
    for corners in PATHS:
        for (ax, az), (bx, bz) in zip(corners, corners[1:]):
            n = max(abs(bx - ax), abs(bz - az))
            for i in range(n + 1):
                cx, cz = round(ax + (bx - ax) * i / n), round(az + (bz - az) * i / n)
                for x, z in ((cx, cz), (cx + 1, cz), (cx, cz + 1)):
                    if (x, z) in built or ((x * 7 + z * 13) % 11 == 0 and (x, z) != (cx, cz)):
                        continue
                    y = next((y for y in range(72, 58, -1) if world.name(x, y, z) in SOIL), None)
                    if y is None:
                        continue
                    above = [world.name(x, y + d, z) for d in (1, 2)]
                    if all(n in survey.AIR or any(k in n for k in PLANTS) for n in above):
                        ground.add((x, y, z))
                        plants |= {(x, y + d, z) for d in (1, 2) if world.name(x, y + d, z) not in survey.AIR}
    return runs(plants, "air") + runs(ground, "dirt_path")


def main():
    survey.WORLD = Path(sys.argv[1])
    world = survey.World()
    roster = json.loads(ROSTER.read_text(encoding="utf-8"))
    rest = [s for s in roster["build"] if s["name"] not in ("trees", "paths")]
    x, z = PATHS[0][0]
    made = {"trees": trees(world, roster), "paths": paths(world, roster)}
    spot = next(c.split()[1:4] for c in made["paths"] if c.endswith("dirt_path"))
    first = {"name": "trees", "check": [3369, 70, -4138, "minecraft:oak_log"], "commands": made["trees"]}
    last = {"name": "paths", "check": [*map(int, spot), "minecraft:dirt_path"], "commands": made["paths"]}
    roster["build"] = [first] + rest + [last]
    ROSTER.write_text(json.dumps(roster, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(len(first["commands"]), "tree commands,", len(last["commands"]), "path commands")


if __name__ == "__main__":
    main()
