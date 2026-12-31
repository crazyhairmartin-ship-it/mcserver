"""Street names at the crossings of Reece, and a number beside the door of every house people live in.

    python tools/reece/addresses.py <world> <houses.json> <out folder>

Reads the saved world and writes, for a look before anything is placed: plan.json (every block: where, what, what was there) and
setblocks.txt (one command a line). Nothing is changed in the world. houses.json is a list of { beds: [[pos, ..]], doors: [pos] }.
Odd numbers on one side of a street, even ones on the other, counted from its first point.
Dylan, 2026-12-31: "can we make street names and house numbers".
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import survey

STREETS = {  # corners of the middle of each street; plain names, after what is there; some were on signs of the town already
    "Westridge Lane": [(3288, -4142), (3328, -4142)], "West Road": [(3288, -4142), (3288, -4103)], "Hill Lane": [(3306, -4142), (3306, -4120), (3288, -4120)], "Miners' Rise": [(3288, -4103), (3312, -4103), (3312, -4109)],
    "Mason Lane": [(3298, -4103), (3298, -4075), (3304, -4075)], "Stump Lane": [(3320, -4130), (3349, -4130)], "Old Lane": [(3312, -4109), (3368, -4109)],
    "Long Street": [(3284, -4087), (3430, -4087)], "Shore Street": [(3328, -4067), (3349, -4067), (3349, -4065), (3367, -4065), (3367, -4069), (3422, -4069)],
    "Oak Street": [(3326, -4162), (3326, -4142), (3328, -4142), (3328, -4067)], "Elder Street": [(3349, -4144), (3349, -4065)], "Castle Street": [(3368, -4116), (3368, -4069)],
    "School Lane": [(3368, -4116), (3400, -4116), (3404, -4122), (3417, -4122)], "Fountain Street": [(3382, -4167), (3382, -4125), (3380, -4125), (3380, -4116)],
    "Lake Street": [(3412, -4138), (3412, -4122), (3416, -4122), (3416, -4087)], "Dock Lane": [(3406, -4069), (3406, -4056)],
    "Sawmill Lane": [(3326, -4157), (3374, -4157), (3374, -4167)], "North Road": [(3349, -4211), (3349, -4203), (3372, -4203), (3372, -4200), (3388, -4200)],
    "Forge Street": [(3388, -4200), (3388, -4167)], "Guild Street": [(3388, -4196), (3440, -4196)], "North Street": [(3404, -4196), (3404, -4138)],
    "Weaver Street": [(3422, -4196), (3422, -4167)], "Manor Row": [(3440, -4196), (3440, -4138)], "High Street": [(3374, -4167), (3511, -4167), (3511, -4171), (3530, -4171)],
    "Market Street": [(3364, -4146), (3404, -4146)], "Merchants' Row": [(3404, -4152), (3480, -4152)], "Carter Street": [(3404, -4138), (3459, -4138), (3459, -4140), (3530, -4140)],
    "Garden Street": [(3459, -4167), (3459, -4140)], "Copperpot Lane": [(3474, -4140), (3474, -4122)], "Farm Lane": [(3474, -4185), (3497, -4185), (3497, -4167)],
    "Barn Street": [(3500, -4167), (3500, -4122)], "Well Lane": [(3500, -4122), (3530, -4122)], "Harvest Road": [(3530, -4210), (3530, -4116)],
    "East Road": [(3530, -4189), (3642, -4189)], "Pasture Lane": [(3549, -4236), (3549, -4189)], "Furrow Road": [(3574, -4189), (3574, -4152)],
    "Thistle Way": [(3600, -4222), (3600, -4152)], "Cowherd Lane": [(3626, -4189), (3626, -4152)],
}
NOT_HOMES = [(3290, 52, -4057), (3341, 69, -4168), (3374, 74, -4177), (3418, 74, -4186), (3425, 79, -4205), (3428, 75, -4212), (3429, 72, -4188), (3463, 70, -4111), (3473, 70, -4111),
             (3254, 78, -4184), (3258, 78, -4187), (3593, 78, -4166), (3606, 76, -4138), (3311, 73, -4129), (3590, 79, -4152)]  # inn, manor, guild, workshops, camp: they have a name
APART = 24  # crossings nearer than this to one that has the same two names, or both names nearby, need none
SOFT = ("air", "grass", "fern", "poppy", "dandelion", "daisy", "tulip", "bluet", "cornflower", "allium", "clover", "snow", "petals", "sprout", "violet", "lily_of_the_valley")
GROUND = ("grass_block", "podzol", "dirt", "coarse_dirt", "rooted_dirt", "cobblestone", "gravel", "stone_bricks", "moss_block", "andesite", "sand", "dirt_path", "mossy_cobblestone")
SIDES = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


def short(name):
    return name.split(":")[1]


def soft(world, x, y, z):
    n = short(world.name(x, y, z))
    return n in SOFT or n in ("tall_grass", "large_fern")


def ground(world, x, z, near):
    """the y of the ground there, close to that height, or None"""
    for y in sorted(range(near - 4, near + 5), key=lambda y: abs(y - near)):
        if short(world.name(x, y, z)) in GROUND and all(soft(world, x, y + j, z) for j in (1, 2, 3, 4)):
            return y
    return None


def legs(line):
    return list(zip(line, line[1:]))


def nearest(line, x, z):
    """distance to the street, how far along it that is, and on which side"""
    best, run = None, 0
    for (ax, az), (bx, bz) in legs(line):
        length = math.hypot(bx - ax, bz - az)
        t = max(0, min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / length ** 2))
        far = math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az))
        side = (bx - ax) * (z - az) - (bz - az) * (x - ax) > 0
        if best is None or far < best[0]:
            best = (far, run + t * length, side, abs(bx - ax) > abs(bz - az))
        run += length
    return best


def crossings():
    """where two streets meet: (x, z, name, name)"""
    found, names = [], list(STREETS)
    for n, a in enumerate(names):
        for b in names[n + 1:]:
            spots = []
            for (p, q) in legs(STREETS[a]):
                for (r, s) in legs(STREETS[b]):
                    cells = lambda u, v: {(round(u[0] + (v[0] - u[0]) * i / m), round(u[1] + (v[1] - u[1]) * i / m)) for m in [max(abs(v[0] - u[0]), abs(v[1] - u[1]))] for i in range(m + 1)}
                    one, two = cells(p, q), cells(r, s)
                    spots += [c for c in one for d in two if abs(c[0] - d[0]) + abs(c[1] - d[1]) <= 1]
            if spots:
                x, z = sorted(spots)[len(spots) // 2]
                found.append((x, z, a, b))
    return found


def board(name, x, z, up):
    """one arrow board of a sign post, pointing to where most of its street lies"""
    line = STREETS[name]
    far, run, _, flat = nearest(line, x, z)
    total = sum(math.dist(*leg) for leg in legs(line))
    ahead = run < total / 2  # more of the street in front than behind
    walked = 0
    for (a, b) in legs(line):
        length = math.dist(a, b)
        if walked + length >= run + (.5 if ahead else -.5) or b == line[-1]:
            break
        walked += length
    i, k = (b[0] - a[0], b[1] - a[1]) if ahead else (a[0] - b[0], a[1] - b[1])
    i, k = ((i > 0) - (i < 0), 0) if abs(i) >= abs(k) else (0, (k > 0) - (k < 0))
    yaw = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): -90}[i, k] - (180 if up else 0)
    yaw = yaw + 360 if yaw < -180 else yaw
    words = name.replace("'", "\\'")
    return f"{{Active:1b,Left:{int(up)}b,Yaw:{yaw}.0f,WoodType:\"minecraft:spruce\",TextHolder:{{color:\"black\",message:['{{\"text\":\"{words}\"}}']}}}}"


def street_signs(world, height):
    done, out, missed, used = [], [], [], set()
    count = defaultdict(int)
    for x, z, a, b in sorted(crossings(), key=lambda c: (c[0], c[1])):
        close = [d for d in done if abs(d[0] - x) + abs(d[1] - z) < APART]
        if all(any(n in d[2:] for d in close) for n in (a, b)):
            continue
        y = height(x, z)
        # next to another crossing: only the name that isn't there yet
        shown = [n for n in (a, b) if not any(n in d[2:] for d in close if abs(d[0] - x) + abs(d[1] - z) < 9)]
        boards = ",".join(f"Sign{('Up', 'Down')[m]}:{board(n, x, z, m == 0)}" for m, n in enumerate(shown))
        nbt = f"{{Mimic:{{Name:\"minecraft:oak_fence\"}},Waxed:1b,{boards}}}"
        place = None
        # a street lamp: the middle of its post, or under the arrows it has
        for i, k in sorted(((i, k) for i in range(-4, 5) for k in range(-4, 5)), key=lambda d: abs(d[0]) + abs(d[1])):
            for g in range(y - 3, y + 4):
                col = [short(world.name(x + i, g + j, z + k)) for j in range(1, 6)]
                arrows = col[2] == "sign_post"
                at = (x + i, g + (2 if arrows else 3), z + k)
                if col[0].endswith("_wall") and (col[1], col[3], col[4]) == ("oak_fence",) * 3 and (arrows or col[2] == "oak_fence") and at not in used:
                    place = [(at, "minecraft:oak_fence")]
            if place:
                break
        if not place:  # a post of its own at a corner
            for i, k in ((2, 2), (-2, 2), (2, -2), (-2, -2), (3, 2), (2, 3), (-3, 2), (-2, 3), (3, -2), (2, -3), (-3, -2), (-2, -3), (3, 3), (-3, 3), (3, -3), (-3, -3)):
                g = ground(world, x + i, z + k, y)
                doors = any("door" in world.name(x + i + p, (g or 0) + j, z + k + q) for p in (-1, 0, 1) for q in (-1, 0, 1) for j in (1, 2)) if g else True
                if g is not None and not doors and short(world.name(x + i, g, z + k)) != "dirt_path":
                    place = [((x + i, g + j, z + k), world.name(x + i, g + j, z + k)) for j in (1, 2, 3)]
                    break
        if not place:
            missed.append((x, z, a, b))
            continue
        for at, was in place[:-1]:
            out.append({"at": at, "was": was, "put": "minecraft:oak_fence"})
        out.append({"at": place[-1][0], "was": place[-1][1], "put": "supplementaries:sign_post", "nbt": nbt, "says": shown, "lamp": len(place) == 1})
        used.add(place[-1][0])
        done.append((x, z, a, b))
        count[a] += 1
        count[b] += 1
    return out, missed, [n for n in STREETS if not count[n]]


def front(world, door, beds):
    """the block outside a door, and which way is out"""
    x, y, z = door
    facing = world.block(x, y, z)[1]["facing"]
    i, k = SIDES[facing]
    bx, bz = sum(b[0] for b in beds) / len(beds), sum(b[2] for b in beds) / len(beds)

    def covered(s):  # how many of the next blocks that way have a roof
        return sum(any(short(world.name(x + s * i * n, y + j, z + s * k * n)) not in ("air",) and "leaves" not in world.name(x + s * i * n, y + j, z + s * k * n) for j in range(2, 9)) for n in (2, 3, 4))
    s = min((1, -1), key=lambda s: (covered(s), -math.hypot(x + s * i - bx, z + s * k - bz)))
    return (x + s * i, y, z + s * k), (s * i, s * k)


def houses(world, listed):
    homes, seen = [], set()
    for h in listed:
        beds = [tuple(b[0]) for b in h["beds"]]
        if any(b in NOT_HOMES for b in beds) or not beds:
            continue
        doors = [tuple(d) for d in h["doors"]]
        if not doors:  # an upstairs bedroom: the door is below it
            bx, by, bz = beds[0]
            doors = [(x, y, z) for x in range(bx - 7, bx + 10) for y in range(by - 6, by + 1) for z in range(bz - 7, bz + 10)
                     if world.name(x, y, z).endswith("_door") and world.block(x, y, z)[1].get("half") == "lower"]
        best = None
        for d in doors:
            if not world.name(*d).endswith("_door"):
                continue
            out, way = front(world, d, beds)
            name, (far, run, side, _) = min(((n, nearest(l, out[0], out[2])) for n, l in STREETS.items()), key=lambda e: e[1][0])
            if best is None or far < best["far"]:
                best = dict(door=d, out=out, way=way, street=name, far=far, run=run, side=side, beds=beds)
        if best and best["door"] not in seen:
            seen.add(best["door"])
            homes.append(best)
        elif not best:
            print("no door found for", beds)
    rows = defaultdict(list)
    for h in homes:
        rows[h["street"], h["side"]].append(h)
    for (_, side), row in rows.items():
        for n, h in enumerate(sorted(row, key=lambda h: h["run"])):
            h["number"] = 2 * n + (1 if side else 2)
    return homes


def plates(world, homes):
    out, missed = [], []
    for h in homes:
        (x, y, z), (i, k) = h["out"], h["way"]
        wood = "spruce" if "spruce" in world.name(*h["door"]) else "oak"
        facing = next(n for n, d in SIDES.items() if d == (i, k))
        spot = None
        for up in (1, 2):
            for s in (1, -1, 2, -2):
                p = (x + s * abs(k), y + up, z + s * abs(i))
                behind = short(world.name(p[0] - i, p[1], p[2] - k))
                if short(world.name(*p)) == "air" and not any(t in behind for t in ("air", "pane", "door", "glass", "stairs", "slab", "sign", "fence", "leaves", "shutter", "lantern", "grass", "wall_", "window", "vine", "ivy")):
                    spot = p
                    break
            if spot:
                break
        if not spot and short(world.name(x, y + 2, z)) == "air":  # shutters on both sides: over the door
            spot = (x, y + 2, z)
        if not spot:
            missed.append((h["number"], h["street"], h["door"]))
            continue
        lines = ["", str(h["number"]), h["street"], ""]
        text = ",".join("'" + json.dumps({"text": l}).replace("'", "\\'") + "'" for l in lines)
        out.append({"at": spot, "was": "minecraft:air", "put": f"minecraft:{wood}_wall_sign[facing={facing}]", "nbt": f"{{is_waxed:1b,front_text:{{messages:[{text}]}}}}", "says": [h["number"], h["street"]], "door": h["door"]})
    return out, missed


def main():
    survey.WORLD = Path(sys.argv[1])
    world, target = survey.World(), Path(sys.argv[3])
    target.mkdir(parents=True, exist_ok=True)

    def height(x, z):
        for y in range(100, 58, -1):
            if short(world.name(x, y, z)) in GROUND + ("dirt_path",) or "cobblestone" in world.name(x, y, z) or "stone_brick" in world.name(x, y, z):
                return y
        return 65
    signs, lost, unnamed = street_signs(world, height)
    homes = houses(world, json.loads(Path(sys.argv[2]).read_text()))
    numbers, bare = plates(world, homes)
    print(len([s for s in signs if "says" in s]), "street signs,", sum(bool(s.get("lamp")) for s in signs), "of them on lamps; no room at", lost, "; streets without one:", unnamed)
    print(len(numbers), "house numbers; no room at", bare)
    for h in sorted(homes, key=lambda h: (h["street"], h["number"])):
        print(f"  {h['number']:>2} {h['street']:<18} door {h['door']} {h['far']:.0f} from the street, faces {h['way']}")
    (target / "plan.json").write_text(json.dumps(signs + numbers, indent=1))
    (target / "setblocks.txt").write_text("\n".join(f"setblock {b['at'][0]} {b['at'][1]} {b['at'][2]} {b['put']}{b.get('nbt', '')}" for b in signs + numbers), encoding="utf-8")


if __name__ == "__main__":
    main()
