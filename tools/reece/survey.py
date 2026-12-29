"""Surveys Reece on the throwaway test server (never live) and writes tools/reece/survey.txt.

    python -I tools/reece/survey.py                  force-load Reece, save, read the region files, write survey.txt
    python -I tools/reece/survey.py slice Y X1 Z1 X2 Z2
    python -I tools/reece/survey.py home X Y Z       does a Workers Home Area here pass the mod's home rule?

`slice` and `home` read the last save and print to the terminal. Block reading uses tools/seams/anvil.py.
"""
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "seams"))
import anvil  # noqa: E402
from check import DATA, HOME_SIZE, area_box, boxes_hit, quest_boxes, rcon  # noqa: E402

WORLD = DATA / "world"
OUT = HERE / "survey.txt"
CENTRE, RADIUS = (3354, 69, -4124), 64
X1, X2 = CENTRE[0] - RADIUS, CENTRE[0] + RADIUS
Z1, Z2 = CENTRE[2] - RADIUS, CENTRE[2] + RADIUS
Y1, Y2 = 48, 111
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}
CONTAINERS = ("chest", "barrel", "furnace", "smoker", "hopper", "dispenser", "dropper", "shulker_box")
CROPS = {"minecraft:wheat", "minecraft:carrots", "minecraft:potatoes", "minecraft:beetroots"}


class World:
    def __init__(self):
        self.regions, self.sections = {}, {}

    def chunk(self, kind, cx, cz):
        path = anvil.region_path(str(WORLD), kind, cx, cz)
        if path not in self.regions:
            self.regions[path] = anvil.Region(path)
        tag = self.regions[path].read(cx, cz)
        return anvil.plain(tag) if tag else None

    def section(self, cx, cy, cz):
        if (cx, cz) not in self.sections:
            chunk = self.chunk("region", cx, cz)
            if chunk is None:
                raise SystemExit(f"chunk {cx},{cz} is not saved")
            self.sections[cx, cz] = {s["Y"]: decode(s) for s in chunk["sections"]}
        return self.sections[cx, cz].get(cy)

    def block(self, x, y, z):
        """(block id, properties)"""
        section = self.section(x >> 4, y >> 4, z >> 4)
        if section is None or section[0] is None:
            return "minecraft:air", {}
        palette, indices, _ = section
        entry = palette[indices[((y & 15) << 8) | ((z & 15) << 4) | (x & 15)]]
        return entry["Name"], entry.get("Properties", {})

    def name(self, x, y, z):
        return self.block(x, y, z)[0]

    def block_light(self, x, y, z):
        section = self.section(x >> 4, y >> 4, z >> 4)
        if section is None or section[2] is None:
            return 0
        i = ((y & 15) << 8) | ((z & 15) << 4) | (x & 15)
        return (section[2][i >> 1] & 0xFF) >> (4 * (i & 1)) & 15


