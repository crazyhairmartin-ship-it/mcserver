"""A way from the wood down into the Ridge Cave, so that it is one of the ways into the sewer (Dylan, 2027-01-01).

    python tools/reece/ridge_cave.py GRID.pkl PLAN.pkl      GRID: what sewer_grid.py read; PLAN: {(x, y, z): block state}

A burrow at the foot of a tree, just outside the east fence of the pen above, sloping down under that pen to the floor of the cave's south end.
CALM goes into sewer.json with the sewer's own: nothing evil comes up by itself in the cave, now that it opens by the pens."""
import pickle
import random
import sys

CALM = [[x, z] for x in range(3630 >> 3, (3661 >> 3) + 1) for z in range(-4189 >> 3, (-4153 >> 3) + 1)]
foot = lambda x: 56 + x - 3644  # where one stands: a step a block, from the cave's floor
SOFT = ("air", "grass", "fern", "bush", "dandelion", "poppy")


def dig(was):
    r = random.Random(7); put = {}
    rough = lambda y: r.choice(["coarse_dirt", "coarse_dirt", "rooted_dirt", "mossy_cobblestone"] if y > 69 else ["stone", "stone", "andesite", "cobblestone", "mossy_cobblestone", "gravel"])
    for x in range(3644, 3662):
        y = foot(x)
        rows = [-4156, -4155] if x > 3656 or x < 3647 or x % 5 == 0 else [-4157, -4156, -4155]
        for z in rows:
            high = 3 if x > 3652 or r.random() < 0.6 else 4
            for q in range(y, y + high):
                if not was(x, q, z).split(":")[-1].startswith(SOFT) and "leaves" not in was(x, q, z): put[x, q, z] = "air"
            if x == 3661: continue  # the wood's own ground
            up = x > 3644 and z == -4156
            if x == 3644 and was(x, y - 1, z).split(":")[-1].split("[")[0] not in SOFT + ("cave_air",): continue
            put[x, y - 1, z] = r.choice(["mossy_cobblestone_stairs", "cobblestone_stairs"]) + "[facing=east]" if up else rough(y)
    # nothing may come down on it
    for x, y, z in [p for p, b in put.items() if b == "air"]:
        for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)):
            p = (x + a, y + b, z + c)
            if p not in put and "gravel" in was(*p): put[p] = "andesite"
    for (x, y, z), b in list(put.items()):  # gravel lies on something
        if b == "gravel" and "air" in was(x, y - 1, z): put[x, y, z] = "stone"
    for p in ((3658, 73, -4157), (3662, 72, -4154)): put[p] = "mossy_cobblestone"
    for x in (3660, 3661, 3662): put[x, 74, -4156] = "air"  # three of the tree's lowest leaves, at head height
    return put


if __name__ == "__main__":
    X0, Y0, Z0, G, N = pickle.load(open(sys.argv[1], "rb"))
    put = dig(lambda x, y, z: N[G[y - Y0, z - Z0, x - X0]]); pickle.dump({"put": put, "nbt": {}}, open(sys.argv[2], "wb")); print(len(put), "blocks")
