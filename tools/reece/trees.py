"""Trees the building work cut into come out whole, and whole ones, copied from nearby, go where there is room for them.
Used by town.py, once everything else stands."""
import gzip
import json
from collections import Counter, deque
from pathlib import Path

import survey
from draft import DIRS, noise, short

AIR = "minecraft:air"
AROUND = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if i or j or k]
SIX = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
LOW, HIGH = 60, 135
BOOK = Path(__file__).parent / "tree_templates.json.gz"  # whole trees from the forest round Reece; delete it to collect them anew
SORTS = ("cypress_leaves", "oak_leaves", "small_oak_leaves")


def leafy(name):
    return short(name).endswith("leaves")


def stand(town, pieces, margin=12, wild=None):
    """every tree near the town as it grew: [{"logs": {...}, "leaves": {...}}], and the leaves that belong to none"""
    from town import is_wood, soft
    world, touched = town.land.world, {(x, z) for x, y, z in town.land.new if y > 58}
    columns = wild or {(x + i, z + k) for x, z in touched for i in (-margin, 0, margin) for k in (-margin, 0, margin)} | touched
    houses = [b for name, b in pieces if not name.startswith(("roads", "deco/lamp"))]
    inside = {(x, z) for x0, _, z0, x1, _, z1 in houses for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}
    logs, leaves = {}, {}
    for x, z in columns:
        for y in range(LOW, HIGH):
            name = world.name(x, y, z)
            if name in survey.AIR:
                continue
            if leafy(name):
                leaves[x, y, z] = name
            elif is_wood(name) and (x, z) not in inside:
                logs[x, y, z] = name
    trees, of, left = [], {}, set(logs)
    while left:
        trunk = [left.pop()]
        for x, y, z in trunk:
            for i, j, k in AROUND:
                q = (x + i, y + j, z + k)
                if q in left:
                    left.remove(q)
                    trunk.append(q)
        for p in trunk:
            of[p] = len(trees)
        trees.append({"logs": set(trunk), "leaves": set()})
    queue = deque((p, 0) for p in sorted(of))
    while queue:  # a leaf belongs to the wood it is nearest to
        (x, y, z), far = queue.popleft()
        for i, j, k in SIX if far else AROUND:
            q = (x + i, y + j, z + k)
            if q in leaves and q not in of and far < 7:
                of[q] = of[x, y, z]
                trees[of[q]]["leaves"].add(q)
                queue.append((q, far + 1))
    # a big oak's outer branches touch its trunk only through leaves: they go with the tree they reach first
    for n, t in enumerate(trees):
        x, y, z = min(t["logs"], key=lambda p: p[1])
        if not (soft(world.name(x, y - 1, z)) or is_wood(world.name(x, y - 1, z))):
            continue
        cells, queue, home = set(t["logs"]), deque((p, 0) for p in sorted(t["logs"])), None
        while queue and home is None:
            (x, y, z), far = queue.popleft()
            for i, j, k in AROUND:
                q = (x + i, y + j, z + k)
                if q in cells or q not in of:
                    continue
                if of[q] != n and trees[of[q]]["logs"]:
                    home = of[q]
                    break
                if far < 9:
                    cells.add(q)
                    queue.append((q, far + 1))
        if home is not None:
            for kind in ("logs", "leaves"):
                for q in t[kind]:
                    of[q] = home
                trees[home][kind] |= t[kind]
                t[kind] = set()
    for n, t in enumerate(trees):  # crowns grown into another one: where one ends and the next begins is a guess
        t["shared"] = sum(any(of.get((x + i, y + j, z + k), n) != n or (x + i, z + k) not in columns for i, j, k in SIX) for x, y, z in t["leaves"])
        t["lost"] = 0
    return [t for t in trees if t["logs"] and (len(t["leaves"]) > 5 or any(p in town.land.new for p in t["leaves"]))], set(leaves) - set(of)


