"""Draws the street map the people of Reece find their way by (reece_streets.js), from the town as it stands.

    python tools/reece/streetmap.py WORLD_FOLDER [SERVER_LOG]

Save the world first. Writes kubejs/data/fotf/reece/streets.json: {"spots": [[x, y, z], ...], "ways": [[a, b, cost], ...]}.
A spot is a place to stand: every few steps along whatever is paved, and one outside each door. A way joins two spots
that are next to each other on foot; ground that isn't paved counts for more, so people keep to the streets.
Then load it on the server, run `/kubejs custom_command reece_streets`, which has the game try every way, and run this again
with the KubeJS server log: it leaves out the ways the log says are shut. Do the same again when streets have been moved. What is built in the way in between, they find out by themselves.
"""
import heapq
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seams")]
import crew  # noqa: E402
import survey  # noqa: E402

OUT = HERE.parent.parent / "kubejs/data/fotf/reece/streets.json"
AREA = (3240, -4250, 3655, -4040)
APART = 11  # steps between spots along a street
PASS = ("torch", "sign", "button", "pressure_plate", "rail", "vine", "air", "petals", "sprout", "moss_carpet", "bunting", "sapling", "allium",
        "cornflower", "lily_of_the_valley", "rose", "peony", "lilac", "violet", "snow")


class Walk(crew.Walk):
    def name(self, x, y, z):
        return self.world.name(x, y, z).split(":")[-1]

    def door(self, x, y, z):
        return all(self.name(x, y + j, z).endswith("_door") and "iron" not in self.name(x, y + j, z) for j in (0, 1))

    def stand(self, x, y, z):
        if (x, y, z) not in self.seen and super().stand(x, y, z) == 0:
            free = lambda n: n in ("fern", "large_fern", "tall_grass", "grass", "dandelion", "poppy") or any(n == w or n.endswith("_" + w) for w in PASS)
            under = self.name(x, y - 1, z)
            firm = not free(under) and not any(w in under for w in ("water", "fence", "wall", "leaves", "lantern", "farmland", "door", "chain", "lava", "sign",
                                                                    "campfire", "carpet", "shutter", "flower", "pot", "chair", "table", "bench"))
            if self.door(x, y, z) or firm and free(self.name(x, y, z)) and free(self.name(x, y + 1, z)):
                self.seen[x, y, z] = 1 if any(w in under for w in crew.STREETS) else 5
        return self.seen[x, y, z]

    def steps(self, p):
        for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for j in (0, 1, -1):
                n = (p[0] + i, p[1] + j, p[2] + k)
                if AREA[0] <= n[0] < AREA[2] and AREA[1] <= n[2] < AREA[3] and self.stand(*n):
                    yield n


def reach(walk, sources, most=1e9):
    """{cell: (cost, which source, the cell before)}"""
    best, queue = {}, [(0, n, p, None) for n, p in enumerate(sources)]
    while queue:
        cost, n, p, before = heapq.heappop(queue)
        if p in best:
            continue
        best[p] = (cost, n, before)
        for q in walk.steps(p):
            if q not in best and cost + walk.stand(*q) <= most:
                heapq.heappush(queue, (cost + walk.stand(*q), n, q, p))
    return best


def main():
    survey.WORLD = Path(sys.argv[1])
    roster = json.loads(crew.ROSTER.read_text(encoding="utf-8"))
    walk = Walk(survey.World())
    start = next(tuple(s["door"]) for s in roster["stores"] if s["id"] == "market")
    town = reach(walk, [start])
    paved = [p for p in town if walk.stand(*p) == 1]
    print(len(town), "places to stand,", len(paved), "of them paved")
    spots, near = [], set()

    def add(p, most):
        spots.append(p)
        near.update(reach(walk, [p], most))

    # outside each door first: whichever side is nearer to the market
    doors = {}
    for p in town:
        if walk.door(*p):
            out = town[p][2]
            while out and walk.door(*out):
                out = town[out][2]
            if out:
                doors[p] = out
    for p, out in sorted(doors.items(), key=lambda d: town[d[0]][0]):
        if all(abs(out[0] - s[0]) + abs(out[2] - s[2]) > 2 or abs(out[1] - s[1]) > 2 for s in spots):
            add(out, 4)
    at_doors = len(spots)
    # then along the streets, the middle of them first
    wide = lambda p: -sum((p[0] + i, p[1] + j, p[2] + k) in town and walk.stand(p[0] + i, p[1] + j, p[2] + k) == 1 for i in range(-2, 3) for k in range(-2, 3) for j in (-1, 0, 1))
    for p in sorted(paved, key=lambda p: (wide(p), town[p][0])):
        if p not in near:
            add(p, APART)
    whose, ways = reach(walk, spots), {}
    for p, (cost, n, _) in whose.items():
        for q in walk.steps(p):
            other = whose.get(q)
            if other and other[1] != n:
                pair = (min(n, other[1]), max(n, other[1]))
                ways[pair] = min(ways.get(pair, 1e9), cost + other[0] + walk.stand(*q))
    if len(sys.argv) > 2:
        place = r"(-?\d+) (-?\d+) (-?\d+)"
        log = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace")
        shut = {(tuple(map(int, m[:3])), tuple(map(int, m[3:]))) for m in re.findall(rf"shut: \d+ \d+ \({place} to {place}\)", log)}
        ways = {(a, b): c for (a, b), c in ways.items() if (spots[a], spots[b]) not in shut}
        found, queue = {0}, [0]
        for n in queue:
            new = {b if a == n else a for a, b in ways if n in (a, b)} - found
            found |= new
            queue += new
        print(len(shut), "shut;", len(spots) - len(found), "spots cut off:", *[spots[n] for n in range(len(spots)) if n not in found])
    OUT.write_text(json.dumps({"spots": spots, "ways": [[a, b, c] for (a, b), c in sorted(ways.items())]}, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(at_doors, "doors,", len(spots), "spots,", len(ways), "ways, longest", max(ways.values()))


if __name__ == "__main__":
    main()
