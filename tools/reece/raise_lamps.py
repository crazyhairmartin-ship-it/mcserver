"""Makes proper street lamps of the posts with street names that are too short, so that one can walk under the names.

    python tools/reece/raise_lamps.py <world> <out folder>

Reads the saved world and writes commands.txt and undo.txt (commands as well). Changes nothing itself. A post is too short if it has no stone foot,
or if there are only two blocks of air under a name that hangs over the street itself. Everything on it goes up a block, and
it gets what the other lamps have: the foot, two lanterns, a bit of roof. Lamps that are right already are left alone, so it can be run again.
Dylan, 2026-12-31: "there are just a handful of street signs in the middle of paths that are too short, this solution looks better"
(the lamp at 3384, -4148: a stone foot, three fences, names and lanterns from the arms, three blocks of air under them).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import survey
from addresses import STREETS
from signs import lines_of

SIDES = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ROAD = ("dirt_path", "cobblestone", "coarse_dirt", "packed_mud", "gravel")
short = lambda n: n.split(":")[1]
LAMP = lambda n: n in ("oak_fence", "sign_post", "lantern", "chain", "hanging_canvas_sign") or n.startswith("spruce_") and n.endswith(("trapdoor", "slab", "stairs"))
AIRY = lambda n: n in ("air", "grass", "fern", "bush", "light", "medium_grass", "tall_grass", "snow") or n.endswith(("_tulip", "lily_of_the_valley", "daisy", "poppy", "allium", "peony", "sign_post", "lantern", "hanging_canvas_sign"))


def names(world):
    """every hanging sign that says the name of a street: {at: name}"""
    found = {}
    for cx in range(3230 >> 4, (3670 >> 4) + 1):
        for cz in range(-4250 >> 4, (-4030 >> 4) + 1):
            for b in (world.chunk("region", cx, cz) or {}).get("block_entities", []):
                at = b["x"], b["y"], b["z"]
                if short(world.name(*at)) == "hanging_canvas_sign" and " ".join(l for l in lines_of(b, "front_text") if l) in STREETS:
                    found[at] = " ".join(l for l in lines_of(b, "front_text") if l)
    return found


def main():
    survey.WORLD = Path(sys.argv[1])
    world, out = survey.World(), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    look = lambda x, y, z: short(world.name(x, y, z))

    def ground(x, y, z):
        while AIRY(look(x, y, z)):
            y -= 1
        return y

    def foot(x, y, z):
        while look(x, y, z) in ("oak_fence", "sign_post"):
            y -= 1
        return y

    posts = {}
    for (x, y, z), name in names(world).items():
        post = min(((x + i, z + k) for i, k in SIDES), key=lambda p: foot(p[0], y, p[1]))
        posts.setdefault(post, []).append((x, y, z, name))
    do, undo, n = [], [], 0
    for (x, z), signs in sorted(posts.items()):
        arm = signs[0][1] + 1
        stone = foot(x, arm, z)
        sunk = look(x, stone, z) != "stone_brick_wall" and stone <= min(ground(x + i, arm - 1, z + k) for i, k in SIDES)
        low = [s[3] for s in signs if s[1] - 1 - ground(s[0], s[1] - 1, s[2]) <= 2 and any(r in look(s[0], ground(s[0], s[1] - 1, s[2]), s[2]) for r in ROAD)]
        if not sunk and not low:
            continue
        cells, todo = {(x, arm, z)}, [(x, arm, z)]  # what hangs together with the post
        while todo:
            a, b, c = todo.pop()
            for i, j, k in [(i, 0, k) for i, k in SIDES] + [(0, 1, 0), (0, -1, 0)]:
                q = a + i, b + j, c + k
                if q not in cells and max(abs(q[0] - x), abs(q[2] - z)) <= 1 and stone < q[1] <= arm + 3 and LAMP(look(*q)):
                    cells.add(q)
                    todo.append(q)
        block = [(q, look(q[0], q[1] + 1, q[2])) for q in cells if (q[0], q[1] + 1, q[2]) not in cells and look(q[0], q[1] + 1, q[2]) != "air"]
        if [b for b in block if "leaves" not in b[1]]:
            print("no room over", (x, arm, z), block)
            continue
        n += 1
        more = []
        new = "minecraft:oak_fence" if look(x, stone, z) == "stone_brick_wall" else "minecraft:stone_brick_wall"
        open_ = lambda a, b, c: look(a, b, c) == "air" or "leaves" in look(a, b, c) or (a, b - 1, c) in cells or (a, b, c) in cells
        lit = [(i, k) for i, k in SIDES if look(x + i, arm - 1, z + k) == "lantern"]
        for i, k in ((-1, 0), (0, 1), (1, 0), (0, -1)):  # west and south first, as on the others
            if len(lit) < 2 and (i, k) not in lit and (x + i, arm, z + k) not in cells and all(open_(x + i, arm + up, z + k) for up in (0, 1)):
                lit.append((i, k))
                more += [(x + i, arm + 1, z + k, "minecraft:oak_fence"), (x + i, arm, z + k, "minecraft:lantern[hanging=true]")]
        more += [(x + i, arm + 2, z + k, "minecraft:spruce_trapdoor[facing=north,half=bottom]") for i, k in lit + [(0, 0)] if (x + i, arm + 1, z + k) not in cells and (look(x + i, arm + 2, z + k) == "air" or "leaves" in look(x + i, arm + 2, z + k))]
        print((x, stone, z), look(x, stone, z), "sunk" if sunk else "low: " + ", ".join(low), [s[3] for s in signs], "->", short(new), len(cells), "cells,", sum("lantern" in m[3] for m in more), "lanterns more", "through leaves" if block else "")
        for q in sorted(cells, key=lambda q: -q[1]):  # from the top, each into the place of the one above it
            do.append("clone {0} {1} {2} {0} {1} {2} {0} {3} {2}".format(*q, q[1] + 1))
        do += ["setblock {} {} {} minecraft:air".format(*q) for q in sorted(cells, key=lambda q: q[1]) if (q[0], q[1] - 1, q[2]) not in cells and q != (x, stone + 1, z)]
        do.append(f"setblock {x} {stone + 1} {z} {new}")
        do += ["setblock {} {} {} {}".format(*m) for m in more]
        state = lambda q: world.name(*q) + ("[" + ",".join(f"{k}={v}" for k, v in world.block(*q)[1].items()) + "]" if world.block(*q)[1] else "")
        undo += ["setblock {} {} {} {}".format(*m[:3], state(m[:3])) for m in more if (m[0], m[1] - 1, m[2]) not in cells and m[:3] not in cells]
        for q in sorted(cells, key=lambda q: q[1]):
            undo.append("clone {0} {3} {2} {0} {3} {2} {0} {1} {2}".format(*q, q[1] + 1))
        undo += ["setblock {} {} {} {}".format(q[0], q[1] + 1, q[2], world.name(q[0], q[1] + 1, q[2])) for q in cells if (q[0], q[1] + 1, q[2]) not in cells]
    (out / "commands.txt").write_text("\n".join(do) + "\n")
    (out / "undo.txt").write_text("\n".join(undo) + "\n")
    print(n, "of", len(posts), "lamps,", len(do), "commands")


if __name__ == "__main__":
    main()