def wild(town, pieces, out=160):
    """the forest round the town, for more trees to copy than grow in it"""
    touched = {(x, z) for x, y, z in town.land.new if y > 58}
    near = {(x + i, z + k) for x, z in touched for i in range(-16, 17, 4) for k in range(-16, 17, 4)}
    xs, zs = [x for x, _ in touched], [z for _, z in touched]
    ring = {(x, z) for x in range(min(xs) - out, max(xs) + out) for z in range(min(zs) - out, max(zs) + out)} - near
    return stand(town, pieces, wild=ring)[0]


class Nursery:
    """hands out trees to copy: each as seldom as the next, turned at random"""

    def __init__(self, some):
        self.some, self.used = some, Counter()

    def pick(self, x, z, n):
        order = sorted(range(len(self.some)), key=lambda i: (self.used[i], noise(x + i, n, z, 41)))
        return order[n % len(order)]

    def turned(self, i, x, z):
        from town import turn
        r = int(noise(x, 3, z, 51) * 4)
        flip = noise(x, 4, z, 52) < .5 and not any("facing" in s for _, s in self.some[i])
        side = [lambda a, c: (a, c), lambda a, c: (-c, a), lambda a, c: (-a, -c), lambda a, c: (c, -a)][r]
        way = lambda a, c: side(-a if flip else a, c)
        return [((way(a, c)[0], b, way(a, c)[1]), turn(s, r)) for (a, b, c), s in self.some[i]]


def clear_broken(town, trees, orphans):
    """takes out what is left of every tree that lost a limb, and crowns that hang in the air: [where the trunks stood]"""
    land, where = town.land, []
    woods = [p["box"] for p in town.plan["places"] if p["kind"] == "wood"]
    for t in trees:
        cells = t["logs"] | t["leaves"]
        lost = {p for p in cells if p in land.new}
        t["lost"] = len(lost)
        if not lost:
            continue
        foot = min(t["logs"], key=lambda p: p[1])
        wood = any(p in t["logs"] for p in lost)
        if not wood and len(lost) < max(5, len(cells) * .05):
            continue
        rest = cells - lost
        for p in rest:
            land.put(*p, AIR)
        t["gone"] = True
        if rest:
            where.append(foot)
        for x, z in {(x, z) for x, y, z in t["logs"] if land.at(x, y - 1, z) == "minecraft:dirt"}:  # the bare spot under the trunk
            g = land.ground(x, z)
            near = Counter(short(land.at(x + i, land.ground(x + i, z + k), z + k)) for i, k in DIRS.values())
            turf = next((n for n, _ in near.most_common() if n in ("grass_block", "podzol")), None)
            if turf and short(land.at(x, g, z)) == "dirt":
                land.put(x, g, z, "minecraft:" + turf)
    floating, left = 0, set(orphans)
    while left:
        part = [left.pop()]
        for x, y, z in part:
            for i, j, k in AROUND:
                q = (x + i, y + j, z + k)
                if q in left:
                    left.remove(q)
                    part.append(q)
        if any(y - land.ground(x, z) <= 1 for x, y, z in part):
            continue  # a bush
        for p in part:
            if p not in land.new:
                land.put(*p, AIR)
                floating += 1
    for t in trees:  # what hung on them
        if t.get("gone"):
            for x, y, z in t["logs"] | t["leaves"]:
                for i, j, k in SIX:
                    for down in range(12):
                        q = (x + i, y + j - down, z + k)
                        if q in land.new or not any(w in land.at(*q) for w in ("vine", "lichen", "cocoa", "hanging_moss")):
                            break
                        land.put(*q, AIR)
    return where, floating


