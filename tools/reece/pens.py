"""Are the pens shut, and does the roster know their outline? Pens get changed by hand in the game, so this reads the world.

    python tools/reece/pens.py <world folder>           every way out: where an animal can step or hop over the fence
    python tools/reece/pens.py <world folder> --write   the same, and puts the outlines as they are now in roster.json

Run "save-all flush" on the server first. The outline ("rows") is what the scripts take for inside: an animal beyond it is
brought back to the middle, so a pen that was made bigger needs it written again."""
import json
import re
import sys
from collections import deque
from pathlib import Path

import survey

ROSTER = Path(__file__).parents[2] / "kubejs/data/fotf/reece/roster.json"
HOP = 1.25  # how high an animal jumps; a fence is 1.5, so anything half a block high beside one is a way out
SOFT = re.compile(r"air$|water$|_sign$|torch|grass$|fern$|flower|dandelion|poppy|tulip|daisy|bluet|orchid|allium|sapling|bush$|rail$|carpet$"
                  r"|button|lever|pressure|banner|vine|sugar_cane|wheat|carrots|potatoes|mushroom$|petals|clover|sprout|roots|reed|cattail"
                  r"|lavender|lily|violet|goldenrod|snow$|barley|corn|oat$|flax|duckweed|seagrass|kelp|ladder$|peony$|buttercup$|lilac$|litter$")


def shape(world, x, y, z):
    """(bottom, top) of what is solid in a block, or None"""
    name, p = world.block(x, y, z)
    s = name.split(":")[1]
    if s == "grass_block" or s.endswith("_leaves"):
        return 0, 1
    if "fence_gate" in s:  # an open one is shut again by the scripts
        return 0, 1.5
    if s.endswith("fence") or s.endswith("_wall"):
        return 0, 1.5
    if s.endswith("_slab"):
        return {"top": (.5, 1), "bottom": (0, .5), "double": (0, 1)}[p.get("type", "bottom")]
    if s == "dirt_path" or s.endswith("farmland"):
        return 0, .9375
    if "trapdoor" in s and p.get("open") != "true":
        return (.8125, 1) if p.get("half") == "top" else (0, .1875)
    if "lantern" in s:
        return (.1, .6) if p.get("hanging") == "true" else (0, .56)
    return None if SOFT.search(s) else (0, 1)


class Pen:
    def __init__(self, world, area):
        self.world, self.area, self.seen = world, area, {}
        x, y, z = area["pos"]
        w, h, d = area["size"]
        self.x0, self.x1, self.z0, self.z1 = x - w + 1 - 6, x + 6, z - 6, z + d - 1 + 6
        self.y0, self.y1 = y - 7, y + h + 10
        self.rows = {(a, r[0]) for r in area["rows"] for a in range(r[1], r[2] + 1)}

    def stands(self, x, z):
        """the heights somebody can stand at here"""
        if (x, z) not in self.seen:
            solid = {y: shape(self.world, x, y, z) for y in range(self.y0, self.y1 + 4)}
            self.seen[x, z] = [y + s[1] for y, s in solid.items() if s and y < self.y1 and not any(
                solid.get(q) and q + solid[q][0] < y + s[1] + 1.35 and q + solid[q][1] > y + s[1] for q in (y + 1, y + 2, y + 3))]
        return self.seen[x, z]

    def walk(self, starts):
        """{place: the one before it} for all that can be reached, and the first place well outside, if any"""
        came = {s: None for s in starts}
        todo = deque(starts)
        while todo:
            here = todo.popleft()
            x, z, t = here
            for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if not (self.x0 <= x + i <= self.x1 and self.z0 <= z + k <= self.z1):
                    return came, here
                for up in self.stands(x + i, z + k):
                    if up - t <= HOP and t - up <= 4 and (x + i, z + k, up) not in came:
                        came[x + i, z + k, up] = here
                        todo.append((x + i, z + k, up))
        return came, None

    def inside(self):
        return self.walk([(x, z, t) for x, y, z in self.area["spots"] for t in self.stands(x, z) if abs(t - y) <= 1.1])

    def outline(self, came):
        """the pen as it is: where they can walk, the fence round it, and what stands in the middle"""
        ground = {(x, z) for x, z, _ in came}
        near = {(x + i, z + k) for x, z in ground for i in (-1, 0, 1) for k in (-1, 0, 1)}
        out, todo = set(), deque([(self.x0, self.z0)])
        while todo:
            c = todo.popleft()
            if c in out or c in near or not (self.x0 <= c[0] <= self.x1 and self.z0 <= c[1] <= self.z1):
                continue
            out.add(c)
            todo.extend((c[0] + i, c[1] + k) for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        return {(x, z) for x in range(self.x0, self.x1 + 1) for z in range(self.z0, self.z1 + 1)} - out


def runs(cells):
    rows = []
    for x, z in sorted(cells, key=lambda c: (c[1], c[0])):
        if rows and rows[-1][0] == z and rows[-1][2] == x - 1:
            rows[-1][2] = x
        else:
            rows.append([z, x, x])
    return rows


def areas(node):
    if isinstance(node, dict):
        if node.get("type") == "workers:animalpenarea":
            yield node
        node = list(node.values())
    if isinstance(node, list):
        for one in node:
            yield from areas(one)


def gate_text(gate, text):
    found = re.findall(r'"gate": \[\s*' + r",\s*".join(map(str, gate)) + r"\s*\]", text)
    assert len(found) == 1, f"gate {gate} is there {len(found)} times"
    return found[0]


def main(argv):
    survey.WORLD = Path(argv[0])
    world = survey.World()
    text = ROSTER.read_text(encoding="utf-8")
    roster = json.loads(text)
    bad = 0
    for area in areas(roster["workers"]):
        pen = Pen(world, area)
        came, out = pen.inside()
        title = f"{area['entity']} at gate {area['gate']}"
        if out:
            bad += 1
            way = []
            while out:
                way.append(out)
                out = came[out]
            over = next((c for c in reversed(way) if (c[0], c[1]) not in pen.rows), way[0])
            print(f"OPEN  {title}: they get out by {over[0]} {over[2]} {over[1]}")
            continue
        now = pen.outline(came)
        grown, less = len(now - pen.rows), len(pen.rows - now)
        print(f"shut  {title}" + (f": outline changed, {grown} blocks more and {less} fewer" if grown or less else ""))
        if "--write" in argv and (grown or less):
            # each pen has its gate once, and its rows right after it
            at = text.index('"rows": [', text.index(gate_text(area["gate"], text)))
            end = re.compile(r"\n( *)\](?!,?\d)").search(text, at)
            lead = end[1] + " "
            text = text[:at] + '"rows": [' + ",".join(f"\n{lead}{json.dumps(r)}" for r in runs(now)) + text[end.start():]
    if "--write" in argv:
        ROSTER.write_text(text, encoding="utf-8", newline="\n")
    return bad


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
