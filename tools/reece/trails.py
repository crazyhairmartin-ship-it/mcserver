"""Watchtowers up on the hills round Reece, and the trails that climb to them. Used by town.py, after the town itself is laid out."""
import heapq

from draft import noise, short

STEPS = ("cobblestone_stairs", "mossy_cobblestone_stairs", "stone_brick_stairs")
LAMP_EVERY = 16


def climb(town, start, h0, reach=170):
    """the easiest way from a tower's doorstep down to a street: [(x, z, height)], a step at most one block, close to the
    lie of the land and never through anything of the town's"""
    from town import DIRS, natural, soft
    land, known = town.land, {}

    def ground(c):
        """height of the ground, or None where the trail can't go"""
        if c not in known:
            g = None
            if c not in town.taken and c not in town.open and c not in land.keep and not land.built(*c):
                g = land.ground(*c)
                if short(land.at(c[0], g, c[1])) in ("water", "lava", "ice") or any(
                        (c[0], y, c[1]) in land.new and not natural(land.new[c[0], y, c[1]]) and not soft(land.new[c[0], y, c[1]]) for y in range(g - 1, g + 7)):
                    g = None
            known[c] = g
        return known[c]

    # what the trail takes along on either side must be free too
    clear = lambda c: all(ground((c[0] + i, c[1] + k)) is not None or (c[0] + i, c[1] + k) in town.streets for i in (-1, 0, 1) for k in (-1, 0, 1))
    first = (*start, h0)
    best, came, queue = {first: 0}, {first: None}, [(0, first)]
    while queue:
        cost, p = heapq.heappop(queue)
        if cost > best[p]:
            continue
        x, z, h = p
        if (x, z) in town.streets:
            out = []
            while p:
                out.append(p)
                p = came[p]
            return out[::-1]
        for i, k in DIRS.values():
            c = (x + i, z + k)
            if abs(c[0] - start[0]) + abs(c[1] - start[1]) > reach:
                continue
            if c in town.streets:
                if abs(town.streets[c] - h) > 1:
                    continue
                steps = [(town.streets[c], 0)]
            else:
                g = ground(c)
                if g is None:
                    continue
                near = abs(c[0] - start[0]) + abs(c[1] - start[1]) < 5
                steps = [(h + j, abs(h + j - g)) for j in (0, 1, -1) if abs(h + j - g) <= (6 if near else 3)]
            for y, off in steps:
                n = (*c, y)
                back = came[p]
                price = cost + 1 + .7 * off * off + .5 * abs(y - h) + (.4 if back and (x - back[0], z - back[1]) != (i, k) else 0)
                if c not in town.streets and not clear(c):
                    price += 4
                if price < best.get(n, 1e9):
                    best[n], came[n] = price, p
                    heapq.heappush(queue, (price, n))
    return None