def patterns(town, trees):
    """whole trees worth copying: {kind of leaves: [[((x, y, z) from the foot, state)]]}"""
    from town import join
    land, out = town.land, {}
    for t in trees:
        if t["lost"] or t["shared"] or len(t["leaves"]) < 18:
            continue
        x, y, z = min(t["logs"], key=lambda p: p[1])
        feet = [p for p in t["logs"] if p[1] == y]
        cells = sorted(t["logs"] | t["leaves"])
        wide = max(max(abs(a - x), abs(c - z)) for a, _, c in cells)
        tall = max(b for _, b, _ in cells) - y
        kinds = Counter(short(land.at(*p)) for p in t["leaves"])
        if len(feet) > 1 or land.ground(x, z) != y - 1 or wide > 4 or not 8 <= tall <= 18 or len(kinds) > 1:
            continue
        if min(b for _, b, _ in t["leaves"]) < y + 1 and wide > 2:
            continue
        drawn = [((a - x, b - y, c - z), join(*land.world.block(a, b, c))) for a, b, c in cells]
        out.setdefault(next(iter(kinds)), []).append((noise(x, y, z), wide, drawn))
    return {k: [(w, d) for _, w, d in sorted(v, key=lambda e: e[0])[:60]] for k, v in sorted(out.items())}


def plant(town, trees, where, kinds, apart=6):
    """as many whole trees as went, on lawns with room for the crown: near where one stood if possible"""
    from town import is_plant, natural
    land = town.land
    shut = set(town.streets) | set(town.taken) | set(town.open) | set(land.keep)
    for p in town.plan["places"]:
        x0, z0, w, d = p["box"]
        if p["kind"] in ("field", "wood", "past", "stall"):
            shut |= {(x, z) for x in range(x0 - 1, x0 + w + 1) for z in range(z0 - 1, z0 + d + 1)}
    trunks = {(x, z) for t in trees if not t.get("gone") for x, y, z in t["logs"]}
    tight = lambda x, z, r, cells: any((x + i, z + k) in cells for i in range(-r, r + 1) for k in range(-r, r + 1))
    spots = sorted({(x + i, z + k) for x, _, z in where for i in range(-14, 15) for k in range(-14, 15)}, key=lambda c: noise(c[0], 0, c[1], 21))
    planted, names, want = [], list(kinds), len(where)
    beds = {k: Nursery([d for _, d in v]) for k, v in kinds.items()}
    for x, z in spots:
        if len(planted) >= want:
            break
        if any(abs(x - a) + abs(z - c) < apart for a, c in planted) or tight(x, z, 2, shut) or tight(x, z, 3, trunks):
            continue
        g = land.ground(x, z)
        if short(land.at(x, g, z)) not in ("grass_block", "podzol", "dirt", "coarse_dirt") or land.built(x, z) or \
                any(abs(land.ground(x + i, z + k) - g) > 1 for i in (-1, 0, 1) for k in (-1, 0, 1)):
            continue
        # the same sorts as grow round here, a slim cypress where a wide crown won't fit
        order = sorted(range(len(names)), key=lambda n: noise(x, n, z, 22) * {"oak_leaves": 1, "cypress_leaves": .8, "small_oak_leaves": .9}.get(names[n], 1.6))
        done = False
        for n in order:
            bed = beds[names[n]]
            for go in range(4):
                i = bed.pick(x, z, go)
                drawn = bed.turned(i, x, z)
                cells = [((x + a, g + 1 + b, z + c), s) for (a, b, c), s in drawn]
                free = lambda q: land.at(*q) in survey.AIR or is_plant(land.at(*q)) and not leafy(land.at(*q))
                if all(free(q) and free((q[0] + i, q[1], q[2] + k)) for q, _ in cells for i, k in ((0, 0), *DIRS.values())) and \
                        not any((q[0], q[2]) in town.streets and q[1] < town.streets[q[0], q[2]] + 5 for q, _ in cells) and natural(land.at(x, g, z)):
                    for q, s in cells:
                        land.put(*q, s)
                    planted.append((x, z))
                    bed.used[i] += 1
                    done = True
                    break
            if done:
                break
    return planted


