"""Where a cottage went because its people moved into a larger home: a small green with trees, a bench and flowers.

    python tools/reece/greens.py <server folder> name [name ..] [--go]
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import settle  # noqa: E402
import survey  # noqa: E402
import trees  # noqa: E402
from build_homes import rcon, saved  # noqa: E402
from draft import DIRS  # noqa: E402
from settle import AIR, LATE, STREET, noise, short  # noqa: E402
from town import is_plant, is_wood, natural, soft  # noqa: E402

# box: the cottage, its walls; ground: y of the ground before it; trees: how many; bench: which side of the green it looks to
GREENS = {
    "westroad": dict(box=(3278, -4141, 8, 7), ground=70, trees=2, bench="east"),
    "carter7": dict(box=(3490, -4137, 7, 8), ground=68, trees=2, bench="east"),
    "carter4": dict(box=(3503, -4149, 11, 7), ground=68, trees=3, bench="south", keep={(3502, -4142), (3501, -4142), (3503, -4142), (3502, -4143), (3502, -4141), (3513, -4142), (3513, -4141)}),  # street lamps
}
FLOWERS = ("poppy", "cornflower", "oxeye_daisy", "allium", "azure_bluet", "white_tulip")


class Green(settle.Plan):
    def __init__(self, world, name):
        self.world, self.name, self.put, self.warn, self.laid = world, name, {}, [], False
        g = GREENS[name]
        self.y, self.stands, self.new, self.felled = g["ground"], set(), set(), []
        x0, z0, w, d = g["box"]
        self.walls = {(x, z) for x in range(x0, x0 + w) for z in range(z0, z0 + d)}
        self.keep = g.get("keep", set())
        near = {(x, z) for x in range(x0 - 3, x0 + w + 3) for z in range(z0 - 3, z0 + d + 3)} - self.keep
        self.gone = self.house(near)
        self.old = self.walls | {(x, z) for x, y, z in self.gone}
        for p in self.gone:
            self.put[p] = AIR
        self.level()
        self.planted = self.wood(g["trees"])
        self.bench = self.seat(g["bench"])
        self.flowers()

    def house(self, near):
        """all that was built there, and what hangs on it"""
        made = lambda p: (p[0], p[2]) in near and p[1] > self.y and self.world.name(*p) != AIR and "leaves" not in self.world.name(*p) and \
            not is_wood(self.world.name(*p)) and not (natural(self.world.name(*p)) and (p[0], p[2]) not in self.walls) and not short(self.world.name(*p)) == "dirt_path"
        beam = lambda p: (p[0], p[2]) in self.walls and p[1] > self.y and is_wood(self.world.name(*p))
        seen = {(x, y, z) for x, z in self.walls for y in range(self.y + 1, self.y + 18) if made((x, y, z)) or beam((x, y, z))}
        todo = list(seen)
        while todo:
            x, y, z = todo.pop()
            for i, j, k in trees.SIX:
                q = (x + i, y + j, z + k)
                if q not in seen and (made(q) or beam(q)):
                    seen.add(q)
                    todo.append(q)
        return seen

    def level(self):
        """the ground runs on from one side to the other, no step higher than one where it can be helped"""
        inside = {c for c in self.old if short(self.world.name(c[0], self.y, c[1])) not in STREET or c in self.walls}
        rim = {(x + i, z + k) for x, z in inside for i, k in DIRS.values()} - inside
        high = {c: self.surface(*c) for c in rim}
        h = {c: float(self.y) for c in inside}
        for _ in range(400):
            for x, z in h:
                h[x, z] = sum(h.get((x + i, z + k), high.get((x + i, z + k), self.y)) for i, k in DIRS.values()) / 4
        self.high = {}
        for (x, z), v in h.items():
            top = self.high[x, z] = round(v)
            y = top - 1
            while y > self.y - 8 and (not natural(self.world.name(x, y, z)) or soft(self.world.name(x, y, z)) or (x, y, z) in self.put):
                self.put[x, y, z] = "minecraft:dirt"
                y -= 1
            self.put[x, top, z] = self.turf(x, z)
            for q in range(top + 1, top + 4):
                if natural(self.name_at(x, q, z)) and self.name_at(x, q, z) != AIR and "leaves" not in self.name_at(x, q, z) and not is_wood(self.name_at(x, q, z)):
                    self.put[x, q, z] = AIR

    def wood(self, want):
        """whole trees like those round about, with room for their crowns"""
        kinds, big = trees.collect(None, None)
        beds = [trees.Nursery([d for _, d in v]) for v in ([t for t in kinds["cypress_leaves"]], kinds["oak_leaves"], kinds["small_oak_leaves"])]
        planted = []
        spots = sorted(self.high, key=lambda c: noise(c[0], 0, c[1], 21))
        for apart in (5, 4, 3):
            for x, z in spots:
                if len(planted) >= want:
                    return planted
                if any(abs(x - a) + abs(z - c) < apart for a, c, _ in planted) or any((x + i, z + k) not in self.high for i, k in DIRS.values()):
                    continue
                g = self.high[x, z]
                order = [(len(planted) + n + self.y + len(self.name)) % 3 for n in range(3)]
                for n, go in ((n, go) for n in order for go in range(16)):
                    i = beds[n].pick(x, z, go)
                    cells = [((x + a, g + 1 + b, z + c), s) for (a, b, c), s in beds[n].turned(i, x, z)]
                    if max(b for (_, b, _), _ in cells) - g < 7:
                        continue
                    free = lambda q: self.name_at(*q) == AIR or is_plant(self.name_at(*q)) and "leaves" not in self.name_at(*q)
                    street = lambda q: q[1] < self.y + 5 and (q[0], q[2]) not in self.high
                    if all(free(q) and free((q[0] + i, q[1], q[2] + k)) and not street(q) for q, _ in cells for i, k in ((0, 0), *DIRS.values())):
                        for q, s in cells:
                            self.put[q] = s if ":" in s.split("[")[0] else "minecraft:" + s
                        beds[n].used[i] += 1
                        planted.append((x, z, ("cypress", "oak", "small oak")[n]))
                        break
        return planted

    def seat(self, side):
        """a bench at the edge of the green, that looks to the street"""
        i, k = DIRS[side]
        a, c = abs(k), abs(i)
        mid = (sum(x for x, _ in self.high) / len(self.high), sum(z for _, z in self.high) / len(self.high))
        for x, z in sorted(self.high, key=lambda p: (-(p[0] * i + p[1] * k), abs(p[0] - mid[0]) * a + abs(p[1] - mid[1]) * c)):
            two, front = [(x, z), (x + a, z + c)], [(x + i, z + k), (x + a + i, z + c + k)]
            y = self.high[x, z]
            if all(p in self.high and self.high[p] == y and self.name_at(p[0], y + 1, p[1]) == AIR for p in two) and \
                    all(self.surface(*p) == y and self.name_at(p[0], y + 1, p[1]) == AIR for p in front):
                for n, p in enumerate(two):  # the mod calls the end at the left hand of who sits there "right"
                    end = "right" if (n == 0) == (side in ("north", "east")) else "left"
                    self.put[p[0], y + 1, p[1]] = f"another_furniture:spruce_bench[facing={side},back=true,horizontal_1={end},horizontal_2={end}]"
                return two
        self.warn.append("no place for a bench")

    def flowers(self):
        for x, z in sorted(self.high):
            y = self.high[x, z]
            if self.name_at(x, y + 1, z) == AIR:
                n = noise(x, 1, z, 77)
                if n < .3:
                    self.put[x, y + 1, z] = "minecraft:grass" if n < .17 else "minecraft:fern" if n < .22 else "minecraft:" + FLOWERS[int(noise(x // 3, 2, z // 3, 78) * len(FLOWERS))]


def main():
    server, names, go = Path(sys.argv[1]), [a for a in sys.argv[2:] if not a.startswith("--")], "--go" in sys.argv
    for name in names:
        plan = Green(saved(server), name)
        steps = plan.steps()
        print(name, len(steps), "changes", plan.warn, "trees", plan.planted, "bench", plan.bench)
        x1, x2, z1, z2 = min(x for x, _ in plan.old) - 2, max(x for x, _ in plan.old) + 2, min(z for _, z in plan.old) - 2, max(z for _, z in plan.old) + 2
        print("      " + " ".join(f"{x % 100:02}" for x in range(x1, x2 + 1)))
        for z in range(z1, z2 + 1):
            print(z, " ".join(("." if (x, z) not in plan.high else "") + f"{plan.surface(x, z) % 100}" for x in range(x1, x2 + 1)))
        kinds = {}
        for p in plan.gone:
            kinds[short(plan.world.name(*p))] = kinds.get(short(plan.world.name(*p)), 0) + 1
        print("  goes:", kinds)
        for x, z in {(x >> 4, z >> 4) for x, z in plan.old}:
            for e in plan.world.chunk("region", x, z)["block_entities"]:
                if (e["x"], e["y"], e["z"]) in plan.gone and (e.get("Items") or "LootTable" in e):
                    print("  holds something:", e["id"], (e["x"], e["y"], e["z"]), str(e.get("Items", ""))[:300])
        edge = {}
        for p in plan.gone:
            if (p[0], p[2]) not in plan.walls:
                edge.setdefault(short(plan.world.name(*p)), []).append(p)
        print("  outside its walls:", {k: v[:3] for k, v in edge.items()})
        if not go or plan.warn:
            continue
        if "There are 0 of" not in rcon(["list"]):
            raise SystemExit("someone is on")
        undo = server.parent / "backups" / f"home-{name}-before.json"
        if not undo.exists():
            undo.write_text(json.dumps([[*p, plan.was(*p)] for p in plan.put]), encoding="utf-8")
        box = f"x={x1},y={plan.y - 1},z={z1},dx={x2 - x1},dy=16,dz={z2 - z1}"
        i, k = DIRS[GREENS[name]["bench"]]
        sx, sz = plan.bench[0][0] + 3 * i, plan.bench[0][1] + 3 * k
        print("  in the way:", rcon([f"execute as @e[type=!item,type=!item_frame,type=!painting,type=!glow_item_frame,type=!workers:homearea,{box}] run tp @s {sx} {plan.surface(sx, sz) + 1} {sz}"]).strip()[:300])
        rcon(["gamerule doTileDrops false"] + [f"setblock {x} {y} {z} {s}" for (x, y, z), s in steps] + ["gamerule doTileDrops true"])
        world = saved(server)
        wrong = [(p, s, world.name(*p)) for p, s in plan.put.items() if s.split("{")[0].split("[")[0] != world.name(*p)]
        print("  not as drawn:", len(wrong), wrong[:10])
        print("  left lying about:", rcon([f"kill @e[type=item,{box}]"]).strip()[:120])


if __name__ == "__main__":
    main()