def lay(town, way):
    """paves a trail three wide, with real stairs wherever it goes up"""
    from town import AIR, DIRS, paving
    land = town.land
    facing = {v: k for k, v in DIRS.items()}
    line, stairs = {}, {}
    for x, z, h in way:
        if (x, z) not in town.streets:
            line[x, z] = h
    for (x, z, h), (a, c, y) in zip(way, way[1:]):
        if y > h and (a, c) in line:
            stairs[a, c] = facing[a - x, c - z]
        elif y < h and (x, z) in line:
            stairs[x, z] = facing[x - a, z - c]
    beside = {}
    for (x, z), h in line.items():  # square to a flight of steps first, so its sides match; then the corners
        if (x, z) in stairs:
            i, k = DIRS[stairs[x, z]]
            for s in (-1, 1):
                beside.setdefault((x + s * k, z + s * i), (h, stairs[x, z]))
    for (x, z), h in line.items():
        for i in (-1, 0, 1):
            for k in (-1, 0, 1):
                beside.setdefault((x + i, z + k), (h, None))
    free = lambda c: c not in line and c not in town.streets and c not in town.taken and c not in town.open and c not in land.keep and not land.built(*c)
    beside = {c: v for c, v in beside.items() if free(c) and abs(land.ground(*c) - v[0]) <= 5 and short(land.at(c[0], land.ground(*c), c[1])) != "water"}
    step = lambda x, z, f: f"minecraft:{STEPS[int(noise(x, 2, z, 9) * 3)]}[facing={f}]"
    rock = "minecraft:cobblestone"
    for (x, z), h in line.items():
        land.level(x, z, h, step(x, z, stairs[x, z]) if (x, z) in stairs else paving(x, h, z), rock, head=4)
    for (x, z), (h, f) in beside.items():
        land.level(x, z, h, step(x, z, f) if f else "turf" if noise(x, 1, z, 3) < .25 else paving(x, h, z), rock, head=4)
    # the banks: no sheer walls of earth along the way
    done = set(line) | set(beside)
    for ring in (1, 2, 3):
        rim = {}
        for x, z in done:
            for i, k in DIRS.values():
                c = (x + i, z + k)
                if c not in done:
                    rim.setdefault(c, []).append(land.ground(x, z))
        for c, hs in rim.items():
            if not free(c):
                continue
            g = land.ground(*c)
            to = min(max(g, min(hs) - 1), max(hs) + 2)
            if to != g and abs(to - g) <= 6 and short(land.at(c[0], g, c[1])) != "water":
                land.level(*c, to, head=3)
        done |= set(rim)
    town.open |= set(line) | set(beside)
    # a lamp every so often, on the outside of the way
    lit = 0
    for n in range(LAMP_EVERY // 2, len(way) - 4, LAMP_EVERY):
        for m in (n, n + 1, n - 1, n + 2, n - 2, n + 3):
            if lamp(town, way, m, line, beside):
                lit += 1
                break
    return lit


def lamp(town, way, n, line, beside):
    """the village's own lamp, its arm over the trail"""
    from town import AIR
    land, (x, z, h), (a, c, _) = town.land, way[n], way[n - 1]
    i, k = z - c, x - a  # square to the way
    for s in (1, -1):
        post, arm = (x + 2 * s * i, z + 2 * s * k), (x + s * i, z + s * k)
        if arm not in beside or post in line or post in beside or post in town.taken or post in town.open or post in town.streets or \
                post in land.keep or land.built(*post) or abs(land.ground(*post) - h) > 3:
            continue
        land.level(*post, h, "minecraft:stone_bricks", "minecraft:cobblestone", head=7)
        land.put(post[0], h + 1, post[1], "minecraft:stone_brick_wall")
        for b in (2, 3, 4, 5):
            land.put(post[0], h + b, post[1], "minecraft:oak_fence")
        land.clear(*arm, h + 1, h + 7)
        land.put(arm[0], h + 5, arm[1], "minecraft:oak_fence")
        land.put(arm[0], h + 4, arm[1], "minecraft:lantern[hanging=true]")
        for p in (post, arm):
            land.put(p[0], h + 6, p[1], "minecraft:spruce_trapdoor[half=bottom]")
        town.taken.add(post)
        return True
    return False


def tower(town, place, draft):
    """a watchtower on its hill, with the trail that leads up to it"""
    from town import DIRS
    land = town.land
    site = town.building(place, draft, 2, trail=True)
    x, z, side = site["door"]
    i, k = DIRS[side]
    start = (x + i, z + k)
    way = climb(town, start, site["ground"])
    if way is None:
        raise SystemExit(f"no trail to {place['name']}")
    lit = lay(town, way)
    town.taken |= {(a, c) for a in range(site["box"][0], site["box"][0] + 7) for c in range(site["box"][1], site["box"][1] + 7)}
    site["door"], site["steps"] = [*start, side], len(way)
    site["trail"] = [[a, land.ground(a, c) + 1, c] for a, c, _ in way if (a, c) not in town.streets]
    print(place["name"], "at", site["ground"], "trail", len(way), "lamps", lit, "ends at", way[-1])
    return site