def collect(town, pieces):
    """({kind of leaves: [(how wide, tree)]}, [(how wide, tall broad tree)]) to copy from"""
    if not BOOK.exists():
        grown = wild(town, pieces)
        kinds = {k: v for k, v in patterns(town, grown).items() if k in SORTS}
        big = giants(town, grown)
        states = sorted({s for v in (*kinds.values(), big) for _, d in v for _, s in d})
        flat = lambda v: [[w, [n for (a, b, c), s in d for n in (a, b, c, states.index(s))]] for w, d in v]
        text = json.dumps({"states": states, "kinds": {k: flat(v) for k, v in kinds.items()}, "big": flat(big)}, separators=(",", ":"))
        BOOK.write_bytes(gzip.compress(text.encode(), mtime=0))
    book = json.loads(gzip.decompress(BOOK.read_bytes()))
    trees = lambda v: [(w, [((n[i], n[i + 1], n[i + 2]), book["states"][n[i + 3]]) for i in range(0, len(n), 4)]) for w, n in v]
    return {k: trees(v) for k, v in book["kinds"].items()}, trees(book["big"])


def giants(town, trees):
    """the tall broad trees that grew here, for open ground: [(how wide, [((x, y, z) from the foot, state)])]"""
    from town import join
    land, out = town.land, []
    for t in trees:
        if t["lost"] or t["shared"] > len(t["leaves"]) * .05 or len(t["leaves"]) < 60:
            continue
        x, y, z = min(t["logs"], key=lambda p: p[1])
        cells = sorted(t["logs"] | t["leaves"])
        wide = max(max(abs(a - x), abs(c - z)) for a, _, c in cells)
        tall = max(b for _, b, _ in cells) - y
        if sum(p[1] == y for p in t["logs"]) > 1 or land.ground(x, z) != y - 1 or wide > 8 or not 14 <= tall <= 26 or \
                min(b for _, b, _ in t["leaves"]) < y + 4:
            continue
        if not {short(land.at(*p)) for p in t["leaves"]} <= {*SORTS, "dark_oak_leaves"}:
            continue  # from another biome
        around = lambda p, some: sum((p[0] + i, p[1] + j, p[2] + k) in some for i, j, k in AROUND)
        whole = set(cells) - {p for p in t["logs"] if not around(p, t["logs"]) and around(p, t["leaves"]) < 5}
        seen = [(x, y, z)]  # without the twigs that stick out by themselves
        whole.discard(seen[0])
        for a, b, c in seen:
            for i, j, k in AROUND:
                if (q := (a + i, b + j, c + k)) in whole:
                    whole.remove(q)
                    seen.append(q)
        out.append((noise(x, y, z, 24), wide, [((a - x, b - y, c - z), join(*land.world.block(a, b, c))) for a, b, c in sorted(seen)]))
    return [(w, d) for _, w, d in sorted(out, key=lambda e: e[0])[:90]]


def taller(drawn, by):
    """the same tree with a longer trunk: a cypress grows in its middle, any other under its crown"""
    layers = {}
    for (a, b, c), s in drawn:
        layers.setdefault(b, []).append((a, c, s))
    bare = [b for b, row in layers.items() if len(row) == 1 and row[0][:2] == (0, 0) and is_log(row[0][2]) and b > 0 and b < max(layers) / 2]
    middle = max(layers) // 2
    at = max(bare) if bare else middle if "cypress" in str(layers[middle]) else None
    if at is None or not any(a == c == 0 and is_log(s) for a, c, s in layers[at]):
        return drawn
    return [((a, b + by if b > at else b, c), s) for (a, b, c), s in drawn] + [((a, at + n, c), s) for n in range(1, by + 1) for a, c, s in layers[at]]


def is_log(state):
    return short(state.split("[")[0]).endswith("_log")