def decode(section):
    """(palette, 4096 palette indices, block light bytes) of one chunk section."""
    states = section.get("block_states")
    light = section.get("BlockLight")
    if not states:
        return None, None, light
    palette, data = states["palette"], states.get("data")
    if not data:
        return palette, [0] * 4096, light
    bits = max(4, (len(palette) - 1).bit_length())
    per, mask = 64 // bits, (1 << bits) - 1
    words = [w & ((1 << 64) - 1) for w in data]
    return palette, [(words[i // per] >> ((i % per) * bits)) & mask for i in range(4096)], light


def home_quality(world, x, y, z):
    """What Workers' HomeArea.scanRoomQuality sees for a home area at feet position (x, y, z), facing south."""
    (low_x, low_y, low_z), (high_x, high_y, high_z) = area_box("workers:homearea", [x, y, z], HOME_SIZE)
    # checkEnclosed: air flooding in from 4 blocks out must not reach the inside (the mod drops the far faces).
    lo, hi = (low_x - 4, low_y - 4, low_z - 4), (high_x + 3, high_y + 3, high_z + 3)
    inside = lambda p: low_x <= p[0] < high_x and low_y <= p[1] < high_y and low_z <= p[2] < high_z
    air = lambda p: world.name(*p) in AIR
    queue = [(a, b, c) for a in range(lo[0], hi[0] + 1) for b in range(lo[1], hi[1] + 1) for c in range(lo[2], hi[2] + 1)
             if (a in (lo[0], hi[0]) or b in (lo[1], hi[1]) or c in (lo[2], hi[2])) and air((a, b, c))]
    seen, enclosed = set(queue), True
    while queue and enclosed:
        a, b, c = queue.pop()
        for p in ((a + 1, b, c), (a - 1, b, c), (a, b + 1, c), (a, b - 1, c), (a, b, c + 1), (a, b, c - 1)):
            if p in seen or not all(lo[i] <= p[i] <= hi[i] for i in range(3)):
                continue
            seen.add(p)
            if not air(p):
                continue
            if inside(p):
                enclosed = False
                break
            queue.append(p)
    found = {"walls": enclosed, "door": False, "light": False, "bed": False, "chest": False}
    for a in range(low_x - 1, high_x + 2):
        for b in range(low_y - 1, high_y + 2):
            for c in range(low_z - 1, high_z + 2):
                name = world.name(a, b, c)
                found["door"] |= name.endswith("_door")
                found["bed"] |= name.endswith("_bed")
                found["chest"] |= name.endswith(CONTAINERS)
                found["light"] |= world.block_light(a, b, c) > 0
    return found


def glyph(world, boxed, x, z):
    for y in range(Y2, Y1 - 1, -1):
        name = world.name(x, y, z)
        if name in AIR or name.endswith("leaves"):
            continue
        short = name.split(":")[1]
        if "water" in short or "seagrass" in short or "kelp" in short:
            mark = "~="
        elif short == "farmland" or name in CROPS:
            mark = "fF"
        elif short in ("grass_block", "grass", "tall_grass", "dirt", "coarse_dirt", "podzol") or "flower" in short:
            mark = ".,"
        elif "path" in short or "gravel" in short or "cobble" in short:
            mark = ":;"
        elif short.endswith("log"):
            mark = "Tt"
        elif "sand" in short and "stone" not in short:
            mark = "sS"
        else:
            mark = "HX"
        return mark[boxed]
    return " "


def survey():
    print(rcon(f"forceload add {X1} {Z1} {X2} {Z2}"))
    try:
        time.sleep(20)
        print(rcon("save-all flush"))
        time.sleep(5)
    finally:
        print(rcon(f"forceload remove {X1} {Z1} {X2} {Z2}"))
    world = World()
    boxes = quest_boxes()
    out = [f"Reece survey: centre {CENTRE}, radius {RADIUS}, x {X1}..{X2}, z {Z1}..{Z2}", "", "PROTECTED BOXES"]
    out += [f"  {b['id']:9} {b['min']} .. {b['max']}" for b in boxes]

    def boxed(x, y, z):
        return ",".join(boxes_hit(((x, y, z), (x, y, z)), boxes))

    found, water, farmland = {"BEDS": [], "CONTAINERS": []}, [], []
    for x in range(X1, X2 + 1):
        for z in range(Z1, Z2 + 1):
            for y in range(Y1, Y2 + 1):
                name, props = world.block(x, y, z)
                if name.endswith("_bed") and props.get("part") == "head":
                    found["BEDS"].append((x, y, z, name))
                elif name.endswith(CONTAINERS):
                    found["CONTAINERS"].append((x, y, z, name))
                elif name == "minecraft:farmland":
                    farmland.append((x, y, z))
                elif name == "minecraft:water" and world.name(x, y + 1, z) in AIR:
                    water.append((x, y, z))
    for title, rows in found.items():
        out += ["", title] + [f"  {x} {y} {z} {name} {boxed(x, y, z)}".rstrip() for x, y, z, name in rows]
    for title, rows in (("OPEN WATER", water), ("FARMLAND", farmland)):
        out += ["", f"{title}: {len(rows)} blocks (by chunk: count, heights, count outside boxes)"]
        cells = {}
        for p in rows:
            cells.setdefault((p[0] >> 4, p[2] >> 4), []).append(p)
        out += [f"  x{cx * 16} z{cz * 16}: {len(v)} y={sorted({p[1] for p in v})} "
                f"outside={sum(not boxed(*p) for p in v)}" for (cx, cz), v in sorted(cells.items())]

    out += ["", "ENTITIES (items left out)"]
    villagers, characters = 0, {}
    for cx in range(X1 >> 4, (X2 >> 4) + 1):
        for cz in range(Z1 >> 4, (Z2 >> 4) + 1):
            for e in (world.chunk("entities", cx, cz) or {}).get("Entities", []):
                pos = [round(v, 1) for v in e["Pos"]]
                tags = e.get("Tags", [])
                names = [t.removeprefix("fq_npc.") for t in tags if t.startswith("fq_npc.")]
                quest = bool(names)
                characters.update({name: [math.floor(v) for v in e["Pos"]] for name in names})
                if e["id"] == "minecraft:villager" and not quest:
                    villagers += (pos[0] - CENTRE[0]) ** 2 + (pos[2] - CENTRE[2]) ** 2 <= RADIUS ** 2
                if e["id"] != "minecraft:item":
                    profession = e.get("VillagerData", {}).get("profession", "")
                    out.append(f"  {e['id']} {pos} {profession} {' '.join(tags)}".rstrip())
    out += ["", f"ORDINARY VILLAGERS within radius {RADIUS}: {villagers}"]
    out += ["", 'QUEST CHARACTER POSITIONS (copy into roster.json as "fq_npc_positions")',
            json.dumps(dict(sorted(characters.items())))]

    out += ["", "HOME CANDIDATES (existing rooms passing the home rule, outside every box; one per bed)"]
    for x, y, z, _ in found["BEDS"]:
        for p in ((x + dx, y + dy, z + dz) for dy in (0, -1) for dx in range(-1, 4) for dz in range(-2, 2)):
            if (not boxes_hit(area_box("workers:homearea", list(p), HOME_SIZE), boxes)
                    and world.name(p[0] - 1, p[1], p[2]) in AIR and all(home_quality(world, *p).values())):
                out.append(f"  home {p} (bed {x} {y} {z})")
                break

    out += ["", f"MAP (north up, one char per block, x from {X1} left to right, one z per row)",
            "outside boxes: ~ water, f farm, . grass, : path, T log, s sand, H built/other, b bed, c container",
            "inside boxes:  = water, F farm, , grass, ; path, t log, S sand, X built/other, B bed, C container"]
    marks = {(x, z): "cC" for x, _, z, _ in found["CONTAINERS"]}
    marks.update({(x, z): "bB" for x, _, z, _ in found["BEDS"]})
    for z in range(Z1, Z2 + 1):
        row = ""
        for x in range(X1, X2 + 1):
            inside = any(b["min"][0] <= x <= b["max"][0] and b["min"][2] <= z <= b["max"][2] for b in boxes)
            row += marks[x, z][inside] if (x, z) in marks else glyph(world, inside, x, z)
        out.append(f"{z:6} {row}")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


def show_slice(y, x1, z1, x2, z2):
    world, keys = World(), {}
    print(f"y={y}, x {x1}..{x2}")
    for z in range(z1, z2 + 1):
        row = ""
        for x in range(x1, x2 + 1):
            name = world.name(x, y, z)
            if name in AIR:
                row += "."
                continue
            if name not in keys:
                keys[name] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789#@%&*+=?"[len(keys)]
            row += keys[name]
        print(f"{z:6} {row}")
    print(", ".join(f"{v}={k}" for k, v in keys.items()))


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        survey()
    elif argv[0] == "slice" and len(argv) == 6:
        show_slice(*map(int, argv[1:]))
    elif argv[0] == "home" and len(argv) == 4:
        pos = [int(v) for v in argv[1:]]
        print(home_quality(World(), *pos), "boxes hit:",
              boxes_hit(area_box("workers:homearea", pos, HOME_SIZE), quest_boxes()) or "none")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
