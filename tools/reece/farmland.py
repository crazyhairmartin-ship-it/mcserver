"""Fields that run into one another, and pastures whose fences follow the hill. Used by town.py; `town` is its Town."""
import heapq
from collections import deque

import survey
from draft import DIRS, TURN, noise, short

AIR = "minecraft:air"
ROUND = [(i, k) for i in (-1, 0, 1) for k in (-1, 0, 1) if i or k]


# ---- fields ----

def fields(town, places, crops):
    """every field of the plan: 9x9 plots, terraced so that plots side by side never differ by more than one block, water in
    each middle, one hedge round each group of fields and an arch where the path comes up"""
    land = town.land
    plots = []  # [low x, low z, place, crop]
    for place in places:
        x0, z0, w, d = place["box"]
        sorts = place.get("crops") or [place["name"]]
        for a in range(w // 9):
            for c in range(d // 9):
                plots.append([x0 + 9 * a, z0 + 9 * c, place, sorts[(a * (d // 9) + c) % len(sorts)]])
    touch = lambda p, q: (abs(p[0] - q[0]) == 9 and abs(p[1] - q[1]) < 9) or (abs(p[1] - q[1]) == 9 and abs(p[0] - q[0]) < 9)
    near = {n: [m for m, q in enumerate(plots) if touch(plots[n], q)] for n in range(len(plots))}

    def wanted(x, z):
        """level with the road where one runs past, else the middle height of the ground"""
        road = [town.streets[a, c] for a in range(x - 3, x + 12) for c in range(z - 3, z + 12) if (a, c) in town.streets]
        hs = sorted(land.ground(a, c) for a in range(x, x + 9) for c in range(z, z + 9))
        return round(sum(road) / len(road)) if len(road) > 8 else hs[len(hs) // 2]
    want = [wanted(p[0], p[1]) for p in plots]

    def spread(sign):
        best, queue = {}, [(sign * h, n) for n, h in enumerate(want)]
        heapq.heapify(queue)
        while queue:
            h, n = heapq.heappop(queue)
            if n not in best:
                best[n] = h
                for m in near[n]:
                    heapq.heappush(queue, (h + 1, m))
        return {n: sign * h for n, h in best.items()}
    low, high = spread(1), spread(-1)
    level = {n: (low[n] + high[n] + 1) // 2 for n in low}

    cells = {}
    for n, (px, pz, place, crop) in enumerate(plots):
        for x in range(px, px + 9):
            for z in range(pz, pz + 9):
                cells[x, z] = n
    sites = {id(p): {"name": p["name"], "kind": "field", "box": p["box"], "plots": [], "crops": []} for p in places}
    for n, (px, pz, place, crop) in enumerate(plots):
        y, (block, ripe) = level[n], crops[crop]
        age = int(noise(px, 0, pz, 2) * 5) + 2
        for x in range(px, px + 9):
            for z in range(pz, pz + 9):
                land.level(x, z, y, None, head=5)
                land.put(x, y - 1, z, "minecraft:dirt")
                if (x, z) == (px + 4, pz + 4):
                    land.put(x, y, z, "minecraft:spruce_slab[type=bottom,waterlogged=true]")
                    continue
                land.put(x, y, z, "minecraft:farmland[moisture=7]")
                grown = min(max(age + int(noise(x, 0, z, 4) * 3) - 1, 0), 7)
                land.put(x, y + 1, z, f"{block}[age={grown * ripe // 7}]")
        site = sites[id(place)]
        site["plots"].append([px + 8, y + 1, pz])
        site["crops"].append(crop)
    free = lambda c: c not in cells and c not in town.streets and c not in town.taken and c not in land.keep and not land.built(*c)
    at = lambda c: level[cells[c]]

    # the edge: every free block round the outside, eased into the hill behind it
    edge = {}
    for (x, z) in cells:
        for i, k in ROUND:
            c = (x + i, z + k)
            if free(c):
                edge[c] = min(edge.get(c, 999), at((x, z)))
    ease(town, edge, lambda c: c in cells)
    # ways in: at most one arch to a field, none near another one
    arches = []
    for place in sorted(places, key=lambda p: -p["box"][2] * p["box"][3]):
        x0, z0, w, d = place["box"]
        best = None
        for side, line in (("south", [(x, z0 + d) for x in range(x0 + 3, x0 + w - 3)]), ("north", [(x, z0 - 1) for x in range(x0 + 3, x0 + w - 3)]),
                           ("east", [(x0 + w, z) for z in range(z0 + 3, z0 + d - 3)]), ("west", [(x0 - 1, z) for z in range(z0 + 3, z0 + d - 3)])):
            i, k = DIRS[side]
            for x, z in line:
                if not all((x + s * abs(k), z + s * abs(i)) in edge for s in (-2, -1, 0, 1, 2)):
                    continue
                if len({cells.get((x + s * abs(k) - i, z + s * abs(i) - k)) and level[cells[x + s * abs(k) - i, z + s * abs(i) - k]] for s in (-1, 0, 1)}) != 1:
                    continue
                way = town.way((x + i, z + k), avoid=cells)
                if way:
                    middle = abs(x - x0 - w // 2) + abs(z - z0 - d // 2)
                    score = len(way) * 2 + min(middle, 20) * .1
                    if best is None or score < best[0]:
                        best = (score, (x, z), side, way)
        if best and all(abs(best[1][0] - a) + abs(best[1][1] - c) > 14 for a, c in arches):
            arches.append(best[1])
            arch(town, best[1], best[2], best[3], at((best[1][0] - DIRS[best[2]][0], best[1][1] - DIRS[best[2]][1])), place, edge)
    for (x, z), y in edge.items():
        if (x, z) in town.open:
            continue
        i = int((x - 1, z) in edge or (x + 1, z) in edge) and not ((x, z - 1) in edge or (x, z + 1) in edge)
        corner = ((x - 1, z) in edge or (x + 1, z) in edge) and ((x, z - 1) in edge or (x, z + 1) in edge)
        g = land.ground(x, z)
        land.clear(x, z, g + 1, g + 5)
        land.put(x, g, z, f"minecraft:oak_log[axis={'x' if i else 'y' if corner else 'z'}]")
        land.put(x, g + 1, z, "minecraft:oak_log[axis=y]" if corner else "minecraft:oak_leaves[persistent=true]")
        if corner and noise(x, g, z, 11) < .6:
            land.put(x, g + 2, z, "minecraft:lantern" if noise(x, g, z, 11) < .3 else "minecraft:oak_slab[type=bottom]")
        town.taken.add((x, z))
    town.sites += sites.values()
    town.taken |= set(cells)
    return cells


def ease(town, edge, inside, rings=4):
    """grades the ground outwards from `edge` {cell: y}, one block of height a step"""
    land = town.land
    seen, queue = dict(edge), deque(edge)
    for (x, z), y in edge.items():
        g = land.ground(x, z)
        to = min(max(g, y), y + 1) if g >= y else y
        if to != g and short(land.at(x, g, z)) != "water":
            land.level(x, z, to)
        seen[x, z] = to
    depth = {c: 0 for c in edge}
    while queue:
        c = queue.popleft()
        if depth[c] >= rings:
            continue
        for i, k in DIRS.values():
            n = (c[0] + i, c[1] + k)
            if n in seen or inside(n) or n in town.streets or n in town.taken or n in town.open or n in land.keep or land.built(*n):
                continue
            g = land.ground(*n)
            to = min(max(g, seen[c] - 1), seen[c] + 1)
            if short(land.at(n[0], g, n[1])) == "water":
                continue
            if to != g:
                land.level(*n, to)
            seen[n], depth[n] = to, depth[c] + 1
            queue.append(n)


FIELD_NAMES = {"Wheat": "Golden Acre", "Corn": "Corn Field", "Tea and coffee": "Tea & Coffee Terraces", "Kitchen garden": "Kitchen Garden", "Barley": "Barley Rise",
               "Oats": "Oat Bank", "Vegetables": "Long Field", "Roots": "Root Field", "Flax": "Blue Flax", "Oats and barley": "Brewer's Field",
               "Strawberries": "Strawberry Patch", "Potatoes": "Potato Hill", "Greens": "Green Patch", "Tea": "Tea Garden"}


def arch(town, cell, side, way, y, place, edge):
    """two posts, a beam and a hanging sign over a three-wide way in, and the path up to it"""
    from town import sign_nbt
    land, (x, z), (i, k) = town.land, cell, DIRS[side]
    a, c = abs(k), abs(i)
    for s in (-1, 0, 1):
        p = (x + s * a, z + s * c)
        land.level(*p, y, "minecraft:dirt_path", head=7)
        town.open.add(p)
    for s in (-2, 2):
        p = (x + s * a, z + s * c)
        land.level(*p, y, "minecraft:cobblestone", head=7)
        town.open.add(p)
        for b in (1, 2, 3, 4):
            land.put(p[0], y + b, p[1], "minecraft:spruce_log[axis=y]")
        land.put(p[0], y + 6, p[1], "minecraft:lantern")
    for s in range(-3, 4):
        land.put(x + s * a, y + 5, z + s * c, f"minecraft:stripped_spruce_log[axis={'x' if a else 'z'}]" if abs(s) < 3 else
                 f"minecraft:spruce_stairs[facing={('west' if a else 'north') if s > 0 else ('east' if a else 'south')},half=top]")
    turned = {"south": 0, "west": 4, "north": 8, "east": 12}[side]
    land.put(x, y + 4, z, f"minecraft:spruce_hanging_sign[rotation={turned}]" + sign_nbt(("", place.get("title") or FIELD_NAMES.get(place["name"], place["name"]), "", "")))
    town.doorstep(way, y)


# ---- pastures ----

def shape(town, place):
    """the cells of a pasture: its zone in tiles of 3x3, spreading from the middle along the easiest ground"""
    land, (x0, z0, w, d) = town.land, place["box"]
    tiles = {}
    for a in range(w // 3):
        for c in range(d // 3):
            cells = [(x0 + 3 * a + i, z0 + 3 * c + k) for i in range(3) for k in range(3)]
            if any(p in town.taken or p in land.keep or land.built(*p) or short(land.at(p[0], land.ground(*p), p[1])) == "water" for p in cells):
                continue
            # a street beside it is fine, one through it isn't; the fence itself needs a block to spare
            if any((p[0] + i, p[1] + k) in town.streets for p in cells for i, k in ROUND):
                continue
            hs = [land.ground(*p) for p in cells]
            if max(hs) - min(hs) > 4:
                continue
            tiles[a, c] = sum(hs) / 9
    if not tiles:
        raise SystemExit(f"no room for {place['name']} {place['box']}")
    mid = (w / 6 - .5, d / 6 - .5)
    start = min(tiles, key=lambda t: abs(t[0] - mid[0]) + abs(t[1] - mid[1]))
    best, queue, seen = [], [(0, start)], set()
    while queue:
        cost, t = heapq.heappop(queue)
        if t in seen:
            continue
        seen.add(t)
        best.append(t)
        for i, k in DIRS.values():
            n = (t[0] + i, t[1] + k)
            if n in tiles and n not in seen:
                out = ((n[0] - mid[0]) / (w / 6)) ** 2 + ((n[1] - mid[1]) / (d / 6)) ** 2  # 1 at the zone's edge
                heapq.heappush(queue, (max(cost, 2.6 * out + .9 * abs(tiles[n] - tiles[start]) / 3 + noise(n[0], 0, n[1], 21) * .25) + .02, n))
    keep = set(best[:max(9, round(len(tiles) * .9))])
    for _ in range(4):
        # no bays: a gap between two parts in the same row or column closes, if the ground there can be used
        for a, c in tiles:
            if (a, c) in keep:
                continue
            left, right = any((a - n, c) in keep for n in range(1, 4)), any((a + n, c) in keep for n in range(1, 4))
            up, down = any((a, c - n) in keep for n in range(1, 4)), any((a, c + n) in keep for n in range(1, 4))
            if left and right or up and down:
                keep.add((a, c))
        # and no horns: every tile belongs to a square of two by two
        for a, c in list(keep):
            if not any(all((a + i, c + k) in keep for i in (p, p + 1) for k in (q, q + 1)) for p in (-1, 0) for q in (-1, 0)):
                keep.discard((a, c))
    whole, queue = {start}, [start]  # one piece
    while queue:
        t = queue.pop()
        for i, k in DIRS.values():
            n = (t[0] + i, t[1] + k)
            if n in keep and n not in whole:
                whole.add(n)
                queue.append(n)
    return {(x0 + 3 * a + i, z0 + 3 * c + k) for a, c in whole for i in range(3) for k in range(3)}


def solid(town, cells):
    """fills caves up to twelve blocks under these cells and levels holes, so nothing falls out of a pen or into it"""
    land, filled, pits = town.land, 0, 0
    for x, z in cells:
        hs = sorted(land.ground(x + i, z + k) for i in range(-4, 5, 2) for k in range(-4, 5, 2) if not land.built(x + i, z + k))
        g, usual = land.ground(x, z), hs[len(hs) // 2] if hs else land.ground(x, z)
        if g < usual - 2 and short(land.at(x, g, z)) != "water" or short(land.at(x, g, z)) == "water" and g < usual:
            for y in range(g + (short(land.at(x, g, z)) != "water"), usual):
                land.put(x, y, z, "minecraft:dirt")
            land.put(x, usual, z, land.turf(x, z))
            land.tops[x, z] = g = usual
            pits += 1
        column = [land.at(x, y, z) for y in range(g - 12, g)]
        if any(k in short(s) for s in column for k in ("planks", "rail", "chest", "fence", "brick", "spawner", "log")):
            continue  # part of something down there
        for y, s in enumerate(column, g - 12):
            if s in survey.AIR or short(s) in ("water", "lava"):
                land.put(x, y, z, "minecraft:dirt" if y > g - 4 else "minecraft:stone")
                filled += 1
    return filled, pits


def pasture(town, place):
    land = town.land
    mask = shape(town, place)
    around = {(x + i, z + k) for x, z in mask for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2)}
    filled = solid(town, [c for c in around if c not in town.streets and c not in town.taken and c not in town.open and c not in land.keep and not land.built(*c)])
    ring = {c for c in mask if any((c[0] + i, c[1] + k) not in mask for i, k in ROUND)}
    inner = mask - ring
    # soften steps of two and more, so nobody jumps from a ledge over the fence
    for _ in range(3):
        for c in sorted(mask):
            low = min((land.ground(c[0] + i, c[1] + k) for i, k in DIRS.values() if (c[0] + i, c[1] + k) in mask), default=land.ground(*c))
            if land.ground(*c) > low + 1:
                land.level(*c, low + 1)
    # nothing grows through the fence or over it
    for x, z in {(x + i, z + k) for x, z in ring for i in (-1, 0, 1) for k in (-1, 0, 1)}:
        if (x, z) not in town.streets and (x, z) not in town.taken and (x, z) not in land.keep and not land.built(x, z):
            g = land.ground(x, z)
            land.clear(x, z, g + 1, g + 6)

    # the gate: in a straight piece of fence, where the walk to a street is shortest
    best = None
    for x, z in ring:
        for side, (i, k) in DIRS.items():
            a, c = abs(k), abs(i)
            if (x + i, z + k) in mask or not all((x + s * a, z + s * c) in ring for s in (-2, -1, 0, 1, 2)):
                continue
            if any((x + s * a + i, z + s * c + k) in mask or (x + s * a - i, z + s * c - k) not in inner for s in (-1, 0, 1)):
                continue
            way = town.way((x + i, z + k), avoid=mask)
            if way and (best is None or len(way) < best[0]):
                best = (len(way), (x, z), side, way)
    if best is None:
        raise SystemExit(f"no way to {place['title']} {place['box']}")
    _, (gx, gz), side, way = best
    i, k = DIRS[side]
    a, c = abs(k), abs(i)
    g = land.ground(gx, gz)
    for s in (-1, 0, 1):
        for step in (1, 0, -1, -2):
            p = (gx + s * a + i * step, gz + s * c + k * step)
            if p in mask or p not in town.streets and p not in town.taken and p not in land.keep and not land.built(*p):
                land.level(*p, g, "minecraft:dirt_path" if noise(p[0], 0, p[1]) < .7 else "minecraft:coarse_dirt")
    tops = {c: land.ground(*c) for c in {(x + i, z + k) for x, z in mask for i in (-1, 0, 1) for k in (-1, 0, 1)}}
    straight = sorted(ring)
    posts = {p for p in ring if (((p[0] - 1, p[1]) in ring) or ((p[0] + 1, p[1]) in ring)) and (((p[0], p[1] - 1) in ring) or ((p[0], p[1] + 1) in ring))}
    for n, (x, z) in enumerate(straight):
        here = tops[x, z]
        # as high as the highest ground it touches on the inside, so it is never lower than a step
        high = max([here] + [min(tops[x + i, z + k], here + 2) for i, k in ROUND if (x + i, z + k) in mask])
        for y in range(here + 1, high + 2):
            land.put(x, y, z, "minecraft:spruce_log[axis=y]" if (x, z) in posts else "minecraft:oak_fence")
        if (x, z) in posts:  # log all the way: an animal hops onto a low post, walks round a rail on top of it and is out
            land.put(x, high + 2, z, "minecraft:spruce_log[axis=y]")
            if noise(x, 3, z) < .4:
                land.put(x, high + 3, z, "minecraft:lantern")
    from town import sign_nbt
    for s in (-1, 1):
        p = (gx + s * a, gz + s * c)
        for b in (1, 2, 3, 4):
            land.put(p[0], g + b, p[1], "minecraft:spruce_log[axis=y]")
        land.put(p[0], g + 6, p[1], "minecraft:lantern")
    for s in (-2, -1, 0, 1, 2):
        land.put(gx + s * a, g + 5, gz + s * c, f"minecraft:stripped_spruce_log[axis={'x' if a else 'z'}]" if abs(s) < 2 else
                 f"minecraft:spruce_stairs[facing={('west' if a else 'north') if s > 0 else ('east' if a else 'south')},half=top]")
    for b in (1, 2, 3, 4):
        land.put(gx, g + b, gz, AIR)
    land.put(gx, g + 1, gz, f"minecraft:oak_fence_gate[facing={side}]")
    turned = {"south": 0, "west": 4, "north": 8, "east": 12}[side]
    land.put(gx + i, g + 3, gz + k, AIR), land.put(gx + i, g + 4, gz + k, AIR)
    land.put(gx, g + 4, gz, f"minecraft:spruce_hanging_sign[rotation={turned}]" + sign_nbt(("", place["title"], "", "")))
    town.taken |= mask
    town.doorstep(way, g)
    used = furnish(town, place, mask, ring, (gx, gz), side)

    hs = [land.ground(*c) for c in inner]
    x0, z0 = min(x for x, _ in mask), min(z for _, z in mask)
    x1, z1 = max(x for x, _ in mask), max(z for _, z in mask)
    spots = []
    for x, z in sorted(inner):
        if (x, z) in used or any((x + i, z + k) in ring for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2)):
            continue
        y = land.ground(x, z)
        if all(land.at(x, y + b, z) in survey.AIR or short(land.at(x, y + b, z)) in ("grass", "fern", "dandelion", "poppy") for b in (1, 2)):
            spots.append((noise(x, 0, z, 8), [x, y + 1, z]))
    spread = []
    for _, p in sorted(spots):
        if all(abs(p[0] - q[0]) + abs(p[2] - q[2]) > 4 for q in spread) and len(spread) < 8:
            spread.append(p)
    # the area's own corner is where a herder walks to first: every pen is taller than wide places in it, so give it headroom
    town.sites.append({"name": place["title"], "kind": "pasture", "animal": place["name"], "box": [x0, z0, x1 - x0 + 1, z1 - z0 + 1],
                       "area": {"pos": [x1, min(hs), z0], "size": [x1 - x0 + 1, max(hs) - min(hs) + 5, z1 - z0 + 1]},
                       "gate": [gx, g + 1, gz], "spots": spread, "cells": len(mask), "filled": filled, "_mask": mask, "_ring": ring, "_used": used})


def furnish(town, place, mask, ring, gate, side):
    """a shelter for the kind of animal, a trough, hay, bare ground where they stand about, a pond where there's room"""
    land, used = town.land, set()
    deep = {c for c in mask if all((c[0] + i, c[1] + k) in mask and (c[0] + i, c[1] + k) not in ring for i in range(-3, 4) for k in range(-3, 4))}
    far = lambda c: abs(c[0] - gate[0]) + abs(c[1] - gate[1])

    def room(w, d, away=5):
        """the flattest free spot for w by d, well inside"""
        best = None
        for x, z in deep:
            cells = [(x + a, z + c) for a in range(w) for c in range(d)]
            if any(c not in deep and not all((c[0] + i, c[1] + k) in mask and (c[0] + i, c[1] + k) not in ring for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2)) or c in used for c in cells) or \
                    min(far(c) for c in cells) < away:
                continue
            hs = [land.ground(*c) for c in cells]
            score = (max(hs) - min(hs)) * 3 + noise(x, 0, z, 31) * 2
            if best is None or score < best[0]:
                best = (score, x, z, sorted(hs)[len(hs) // 2])
        return best and best[1:]

    def build(w, d, draw, away=5):
        at = room(w, d, away)
        if not at:
            return False
        x, z, y = at
        for a in range(w):
            for c in range(d):
                land.level(x + a, z + c, y, "minecraft:coarse_dirt" if noise(x + a, 0, z + c) < .5 else "minecraft:dirt_path" if noise(x + a, 0, z + c) < .7 else "turf", head=6)
                used.add((x + a, z + c))
        draw(lambda a, b, c, s: land.put(x + a, y + b, z + c, "minecraft:" + s))
        return True

    def stable(p, w=8, d=5, wood="spruce", tile="dark_oak"):
        for a in (0, w - 1):
            for c in (0, d - 1):
                for b in (1, 2, 3):
                    p(a, b, c, f"{wood}_log[axis=y]")
        for a in range(w):
            for b in (1, 2, 3):
                if 0 < a < w - 1:
                    p(a, b, 0, f"{wood}_planks")
            for c, b, s in ((0, 5, "slab[type=top]"), (1, 5, "slab[type=bottom]"), (2, 4, "slab[type=top]"), (3, 4, "slab[type=top]"), (d - 1, 4, "slab[type=bottom]")):
                p(a, b, c, f"{tile}_{s}")
        for a in (0, w - 1):
            for c in range(1, d - 1):
                p(a, 1, c, f"{wood}_planks"), p(a, 4, c, f"{wood}_fence") if c == 1 else None
            p(a, 4, 0, f"{wood}_planks")
        for a in range(2, w - 1, 3):
            p(a, 1, 1, "hay_block"), p(a, 1, 2, f"{wood}_fence")
        p(1, 1, 1, "water_cauldron[level=3]"), p(w - 2, 1, 1, "barrel[facing=up]"), p(w // 2, 3, 2, "lantern[hanging=true]"), p(w // 2, 4, 2, f"{tile}_slab[type=double]")

    def coop(p):
        for a in (0, 4):
            for c in (0, 3):
                for b in range(1, 5):
                    p(a, b, c, "oak_log[axis=y]")
        for a in range(5):
            for c in range(4):
                p(a, 2, c, "oak_planks") if (a, c) not in ((0, 0), (4, 0), (0, 3), (4, 3)) else None
                if a in (0, 4) or c in (0, 3):
                    if (a, c) not in ((0, 0), (4, 0), (0, 3), (4, 3)):
                        p(a, 3, c, "red_terracotta"), p(a, 4, c, "red_terracotta" if a != 2 else "air" if c == 3 else "red_terracotta")
        p(2, 3, 3, "air"), p(1, 3, 1, "hay_block"), p(3, 3, 1, "hay_block"), p(2, 3, 1, "barrel[facing=south]")
        for c in range(-1, 5):
            if 0 <= c <= 3:
                for a, b, f in ((0, 5, "east"), (4, 5, "west"), (1, 6, "east"), (3, 6, "west")):
                    p(a, b, c, f"spruce_stairs[facing={f}]")
                p(2, 6, c, "spruce_planks"), p(2, 7, c, "spruce_slab[type=bottom]")
                if c in (0, 3):
                    p(1, 5, c, "red_terracotta"), p(2, 5, c, "red_terracotta"), p(3, 5, c, "red_terracotta")
        p(2, 1, 5, "oak_slab[type=bottom]"), p(2, 1, 4, "oak_stairs[facing=north]"), p(2, 2, 3, "oak_planks"), p(3, 1, 4, "hay_block"), p(0, 1, 5, "composter")

    def sty(p):
        for a in range(6):
            for c in range(6):
                if a in (0, 5) or c in (0, 5):
                    p(a, 1, c, "mossy_cobblestone_wall" if (a + c) % 3 else "cobblestone_wall")
                elif c > 2:
                    p(a, 0, c, "mud")
        for a in range(6):
            for c, b, s in ((0, 4, "slab[type=bottom]"), (1, 3, "slab[type=top]"), (2, 3, "slab[type=bottom]")):
                p(a, b, c, f"dark_oak_{s}")
            p(a, 2, 0, "spruce_planks"), p(a, 3, 0, "spruce_planks")
        for a in (0, 5):
            for b in (1, 2):
                p(a, b, 2, "spruce_log[axis=y]")
        for a in (2, 3):
            p(a, 1, 5, "air")
        p(1, 1, 1, "hay_block"), p(4, 1, 1, "water_cauldron[level=3]")

    def trough(p):
        p(0, 1, 0, "water_cauldron[level=3]"), p(1, 1, 0, "water_cauldron[level=3]"), p(2, 1, 0, "hay_block[axis=x]"), p(3, 1, 0, "composter[level=6]")

    def hay(p):
        for a, b, c in ((0, 1, 0), (1, 1, 0), (0, 1, 1), (1, 1, 1), (2, 1, 1), (0, 2, 0), (1, 2, 1)):
            p(a, b, c, "hay_block" if (a + b + c) % 2 else "hay_block[axis=x]")
        p(2, 1, 0, "spruce_fence")

    def pond(q):
        p = lambda a, b, c, block: q(a + 1, b, c + 1, block)
        for a in range(-1, 6):
            for c in range(-1, 5):  # a rim all round, or it runs out where the land falls away
                p(a, -1, c, "dirt"), p(a, 0, c, ("coarse_dirt", "podzol", "mossy_cobblestone")[int(noise(a, 0, c, 61) * 3)])
        for a, c in ((1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (3, 3)):
            p(a, 0, c, "water"), p(a, -1, c, "clay")
        p(1, 1, 1, "lily_pad"), p(3, 1, 2, "lily_pad"), p(0, 1, 0, "fern"), p(4, 1, 3, "fern")

    def shade(p):
        for b in range(1, 6):
            p(2, b, 2, "oak_log[axis=y]")
        for a in range(5):
            for c in range(5):
                for b in (4, 5, 6, 7):
                    if abs(a - 2) + abs(c - 2) <= (3 if b < 6 else 7 - b + 1) and (a, c, b) not in ((2, 2, 4), (2, 2, 5)):
                        p(a, b, c, "oak_leaves[persistent=true]")
        p(1, 1, 2, "moss_carpet"), p(3, 1, 3, "fern")

    def logs(p):
        p(0, 1, 0, "oak_log[axis=x]"), p(1, 1, 0, "oak_log[axis=x]"), p(2, 1, 0, "oak_log[axis=x]"), p(1, 2, 0, "moss_carpet"), p(3, 1, 0, "fern")

    kind, big = place["name"], len(mask) > 330
    if kind in ("Chickens", "Turkeys"):
        build(5, 6, coop) and big and build(5, 6, coop, 8)
    elif kind == "Pigs":
        build(6, 6, sty)
    elif kind in ("Sheep", "Bighorn sheep"):
        build(6, 5, lambda p: stable(p, 6, 5, "oak", "spruce"))
    else:
        build(8, 5, stable) or build(6, 5, lambda p: stable(p, 6, 5))
    if len(mask) > 200:
        build(7, 6, pond)
    build(4, 1, trough, 3)
    build(3, 2, hay, 3)
    build(4, 1, logs)
    if big:
        build(5, 5, shade)
        build(3, 2, hay, 8)
    # worn ground by the gate and here and there
    for x, z in mask - ring - used:
        if noise(x // 3, 0, z // 3, 41) < .16 or far((x, z)) < 5 and noise(x, 0, z, 42) < .6:
            g = land.ground(x, z)
            land.clear(x, z, g + 1, g + 1)
            land.put(x, g, z, "minecraft:mud" if kind in ("Pigs", "Water buffalo") and noise(x // 3, 0, z // 3, 41) < .08 else "minecraft:coarse_dirt")
    return used


def secure(town, site):
    """walks out of a pasture the way an animal would, and puts another rail on the fence wherever that works"""
    land, mask, ring = town.land, site["_mask"], site["_ring"]
    gate, raised = (site["gate"][0], site["gate"][2]), 0

    def height(x, y, z):
        s = land.at(x, y, z)
        n = short(s)
        if s in survey.AIR or n == "water" or n.endswith("carpet") or "sign" in n:
            return 0
        if "fence" in n or n.endswith("_wall"):
            return 1.5
        if "lantern" in n or "slab" in n and "type=bottom" in s:
            return .5
        from town import is_plant
        return 0 if is_plant(s) and "leaves" not in n and "mushroom" not in n else 1

    def step(x, z, h):
        for y in range(int(h) + 1, int(h) - 5, -1):
            t = height(x, y, z)
            if t:  # a rail on a block leaves room to stand beside it
                over = land.at(x, y + 1, z)
                return y + t if y + t <= h + 1.01 and (not height(x, y + 1, z) or t == 1 and "fence" in over and not height(x, y + 2, z)) else None
        return None

    def way_out():
        seen, queue = {gate}, deque()  # the gate is shut
        for x, y, z in site["spots"]:
            seen.add((x, z))
            queue.append((x, z, float(y)))
        while queue:
            x, z, h = queue.popleft()
            for i, k in DIRS.values():
                n = (x + i, z + k)
                to = None if n in seen else step(*n, h)
                if to is None:
                    continue
                if n in ring or n not in mask:
                    return n, to
                seen.add(n)
                queue.append((*n, to))
        return None

    while (out := way_out()) and raised < 200:
        (x, z), h = out
        y = int(h)
        if "lantern" in land.at(x, y, z):  # the lamp on a post goes one up
            land.put(x, y + 1, z, "minecraft:lantern")
        land.put(x, y, z, "minecraft:spruce_log[axis=y]" if "log" in land.at(x, y - 1, z) else "minecraft:oak_fence")
        raised += 1
    return raised
