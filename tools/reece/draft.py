"""A drawing board for Reece's own buildings (halls.py): rooms with a timber frame, gabled roofs, windows, furniture.

A Draft stands in for a Template of the village mod: town.py turns it and sets it down the same way. Layer 0 lies level
with the ground, layer 1 is the plinth people walk on, walls start at 2. x runs east, z south.
A state that starts with "@" isn't a block: "@npc:bess" marks where a character stands, "@sign:0" a sign from `signs`.
"""
TURN = ["north", "east", "south", "west"]
DIRS = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
BACK = {"north": "south", "south": "north", "east": "west", "west": "east"}


def full(state):
    return state if state[0] == "@" or ":" in state.split("[")[0] else "minecraft:" + state


def noise(x, y, z, salt=0):
    n = (x * 73856093 ^ y * 19349663 ^ z * 83492791 ^ salt * 2654435761) & 0xFFFFFFFF
    n = ((n ^ n >> 15) * 2246822519) & 0xFFFFFFFF
    return ((n ^ n >> 13) & 0xFFFF) / 65536


def mix(*parts, salt=0):
    """a wall of several blocks: mix(("stone_bricks", 5), ("cobblestone", 2))"""
    total = sum(n for _, n in parts)

    def pick(x, y, z):
        r = noise(x, y, z, salt) * total
        for block, n in parts:
            r -= n
            if r < 0:
                return block
        return parts[-1][0]
    return pick


class Style:
    def __init__(self, wall="white_terracotta", frame="oak", tile="brick", trim="spruce", base="stone_bricks", floor="spruce_planks", shutter=None, box="spruce"):
        self.wall, self.frame, self.tile, self.trim, self.base, self.floor = wall, frame, tile, trim, base, floor
        self.shutter, self.box = shutter, box

    @property
    def log(self):
        return self.frame if self.frame.endswith(("_log", "_wood")) else self.frame + "_log"


