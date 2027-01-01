"""Plans the ways the rowing boats and the ferry of Reece take over the lake (reece_boats.js, reece_ferry.js), from the town as
it stands.

    python tools/reece/waterways.py WORLD_FOLDER

Save the world first. Writes kubejs/data/fotf/reece/boats.json:
  berths  where a boat lies: {"name", "jetty", "at": [x, z, yaw], "stand": [x, y, z] to get in and out}; "guest": for a boat from elsewhere
  spots   places out on the water to row to
  ways    {"from to": [[x, z], ...]} between any two of those, one direction; the corners only
  ship    the same for the ferry, which needs more room: {"berths": {name: {"at", "off", "stand"}}, "ways"}; "off" is where it turns,
          clear of the jetty; "places", if any, are where they stand on it. The first berth is where it lies when it isn't sailing.
"""
import heapq
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seams")]
import survey  # noqa: E402

OUT = HERE.parent.parent / "kubejs/data/fotf/reece/boats.json"
AREA = (3340, -4128, 3560, -3985)
LEVEL = 62  # the top layer of water
BERTHS = [
    {"name": "dock 1", "jetty": "dock", "at": [3413.5, -4051.8, 90], "stand": [3415, 63, -4050]},
    {"name": "dock 2", "jetty": "dock", "at": [3418.9, -4047.5, 180], "stand": [3416, 63, -4048]},
    {"name": "dock 3", "jetty": "dock", "at": [3419.2, -4051.2, 180], "stand": [3416, 63, -4050], "guest": True},
    {"name": "landing 1", "jetty": "landing", "at": [3424.1, -4061.5, 0], "stand": [3426, 63, -4062]},
    {"name": "landing 2", "jetty": "landing", "at": [3431.5, -4061.5, 0], "stand": [3428, 63, -4062]},
    {"name": "landing 3", "jetty": "landing", "at": [3439.0, -4061.5, 0], "stand": [3436, 63, -4062]},
    {"name": "landing 4", "jetty": "landing", "at": [3427.5, -4056.2, 90], "stand": [3427, 63, -4060], "guest": True},
    {"name": "landing 5", "jetty": "landing", "at": [3435.5, -4056.2, 90], "stand": [3435, 63, -4060]},
    {"name": "tavern 1", "jetty": "tavern", "at": [3469.0, -4099.5, 0], "stand": [3470, 63, -4100]},
    {"name": "tavern 2", "jetty": "tavern", "at": [3474.0, -4099.5, 0], "stand": [3472, 63, -4100]},
]
SHIP_BERTHS = {  # along the ends of the jetties; the landing's is the one Dylan built for it
    "landing": {"at": [3446.6, -4068.5, 180], "off": [3453.5, -4068.5], "stand": [3441, 63, -4069],
                "places": [[3441.5, -4068.5], [3442.6, -4068.5], [3441.5, -4069.5], [3442.6, -4069.5]]},
    "tavern": {"at": [3471.5, -4096.4, 270], "off": [3471.5, -4089.5], "stand": [3471, 63, -4099]},
}
SHIP_LONG, SHIP_HIGH = 5, 10  # half the length, the height of the mast (a cog)
SPOTS = {"north bay": (3440, -4113), "narrows": (3455, -4093), "mid lake": (3462, -4070), "off the lawn": (3398, -4052), "west cove": (3372, -4046), "point": (3382, -4022),
         "south water": (3425, -4012), "deep water": (3455, -4035), "east shore": (3490, -4060), "far reach": (3500, -4025)}