def forest(town, trees, broad, kinds, planted):
    """a Mediterranean wood all through the town: rows of cypresses along the streets, tall oaks where there is room, high-stemmed trees between"""
    from town import STREET, is_plant
    land, plan = town.land, town.plan
    big = Nursery([d for _, d in broad])
    slim = Nursery([d for w, d in kinds.get("cypress_leaves", []) if w <= 2])
    small = Nursery([d for k in ("small_oak_leaves", "oak_leaves") for w, d in kinds.get(k, []) if w <= 3])
    shut = set(town.streets) | set(town.open) | set(land.keep)
    for p in plan["places"]:
        x0, z0, w, d = p["box"]
        if p["kind"] in ("field", "wood", "past", "stall") or p.get("hill") or p["name"] in ("Statue", "Picnic lawn", "Fountain", "Well"):
            more = 3 if p.get("hill") else 1
            shut |= {(x, z) for x in range(x0 - more, x0 + w + more) for z in range(z0 - more, z0 + d + more)}
    shut |= {(x, z) for x in range(3303, 3327) for z in range(-4144, -4118)}  # Mother Rue's stump, being shaped by hand
    yards = shut  # slim trees may stand in the yard of a house, broad ones keep clear of it
    lawns = shut | set(town.taken)
    touched = {(x, z) for x, y, z in land.new if y > 58}
    spots = {(x + i, z + k) for x, z in touched for i in range(-14, 15) for k in range(-14, 15) if (i % 7, k % 7) == (0, 0)} | touched
    near = {}  # how far to the nearest street, up to 6
    queue = deque((c, 0) for c in town.streets)
    near.update({c: 0 for c in town.streets})
    while queue:
        (x, z), far = queue.popleft()
        for i, k in DIRS.values():
            if (n := (x + i, z + k)) not in near and far < 6:
                near[n] = far + 1
                queue.append((n, far + 1))
    trunks = {(x, z) for t in trees if not t.get("gone") for x, y, z in t["logs"]} | set(planted)
    done, high = Counter(), []
    free = lambda q: land.at(*q) in survey.AIR or is_plant(land.at(*q)) and not leafy(land.at(*q))
    loose = lambda q: free(q) or leafy(land.at(*q))

    def fits(x, z, drawn, shut):
        g = land.ground(x, z)
        cells = [((x + a, g + 1 + b, z + c), s) for (a, b, c), s in drawn]
        for (a, b, c), _ in cells:
            if not free((a, b, c)) or (a, c) in town.streets and b < town.streets[a, c] + 6 or (a, c) in shut and b < land.ground(a, c) + 5 or \
                    not all(loose((a + i, b, c + k)) for i, k in DIRS.values()) or not loose((a, b - 1, c)) and b - 1 != land.ground(a, c):
                return None
        return cells

    def door(x, z, g):
        return any("_door" in land.at(x + i, g + j, z + k) or "sign" in land.at(x + i, g + j, z + k) for i in range(-3, 4) for k in range(-3, 4) for j in (0, 1, 2, 3))

    def grow(what, order, apart, room, bed, stretch, shut):
        for x, z in order:
            if (x, z) in shut or any((x + i, z + k) in shut for i in range(-room, room + 1) for k in range(-room, room + 1)):
                continue
            if any((x + i, z + k) in trunks for i in range(-apart, apart + 1) for k in range(-apart, apart + 1) if abs(i) + abs(k) < apart * 1.5):
                continue
            g = land.ground(x, z)
            if g < 62 or short(land.at(x, g, z)) not in ("grass_block", "podzol", "dirt", "coarse_dirt") or land.built(x, z) or \
                    any(abs(land.ground(x + i, z + k) - g) > 2 or short(land.at(x + i, land.ground(x + i, z + k), z + k)) in STREET for i in (-1, 0, 1) for k in (-1, 0, 1)):
                continue
            if door(x, z, g):
                continue
            for n in range(5):
                i = bed.pick(x, z, n)
                cells = fits(x, z, taller(bed.turned(i, x, z), stretch(x, z, n)), shut)
                if cells:
                    for q, s in cells:
                        land.put(*q, s)
                    trunks.add((x, z))
                    bed.used[i] += 1
                    done[what] += 1
                    high.append(max(q[1] for q, _ in cells) - g)
                    break

    mixed = lambda salt: sorted(spots, key=lambda c: noise(c[0], 0, c[1], salt))
    some = lambda most: lambda x, z, n: int(noise(x, 7, z, 42) * (most + 1)) if n < 3 else 0
    groves = [c for c in mixed(48) if noise(c[0] // 7, 3, c[1] // 7, 49) < .5]
    grow("cypresses by the street", [c for c in sorted(spots) if near.get(c) in (2, 3)], 3, 1, slim, some(6), yards)
    grow("great oaks", mixed(43), 6, 2, big, some(2), lawns)
    grow("cypress groves", groves, 2, 1, slim, some(6), yards)
    grow("high-stemmed oaks", [c for c in mixed(44) if noise(c[0] // 9, 1, c[1] // 9, 45) < .75], 4, 1, small, lambda x, z, n: max(0, 3 + some(4)(x, z, 0) - 2 * n), yards)
    grow("cypresses", [c for c in mixed(46) if noise(c[0] // 8, 2, c[1] // 8, 47) < .85], 2, 1, slim, some(6), yards)
    most = {k: max(b.used.values(), default=0) for k, b in (("big", big), ("slim", slim), ("small", small))}
    print("forest", dict(done), "copied from", len(big.some), len(slim.some), len(small.some), "each at most", most, "heights", sorted(Counter(high).items()))


def hold(town):
    """Leaves too far from a log fall off as soon as a block beside them changes. The outer leaves of big oaks grow that far
    out, and those of a new tree lose their log for a moment if it stands in the next build function: these stay for good."""
    from town import join
    land, margin = town.land, 10
    touched = {(x, z) for x, y, z in land.new if y > 58}
    leaves, wood = {}, []
    for x, z in {(x + i, z + k) for x, z in touched for i in (-margin, -5, 0, 5, margin) for k in (-margin, -5, 0, 5, margin)} | touched:
        for y in range(LOW, HIGH + 10):
            name = land.at(x, y, z)
            if name in survey.AIR:
                continue
            if leafy(name.split("[")[0]):
                leaves[x, y, z] = None
            elif is_log(name) or name.split("[")[0].endswith("_wood"):
                wood.append((x, y, z))
    patch = lambda p: (p[0] // 48, p[2] // 48) if p in land.new else None
    far = {(p, patch(p)): 0 for p in wood}  # steps from a log, by way of what stands already and one build function
    queue = deque(far)
    while queue:
        (x, y, z), of = here = queue.popleft()
        if far[here] >= 6:
            continue
        for i, j, k in SIX:
            q = (x + i, y + j, z + k)
            if q not in leaves:
                continue
            own = patch(q)
            if of is not None and own is not None and own != of:
                continue
            n = (q, own if of is None else of)
            if n not in far:
                far[n] = far[here] + 1
                queue.append(n)
    held = {p for p, _ in far}
    loose = [p for p in leaves if p not in held]
    for p in loose:
        name, props = (land.new[p].rstrip("]").split("[") + [""])[:2] if p in land.new else (land.world.block(*p)[0], None)
        props = dict(land.world.block(*p)[1]) if props is None else dict(v.split("=") for v in props.split(",") if v)
        if props.get("persistent") != "true":
            land.put(*p, join(name, {**props, "persistent": "true"}))
    return len(loose)


def tend(town, pieces):
    trees, orphans = stand(town, pieces)
    where, floating = clear_broken(town, trees, orphans)
    kinds, big = collect(town, pieces)
    new = plant(town, trees, where, kinds)
    print("trees", len(trees), "broken ones cleared", len(where), "leaves without a tree", floating, "patterns", {k: len(v) for k, v in kinds.items()}, "planted", len(new))
    forest(town, trees, big, kinds, new)
    print("leaves held in place", hold(town))
    town.planted = new
    return new