class Draft:
    def __init__(self, name, w, h, d, front, side):
        self.name, self.size, self.front, self.sink = name, (w, h, d), (front, side), 1
        self.blocks, self.signs, self.rooms, self.roofs = {}, [], [], []  # roofs: the ground under each gable, x1 z1 x2 z2

    def turned(self, r):
        from town import turn
        w, _, d = self.size
        move = [lambda x, z: (x, z), lambda x, z: (d - 1 - z, x), lambda x, z: (w - 1 - x, d - 1 - z), lambda x, z: (z, w - 1 - x)][r]
        blocks = {}
        for (x, y, z), s in self.blocks.items():
            a, c = move(x, z)
            blocks[a, y, c] = s if s[0] == "@" else turn(s, r)
        (x, y, z), side = self.front
        a, c = move(x, z)
        return ((w, d) if r % 2 == 0 else (d, w)), blocks, (a, c), TURN[(TURN.index(side) + r) % 4]

    # -- strokes --

    def put(self, x, y, z, state):
        if 0 <= x < self.size[0] and 0 <= z < self.size[2] and 0 <= y < self.size[1]:
            self.blocks[x, y, z] = full(state)

    def at(self, x, y, z):
        return self.blocks.get((x, y, z), "minecraft:air")

    def fill(self, x1, y1, z1, x2, y2, z2, what):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.put(x, y, z, what(x, y, z) if callable(what) else what)

    def ring(self, x1, y1, z1, x2, y2, z2, what):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if x in (x1, x2) or z in (z1, z2):
                    self.fill(x, y1, z, x, y2, z, what)

    @staticmethod
    def bays(a, b, size=4):
        n = max(1, round((b - a) / size))
        return sorted({round(a + (b - a) * i / n) for i in range(n + 1)})

    def room(self, x1, z1, x2, z2, y, h, st, bay=4, wall=None, beam=True):
        """four walls of `h` blocks from y up between posts, a beam round the top (at y + h), air inside"""
        wall = wall or st.wall
        self.fill(x1 + 1, y, z1 + 1, x2 - 1, y + h, z2 - 1, "air")
        self.ring(x1, y, z1, x2, y + h - 1, z2, wall)
        for x in self.bays(x1, x2, bay):
            for z in (z1, z2):
                self.fill(x, y, z, x, y + h - 1, z, f"{st.log}[axis=y]")
        for z in self.bays(z1, z2, bay):
            for x in (x1, x2):
                self.fill(x, y, z, x, y + h - 1, z, f"{st.log}[axis=y]")
        if beam:
            for x in range(x1, x2 + 1):
                for z in (z1, z2):
                    self.put(x, y + h, z, f"{st.log}[axis=x]")
            for z in range(z1 + 1, z2):
                for x in (x1, x2):
                    self.put(x, y + h, z, f"{st.log}[axis=z]")
        self.rooms.append((x1, y, z1, x2, y + h, z2))

    def plinth(self, x1, z1, x2, z2, st, floor=None):
        self.fill(x1, 0, z1, x2, 0, z2, "dirt")
        self.ring(x1, 0, z1, x2, 1, z2, st.base)
        self.fill(x1 + 1, 1, z1 + 1, x2 - 1, 1, z2 - 1, floor or st.floor)

    def floor(self, x1, z1, x2, z2, y, st, hole=()):
        """a wooden floor between the walls at height y; hole: cells left open for a ladder"""
        for x in range(x1 + 1, x2):
            for z in range(z1 + 1, z2):
                self.put(x, y, z, "air" if (x, z) in hole else st.floor)

    def window(self, x, y, z, side, st, tall=2, wide=1, box=True):
        """panes in a wall facing `side`, shutters beside them and a flower box under them"""
        i, k = DIRS[side]
        a, c = abs(k), abs(i)  # along the wall
        for n in range(wide):
            for b in range(tall):
                self.put(x + n * a, y + b, z + n * c, "glass_pane")
        if st.shutter:
            for n in (-1, wide):
                for b in range(tall):
                    p = (x + n * a + i, y + b, z + n * c + k)
                    if p not in self.blocks:
                        self.put(*p, f"{st.shutter}_trapdoor[facing={side},open=true,half=bottom]")
        if box:
            for n in range(wide):
                p = (x + n * a + i, y - 1, z + n * c + k)
                if p not in self.blocks and (p[0], y, p[2]) not in self.blocks:
                    self.put(*p, f"{st.box}_trapdoor[facing={side},half=top]")
                    self.put(p[0], y, p[2], "potted_" + ("poppy", "cornflower", "oxeye_daisy", "allium", "red_tulip", "fern")[int(noise(*p) * 6)])

    def windows(self, x1, z1, x2, z2, y, st, sides=TURN, tall=2, bay=4, skip=(), box=True):
        """one window in the middle of every bay"""
        for side in sides:
            along = side in ("north", "south")
            line = self.bays(*((x1, x2) if along else (z1, z2)), bay)
            for a, b in zip(line, line[1:]):
                if b - a < 3:
                    continue
                wide = 2 if (b - a) % 2 else 1
                m = (a + b - wide + 1) // 2
                x, z = (m, z1 if side == "north" else z2) if along else (x1 if side == "west" else x2, m)
                if (x, z) in skip or any(short(self.at(x + (n if along else 0), y, z + (0 if along else n))).endswith(("door", "air")) for n in range(wide)):
                    continue
                self.window(x, y, z, side, st, tall, wide, box)

    def door(self, x, z, side, wood="spruce", y=2, step=True, wide=1):
        """a door in a wall facing `side`, with a step up to it from outside"""
        i, k = DIRS[side]
        for n in range(wide):
            a, c = x + n * abs(k), z + n * abs(i)
            hinge = "left" if n == 0 else "right"
            if side in ("south", "west"):
                hinge = {"left": "right", "right": "left"}[hinge] if wide > 1 else hinge
            for b, half in enumerate(("lower", "upper")):
                self.put(a, y + b, c, f"{wood}_door[facing={BACK[side]},half={half},hinge={hinge},open=false]")
            for b in (0, 1):
                self.blocks.pop((a + i, y + b, c + k), None)
            if step:
                self.put(a + i, 1, c + k, f"stone_brick_stairs[facing={BACK[side]}]")

    def gable(self, x1, z1, x2, z2, y, along, st, wall=None, over=1, into=()):
        """a pitched roof over the walls x1..z2, its eaves at height y, the ridge running `along` x or z.
        into: ends (north, east, south, west) that run into another roof: no overhang and no wall there"""
        wall = wall or st.wall
        across = (x1, x2) if along == "z" else (z1, z2)
        ends = (z1, z2) if along == "z" else (x1, x2)
        names = ("north", "south") if along == "z" else ("west", "east")
        up, down = ("east", "west") if along == "z" else ("south", "north")
        first = ends[0] - (0 if names[0] in into else over)
        last = ends[1] + (0 if names[1] in into else over)
        cell = (lambda a, e: (a, e)) if along == "z" else (lambda a, e: (e, a))

        def lay(a, h, e, state):
            x, z = cell(a, e)
            if any(r[0] < x < r[3] and r[1] <= h < r[4] and r[2] < z < r[5] for r in self.rooms):
                return  # inside a room
            self.put(x, h, z, state)
        # at the height of the eaves the walls go on up to meet the roof, or there is a gap all round above the beam
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                e = z if along == "z" else x
                through = e == ends[0] and names[0] in into or e == ends[1] and names[1] in into
                joined = into and any(r[0] <= x <= r[2] and r[1] <= z <= r[3] for r in self.roofs)  # under the roof it runs into
                rim = x in (x1, x2) or z in (z1, z2)
                here = self.at(x, y, z)
                if rim and not through and not joined:
                    if here == "minecraft:air" or "_stairs" in here:
                        self.put(x, y, z, wall(x, y, z) if callable(wall) else wall)
                elif joined and not rim or (x, y, z) not in self.blocks:
                    self.put(x, y, z, "air")
        self.roofs.append((x1, z1, x2, z2))
        n = 0
        while True:
            a, b, h = across[0] - 1 + n, across[1] + 1 - n, y + n
            if a > b:
                break
            for e in range(first, last + 1):
                edge = e in (first, last) and not (e == ends[0] and names[0] in into or e == ends[1] and names[1] in into) or n == 0
                tile = st.trim if edge else st.tile
                if a == b:
                    lay(a, h, e, f"{plank(st.trim)}")
                    lay(a, h + 1, e, f"{st.trim}_slab[type=bottom]")
                    continue
                lay(a, h, e, f"{tile}_stairs[facing={up}]")
                lay(b, h, e, f"{tile}_stairs[facing={down}]")
                if n and e in ends and not (e == ends[0] and names[0] in into or e == ends[1] and names[1] in into):
                    for c in range(a + 1, b):
                        lay(c, h, e, wall(c, h, e) if callable(wall) else wall)
                elif n and first < e < last:
                    for c in range(a + 1, b):
                        x, z = cell(c, e)
                        if (x, h, z) not in self.blocks:
                            self.blocks[x, h, z] = "minecraft:air"
            n += 1
        return y + n  # the ridge

    def chimney(self, x, z, y1, y2, block="bricks", smoke=True):
        self.fill(x, y1, z, x, y2, z, block if callable(block) else mix((block, 5), ("cobblestone", 1)))
        if smoke:
            self.put(x, y2 + 1, z, "campfire[lit=true]")

    def ladder(self, x, z, y1, y2, facing):
        self.fill(x, y1, z, x, y2, z, f"ladder[facing={facing}]")

    def lamp(self, x, y, z, up=1):
        """a lantern hanging from a ceiling at y + up"""
        for b in range(1, up):
            self.put(x, y + b, z, "chain[axis=y]")
        self.put(x, y, z, "lantern[hanging=true]")

    def bed(self, x, y, z, head, colour="red"):
        """`head`: the way from foot to head; x, z is the foot"""
        i, k = DIRS[head]
        self.put(x, y, z, f"{colour}_bed[facing={head},part=foot]")
        self.put(x + i, y, z + k, f"{colour}_bed[facing={head},part=head]")

    def table(self, x, y, z, wood="spruce", chairs=("west", "east")):
        self.put(x, y, z, f"{wood}_fence")
        self.put(x, y + 1, z, f"{('red', 'white', 'yellow', 'green')[int(noise(x, y, z) * 4)]}_carpet")
        for side in chairs:
            i, k = DIRS[side]
            self.put(x + i, y, z + k, f"{wood}_stairs[facing={side}]")

    def sign(self, x, y, z, facing, *words, wood="spruce", hanging=False):
        self.signs.append((facing, words, wood, hanging))
        self.put(x, y, z, f"@sign:{len(self.signs) - 1}")

    def npc(self, who, x, y, z, facing):
        self.put(x, y, z, f"@npc:{who}:{facing}")

    def flowerbed(self, x1, z1, x2, z2, y=1, kinds=("poppy", "cornflower", "oxeye_daisy", "allium", "azure_bluet", "fern")):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                self.put(x, y, z, kinds[int(noise(x, y, z, 7) * len(kinds))])


def short(name):
    return name.split("[")[0].split(":")[-1]


def plank(wood):
    return wood + "_planks" if wood in ("oak", "spruce", "birch", "dark_oak", "mangrove", "cherry", "jungle", "acacia", "crimson", "warped") else \
        {"brick": "bricks", "stone_brick": "stone_bricks", "deepslate_tile": "deepslate_tiles", "cobblestone": "cobblestone",
         "polished_blackstone_brick": "polished_blackstone_bricks", "cut_copper": "cut_copper", "waxed_oxidized_cut_copper": "waxed_oxidized_cut_copper"}.get(wood, wood)
