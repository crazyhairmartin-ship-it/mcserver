"""Trees the building work cut into come out whole, and whole ones, copied from nearby, go where there is room for them.
Used by town.py, once everything else stands."""
from collections import Counter, deque

import survey
from draft import DIRS, noise, short

AIR = "minecraft:air"
AROUND = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if i or j or k]
SIX = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
LOW, HIGH = 60, 135


def leafy(name):
    return short(name).endswith("leaves")


def stand(town, pieces, margin=12):
    """every tree near the town as it grew: [{"logs": {...}, "leaves": {...}}], and the leaves that belong to none"""
    from town import is_wood, soft
    world, touched = town.land.world, {(x, z) for x, y, z in town.land.new if y > 58}
    columns = {(x + i, z + k) for x, z in touched for i in (-margin, 0, margin) for k in (-margin, 0, margin)} | touched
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
    return [t for t in trees if t["logs"] and (len(t["leaves"]) > 5 or any(p in town.land.new for p in t["leaves"]))], set(leaves) - set(of)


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
        if t["lost"] or len(t["leaves"]) < 18:
            continue
        x, y, z = min(t["logs"], key=lambda p: p[1])
        feet = [p for p in t["logs"] if p[1] == y]
        cells = sorted(t["logs"] | t["leaves"])
        wide = max(max(abs(a - x), abs(c - z)) for a, _, c in cells)
        tall = max(b for _, b, _ in cells) - y
        kinds = Counter(short(land.at(*p)) for p in t["leaves"])
        if len(feet) > 1 or land.ground(x, z) != y - 1 or wide > 4 or not 5 <= tall <= 16 or len(kinds) > 1:
            continue
        if min(b for _, b, _ in t["leaves"]) < y + 1 and wide > 2:
            continue
        drawn = [((a - x, b - y, c - z), join(*land.world.block(a, b, c))) for a, b, c in cells]
        out.setdefault(next(iter(kinds)), []).append((noise(x, y, z), wide, drawn))
    return {k: [(w, d) for _, w, d in sorted(v, key=lambda e: e[0])[:10]] for k, v in sorted(out.items())}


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
            some = kinds[names[n]]
            for turn in range(3):
                wide, drawn = some[int(noise(x, turn, z, 23) * len(some))]
                cells = [((x + a, g + 1 + b, z + c), s) for (a, b, c), s in drawn]
                free = lambda q: land.at(*q) in survey.AIR or is_plant(land.at(*q)) and not leafy(land.at(*q))
                if all(free(q) and free((q[0] + i, q[1], q[2] + k)) for q, _ in cells for i, k in ((0, 0), *DIRS.values())) and \
                        not any((q[0], q[2]) in town.streets and q[1] < town.streets[q[0], q[2]] + 5 for q, _ in cells) and natural(land.at(x, g, z)):
                    for q, s in cells:
                        land.put(*q, s)
                    planted.append((x, z))
                    done = True
                    break
            if done:
                break
    return planted


def tend(town, pieces):
    trees, orphans = stand(town, pieces)
    where, floating = clear_broken(town, trees, orphans)
    kinds = patterns(town, trees)
    new = plant(town, trees, where, kinds)
    print("trees", len(trees), "broken ones cleared", len(where), "leaves without a tree", floating, "patterns", {k: len(v) for k, v in kinds.items()}, "planted", len(new))
    town.planted = new
    return new