CELL = lambda p: (int(p[0] // 1), int(p[1] // 1))


class Water:
    """where a boat can go: open water with this much air over it, this far from the shore"""

    def __init__(self, world, high, least, most, blocked=()):
        self.open = {(x, z) for x in range(AREA[0], AREA[2]) for z in range(AREA[1], AREA[3])
                     if world.name(x, LEVEL, z) == "minecraft:water" and all(world.name(x, LEVEL + j, z) == "minecraft:air" for j in range(1, high + 1))} - set(blocked)
        ring = lambda c, r: any((c[0] + i, c[1] + k) not in self.open for i in range(-r, r + 1) for k in range(-r, r + 1))
        self.room = {c: next((r - 1 for r in range(1, most + 1) if ring(c, r)), most) for c in self.open}
        self.least, self.most = least, most

    def way(self, a, b, near):
        """from cell to cell; the two ends may lie close to a jetty"""
        ok = lambda c: self.room.get(c, 0) >= self.least or c in self.open and min(abs(c[0] - e[0]) + abs(c[1] - e[1]) for e in (a, b)) <= near
        best, came, queue = {a: 0}, {a: None}, [(0, a)]
        while queue:
            _, p = heapq.heappop(queue)
            if p == b:
                out = []
                while p:
                    out.append(p)
                    p = came[p]
                return self.corners(out[::-1], ok)
            for i in (-1, 0, 1):
                for k in (-1, 0, 1):
                    q = (p[0] + i, p[1] + k)
                    if (i or k) and ok(q) and ok((p[0] + i, p[1])) and ok((p[0], p[1] + k)):
                        cost = best[p] + (i * i + k * k) ** .5 * (1 + 2 * (self.most - self.room[q]))
                        if cost < best.get(q, 1e9):
                            best[q], came[q] = cost, p
                            heapq.heappush(queue, (cost + ((q[0] - b[0]) ** 2 + (q[1] - b[1]) ** 2) ** .5, q))
        raise SystemExit(f"no way over the water from {a} to {b}")

    @staticmethod
    def corners(line, ok):
        """as few points as the clear water allows, without the two ends"""
        def clear(p, q):
            n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) * 2) + 1
            return all(ok((round(p[0] + (q[0] - p[0]) * t / n), round(p[1] + (q[1] - p[1]) * t / n))) for t in range(n + 1))
        out, n = [line[0]], 0
        while n < len(line) - 1:
            n = next(m for m in range(len(line) - 1, n, -1) if clear(line[n], line[m]))
            out.append(line[n])
        return [[x + .5, z + .5] for x, z in out[1:-1]]


def lying(at, half, side):
    """the cells under a ship there: this far fore and aft, and to either side"""
    x, z = CELL(at)
    long, wide = range(-half, half), range(-side, side + 1)
    return [(x + i, z + k) for i in long for k in wide] if at[2] % 180 == 90 else [(x + k, z + i) for i in long for k in wide]


def main():
    survey.WORLD = Path(sys.argv[1])
    world = survey.World()
    moored = {c for b in SHIP_BERTHS.values() for c in lying(b["at"], 4, 1)}
    small, large = Water(world, 3, 1, 3, moored), Water(world, SHIP_HIGH, 3, 6)
    stands = [(b["name"], b["stand"]) for b in BERTHS] + [(n, b["stand"]) for n, b in SHIP_BERTHS.items()]
    for name, (x, y, z) in stands:
        assert world.name(x, y, z) == world.name(x, y + 1, z) == "minecraft:air" != world.name(x, y - 1, z), (name, "can't stand there")
    for b in BERTHS:
        assert CELL(b["at"]) in small.open, (b, "not on water")
    for name, b in SHIP_BERTHS.items():
        (x, z), (x2, z2) = b["at"][:2], b["off"]
        for n in range(21):  # all the way from the jetty to where it turns
            for c in lying([x + (x2 - x) * n / 20, z + (z2 - z) * n / 20, b["at"][2]], SHIP_LONG, 1):
                assert c in large.open, (name, "the ferry doesn't fit", c)
        assert large.room[CELL(b["off"])] >= large.least, (name, "no room to turn")
    for name, p in SPOTS.items():
        assert small.room.get(p, 0) >= 2, (name, "not open water")
    ends = {**{b["name"]: CELL(b["at"]) for b in BERTHS}, **SPOTS}
    names, ways = list(ends), {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a.split()[0] == b.split()[0] and a[-1].isdigit() and b[-1].isdigit():
                continue  # the same jetty
            ways[f"{a} > {b}"] = small.way(ends[a], ends[b], 3)
    roomy = {n: p for n, p in SPOTS.items() if large.room.get(p, 0) >= large.least}
    ends, sailing = {**{n: CELL(b["off"]) for n, b in SHIP_BERTHS.items()}, **roomy}, {}
    names = list(ends)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sailing[f"{a} > {b}"] = large.way(ends[a], ends[b], 2)
    middle = lambda spots: {n: [x + .5, z + .5] for n, (x, z) in spots.items()}
    OUT.write_text(json.dumps({"berths": BERTHS, "spots": middle(SPOTS), "ways": ways, "ship": {"berths": SHIP_BERTHS, "spots": middle(roomy), "ways": sailing}},
                              separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(len(BERTHS), "berths,", len(SPOTS), "spots,", len(ways), "ways, most corners", max(map(len, ways.values())))
    print("ferry:", len(SHIP_BERTHS), "berths,", ", ".join(roomy), "-", len(sailing), "ways, most corners", max(map(len, sailing.values())))


if __name__ == "__main__":
    main()
