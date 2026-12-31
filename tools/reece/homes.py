"""The larger homes of Reece and the fisher cottages, each drawn for the people who live in it.

    HOMES[name]() -> Home

A Home is a Draft with the touches the rest of Reece got by hand: brick chimneys that smoke, real shutters, flower boxes with
flowers in them, stairs instead of ladders, and furniture out of the pack's mods. Drawn with the front to the south unless the
design says otherwise. `nbt` holds what a block carries besides its state.
"""
import re

from draft import BACK, DIRS, TURN, Draft, Style, mix, noise, short

STONE = mix(("stone_bricks", 6), ("cracked_stone_bricks", 2), ("mossy_stone_bricks", 2), ("cobblestone", 1))
DRESSED = mix(("stone_bricks", 7), ("polished_andesite", 2), ("andesite", 1))
PALE = mix(("smooth_quartz", 5), ("quartz_bricks", 3))
PATH = mix(("dirt_path", 5), ("cobblestone", 3), ("mossy_cobblestone", 2), ("gravel", 1))
FLOWERS = ("poppy", "cornflower", "oxeye_daisy", "allium", "red_tulip", "white_tulip", "azure_bluet", "lily_of_the_valley")
LEFT = {"south": (1, 0), "north": (-1, 0), "west": (0, 1), "east": (0, -1)}  # the left hand of someone looking that way


# What Dylan and Fionah want to put in themselves: a home is built with its hearth, kitchen, table, beds and lights, and no more
EXTRAS = re.compile(r"painting|_trophy|globe|jar|hourglass|typewriter|jewelry|stackable_book|_pot$|desk|dresser|nightstand|coffer|cabinet|cupboard|"
                    r"drawer|breadbox|plate|bowl|crockery|side_table|grandfather|lamp_white|handcrafted:\w+_shelf|holder|fish_bag|tackle_box|cutting_board")


class Home(Draft):
    def __init__(self, *a):
        super().__init__(*a)
        self.nbt = {}

    def bare(self):
        """without the small things, which are left for the players to choose"""
        for p in [p for p, s in self.blocks.items() if EXTRAS.search(s.split("[")[0]) and "cooking_pot" not in s and "fish_t" not in s]:
            del self.blocks[p]
        return self

    def lay_table(self, x1, x2, z, wood, colour):
        """a table along x"""
        for x in range(x1, x2 + 1):
            self.put(x, 2, z, f"handcrafted:{wood}_table[shape={'west_side' if x == x1 else 'east_side' if x == x2 else 'east_west_center'},color={colour}]")

    def bench(self, x1, x2, y, z, facing, wood):
        for x in range(x1, x2 + 1):
            end = ("left" if (x == x1) == (facing == "north") else "right") if x in (x1, x2) else "middle"
            self.put(x, y, z, f"handcrafted:{wood}_dining_bench[facing={facing},shape={end}]")

    def kitchen(self, cells, facing, wood, top, y=2):
        """a stove between counters"""
        for n, (x, z) in enumerate(cells):
            self.put(x, y, z, f"farmersdelight:stove[facing={facing},lit=true]" if n == 1 else f"handcrafted:{wood}_counter[facing={facing},type={1 + n},counter={top}]")
        self.put(cells[1][0], y + 1, cells[1][1], f"farmersdelight:cooking_pot[facing={facing},support=none]")

    def hearth(self, side, x, z, y, top, block="bricks", out=True):
        """a fire in an outer wall that faces east or west, z its middle, with the chimney outside: `side` is the wall it is in"""
        o = x - 1 if side == "west" else x + 1
        self.fill(x, y, z - 1, x, y + 2, z + 1, block), self.put(x, y, z, f"campfire[lit=true,facing={BACK[side]}]"), self.put(x, y + 1, z, "air")
        if out:
            self.fill(o, 0, z - 1, o, 4, z + 1, block), self.put(o, 5, z - 1, f"{'brick' if block == 'bricks' else 'cobblestone'}_stairs[facing=south]"), self.put(o, 5, z + 1, f"{'brick' if block == 'bricks' else 'cobblestone'}_stairs[facing=north]")
            self.stack(o, z, o, z, 5, top, block=block)

    def rail(self, x1, x2, y, z, wood):
        self.fill(x1, y, z, x2, y, z, f"twilightforest:{wood}_banister[facing=north,shape=tall,extended=false]")

    def under(self, x, z, up, n, wood):
        """closes the space under a flight of stairs that starts at x, z"""
        i, k = DIRS[up]
        for s in range(1, n):
            self.fill(x + i * s, 2, z + k * s, x + i * s, 1 + s, z + k * s, wood)
    def flowers(self, x, y, z, side, wood):
        a, b = int(noise(x, y, z, 3) * 8), int(noise(x, y, z, 5) * 7)
        self.put(x, y, z, f"another_furniture:{wood}_flower_box[facing={side},attached=true]")
        self.nbt[x, y, z] = "{Items:[" + ",".join(f'{{Slot:{n}b,id:"minecraft:{FLOWERS[f]}",Count:1b}}' for n, f in ((0, a), (1, (a + b + 1) % 8))) + "]}"

    def window(self, x, y, z, side, st, tall=2, wide=1, box=True, shut=True):
        i, k = DIRS[side]
        a, c = abs(k), abs(i)
        for n in range(wide):
            for b in range(tall):
                self.put(x + n * a, y + b, z + n * c, "glass_pane")
        for n, m in ((-1, 0), (wide, wide - 1)) if shut and st.shutter else ():
            left = (a * (n - m), c * (n - m)) == LEFT[side]
            for b in range(tall):
                p = (x + n * a + i, y + b, z + n * c + k)
                if p not in self.blocks:
                    v = "single" if tall == 1 else "bottom" if b == 0 else "top" if b == tall - 1 else "middle"
                    self.put(*p, f"another_furniture:{st.shutter}_shutter[facing={side},hinge={'left' if left else 'right'},open=false,variant=2,vertical={v}]")
        for n in range(wide) if box else ():
            p = (x + n * a + i, y - 1, z + n * c + k)
            if p not in self.blocks:
                self.flowers(*p, side, st.box)

    def smoke(self, x, y, z, kind="smoke"):
        self.put(x, y, z, f"furniture:brick_chimney[sooty=false,smoke_type={kind}]")

    def stack(self, x1, z1, x2, z2, y1, y2, kind="smoke", block="bricks"):
        """a chimney of brick, a pot on each corner of its top"""
        self.fill(x1, y1, z1, x2, y2, z2, mix((block, 9), ("andesite", 1)))
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                self.smoke(x, y2 + 1, z, kind)

    def steps(self, x, y, z, up, n, wood):
        """a flight of n stairs that climbs towards `up`; the space above it is left open"""
        i, k = DIRS[up]
        for s in range(n):
            self.put(x + i * s, y + s, z + k * s, f"{wood}_stairs[facing={up}]")
            for b in range(1, 4):
                self.put(x + i * s, y + s + b, z + k * s, "air")

    def chandelier(self, x, y, z, up, wood="dark_oak", chain=1):
        """arms with candles round a post, on a chain from the ceiling"""
        self.fill(x, y + 1, z, x, y + chain, z, "chain[axis=y]")
        self.put(x, y, z, f"{wood}_fence")
        for i, k in DIRS.values():
            self.put(x + i, y, z + k, f"{wood}_fence"), self.put(x + i, y + 1, z + k, f"candle[candles={1 + up},lit=true]")

    def bed2(self, x, y, z, head, colour, wood="dark_oak", shape="single"):
        i, k = DIRS[head]
        for part, a, c in (("foot", 0, 0), ("head", i, k)):
            self.put(x + a, y, z + c, f"handcrafted:{wood}_fancy_bed[facing={head},part={part},color={colour},shape={shape},occupied=false]")

    def tall(self, x, y, z, state):
        """furniture of two halves"""
        self.put(x, y, z, state.replace("]", ",half=lower]")), self.put(x, y + 1, z, state.replace("]", ",half=upper]"))

    def books(self, x, y, z, side, n=4):
        self.put(x, y, z, f"handcrafted:stackable_book[books={n},facing={side},seed={1 + int(noise(x, y, z) * 255)}]")


def osric():
    """the mine owner's house: dressed stone below, timber and plaster above, a slate roof, a pillared porch with a balcony on it"""
    d = Home("osric", 12, 22, 15, (8, 0, 14), "south")
    st = Style(wall="white_terracotta", frame="dark_oak", tile="deepslate_tile", trim="dark_oak", base=DRESSED, floor="dark_oak_planks", shutter="dark_oak", box="dark_oak")
    w = "dark_oak"
    d.plinth(1, 1, 10, 8, st), d.plinth(1, 8, 5, 11, st)
    d.fill(2, 1, 8, 4, 1, 8, st.floor)
    fine = lambda x, y, z: DRESSED(x, y, z) if y == 2 else PALE(x, y, z)  # noqa: E731
    d.room(1, 8, 5, 11, 2, 4, st, wall=fine), d.room(1, 1, 10, 8, 2, 4, st, wall=fine)
    d.room(1, 8, 5, 11, 7, 3, st), d.room(1, 1, 10, 8, 7, 3, st, bay=3)
    d.floor(1, 8, 5, 11, 6, st), d.floor(1, 1, 10, 8, 6, st)
    for y in (2, 3, 4, 5):  # corners of cut stone instead of posts, on the ground floor
        for x, z in ((1, 1), (10, 1), (10, 8), (1, 11), (5, 11)):
            d.put(x, y, z, "chiseled_stone_bricks" if y % 2 else "polished_andesite")
    d.gable(1, 1, 10, 8, 11, "x", st), d.gable(1, 8, 5, 11, 11, "z", st, into=("north",))
    # one large room from the hearth to the bay window
    d.fill(2, 2, 8, 4, 5, 8, "air"), d.fill(2, 7, 8, 4, 9, 8, "air"), d.fill(2, 6, 8, 4, 6, 8, f"{w}_log[axis=x]")
    # the bay window in the front gable, a window over it
    d.fill(2, 2, 12, 4, 2, 12, DRESSED), d.fill(2, 3, 12, 4, 4, 12, "glass_pane"), d.fill(2, 5, 12, 4, 5, 12, "deepslate_tile_stairs[facing=north]"), d.fill(2, 1, 12, 4, 1, 12, DRESSED)
    d.fill(2, 3, 11, 4, 4, 11, "air"), d.fill(2, 2, 11, 4, 2, 11, f"{w}_slab[type=top]")
    d.window(2, 8, 11, "south", st, 2, 3, box=True)
    # the porch: steps, pillars, and a balcony
    d.fill(6, 0, 9, 10, 0, 11, "dirt"), d.fill(6, 1, 9, 10, 1, 11, "polished_andesite"), d.fill(7, 1, 12, 9, 1, 12, "stone_brick_stairs[facing=north]")
    for x in (6, 10):
        d.put(x, 2, 11, "chiseled_stone_bricks"), d.fill(x, 3, 11, x, 5, 11, f"stripped_{w}_log[axis=y]")
    d.fill(6, 6, 9, 10, 6, 11, f"{w}_slab[type=top]"), d.fill(6, 6, 11, 10, 6, 11, f"stripped_{w}_log[axis=x]")
    d.fill(6, 7, 11, 10, 7, 11, f"{w}_fence"), d.fill(10, 7, 9, 10, 7, 10, f"{w}_fence")
    d.put(6, 8, 11, "lantern"), d.put(10, 8, 11, "lantern"), d.lamp(8, 5, 10)
    d.put(7, 7, 10, "handcrafted:terracotta_wide_pot")
    d.door(8, 8, "south", w, y=2, step=False), d.door(8, 8, "south", w, y=7, step=False)
    d.put(7, 2, 9, "handcrafted:terracotta_medium_pot"), d.put(9, 2, 9, f"another_furniture:{w}_bench[facing=south,back=true,horizontal_1=single,horizontal_2=single]")
    d.window(3, 3, 1, "north", st, 2, 1), d.window(6, 3, 1, "north", st, 2, 2), d.window(9, 3, 1, "north", st, 2)
    for x in (3, 6, 9):
        d.window(x, 8, 1, "north", st, 2)
    d.window(10, 3, 7, "east", st, 2, box=True), d.window(10, 8, 4, "east", st, 2, 2), d.window(1, 3, 3, "west", st, 2, 2), d.window(1, 8, 3, "west", st, 2, 2), d.window(1, 8, 9, "west", st, 2)
    # the hearth, its stack up the west wall
    d.fill(0, 0, 7, 0, 15, 9, "air")
    d.fill(0, 0, 7, 0, 6, 9, "bricks"), d.fill(1, 2, 7, 1, 5, 9, "bricks"), d.put(1, 2, 8, "campfire[lit=true,facing=east]"), d.put(1, 3, 8, "air"), d.put(1, 4, 8, "chiseled_stone_bricks")
    d.put(0, 7, 9, "brick_stairs[facing=north]"), d.stack(0, 7, 0, 8, 7, 15)
    # the hall: stairs up the east wall, a clock, the coat of the house
    d.steps(9, 2, 6, "north", 5, w), d.fill(9, 2, 2, 9, 5, 2, f"{w}_planks"), d.fill(9, 2, 3, 9, 4, 3, f"{w}_planks"), d.fill(9, 2, 4, 9, 3, 4, f"{w}_planks"), d.put(9, 2, 5, f"{w}_planks")
    d.put(9, 2, 7, "furniture:dark_oak_grandfather_clock[facing=west]"), d.fill(7, 2, 5, 7, 2, 7, "red_carpet"), d.fill(8, 2, 5, 8, 2, 7, "red_carpet")
    # the kitchen along the north wall
    for x, s in ((2, "handcrafted:dark_oak_cupboard[facing=south,type=1]"), (3, "handcrafted:dark_oak_counter[facing=south,type=1,counter=smooth_stone]"), (4, "farmersdelight:stove[facing=south,lit=true]"),
                 (5, "handcrafted:dark_oak_counter[facing=south,type=2,counter=smooth_stone]"), (6, "handcrafted:dark_oak_counter[facing=south,type=3,counter=smooth_stone]")):
        d.put(x, 2, 2, s)
    d.put(4, 3, 2, "farmersdelight:cooking_pot[facing=south,support=none]"), d.put(2, 3, 2, "handcrafted:wood_crockery_combo"), d.put(6, 3, 2, "bakery:breadbox[facing=south]"), d.put(5, 4, 2, "handcrafted:dark_oak_shelf[facing=south,shape=single,type=2]")
    # the dining table, set, with a chandelier over it
    d.put(4, 2, 4, f"handcrafted:{w}_table[shape=west_side,color=red]"), d.put(5, 2, 4, f"handcrafted:{w}_table[shape=east_side,color=red]")
    d.put(3, 2, 4, f"handcrafted:{w}_chair[facing=east,color=red]"), d.put(6, 2, 4, f"handcrafted:{w}_chair[facing=west,color=red]")
    for x in (4, 5):
        d.put(x, 2, 5, f"handcrafted:{w}_chair[facing=north,color=red]")
    d.put(4, 3, 4, "handcrafted:white_plate[facing=west,pieces=1]"), d.put(5, 3, 4, "supplementaries:candle_holder[face=floor,facing=north,candles=3,lit=true]")
    d.chandelier(5, 4, 4, 2, w, 1)
    d.put(6, 4, 7, "candlelight:painting[facing=north,painting=2]"), d.put(2, 4, 5, "candlelight:painting[facing=east,painting=4]"), d.put(7, 4, 7, "supplementaries:sconce_wall[facing=north,lit=true]"), d.put(4, 4, 10, "supplementaries:sconce_wall[facing=west,lit=true]")
    # by the fire
    d.fill(2, 2, 7, 3, 2, 9, "red_carpet"), d.put(4, 2, 9, f"handcrafted:{w}_couch[facing=west,shape=left,color=red]"), d.put(4, 2, 8, f"handcrafted:{w}_couch[facing=west,shape=right,color=red]")
    d.put(2, 2, 10, "furniture:dark_oak_desk[facing=north,type=none]"), d.put(2, 3, 10, "supplementaries:globe_sepia[facing=north]"), d.put(4, 2, 10, "candlelight:side_table[facing=north,type=none,has_lamp=true]")
    d.put(2, 3, 11, "furniture:boat_in_a_jar[facing=north]"), d.put(3, 3, 11, "handcrafted:terracotta_thin_pot"), d.books(4, 3, 11, "north", 3)
    d.lamp(3, 5, 9)
    # upstairs: two bedrooms to the west, a study by the stairs
    d.fill(5, 7, 2, 5, 9, 7, "white_terracotta"), d.fill(2, 7, 6, 4, 9, 6, "white_terracotta")
    for z in (4, 7):
        d.put(5, 7, z, f"{w}_door[facing=west,half=lower,hinge=left,open=false]"), d.put(5, 8, z, f"{w}_door[facing=west,half=upper,hinge=left,open=false]")
    d.bed2(3, 7, 9, "south", "red", w, "left"), d.bed2(2, 7, 9, "south", "red", w, "right"), d.put(4, 7, 10, f"handcrafted:{w}_nightstand[facing=north,color=none]"), d.put(4, 8, 10, "supplementaries:candle_holder[face=floor,facing=north,candles=2,lit=true]")
    d.put(2, 7, 7, "furniture:dark_oak_dresser[facing=south,type=left]"), d.put(3, 7, 7, "furniture:dark_oak_dresser[facing=south,type=right]"), d.put(2, 8, 7, "candlelight:jewelry_box[facing=south,open=false]"), d.lamp(3, 9, 8)
    d.bed2(2, 7, 3, "north", "blue", w), d.bed2(4, 7, 3, "north", "blue", w), d.put(3, 7, 2, f"handcrafted:{w}_nightstand[facing=south,color=none]"), d.put(3, 8, 2, "supplementaries:candle_holder[face=floor,facing=south,candles=2,lit=true]"), d.put(2, 7, 5, "furniture:dark_oak_cabinet[facing=north,open=false]"), d.put(3, 7, 4, "blue_carpet"), d.lamp(3, 9, 4)
    d.fill(6, 7, 2, 7, 8, 2, "bookshelf"), d.put(6, 9, 2, "supplementaries:hourglass[facing=up]"), d.put(8, 7, 2, "air")
    d.put(6, 7, 5, "furniture:dark_oak_desk[facing=east,type=none]"), d.put(6, 8, 5, "candlelight:typewriter_copper[facing=east,full=1]"), d.tall(7, 7, 5, "furniture:dark_oak_desk_chair[facing=west]")
    d.tall(9, 7, 7, "furniture:telescope[facing=east]"), d.put(6, 7, 7, "furniture:coffer[facing=north]")
    d.fill(8, 7, 3, 8, 7, 5, f"twilightforest:{w}_banister[facing=west,shape=tall,extended=false]"), d.put(9, 7, 6, f"twilightforest:{w}_banister[facing=north,shape=tall,extended=false]"), d.lamp(7, 9, 4)
    d.put(6, 8, 6, "candlelight:painting[facing=east,painting=1]"), d.put(4, 8, 8, "candlelight:painting[facing=west,painting=5]")
    # the front garden behind its wall
    d.fill(0, 0, 12, 11, 0, 14, "grass_block"), d.fill(7, 0, 13, 9, 0, 14, PATH)
    for x in (*range(0, 6), 11):
        d.put(x, 1, 14, "stone_brick_wall")
    for x in (6, 10):
        d.fill(x, 1, 14, x, 2, 14, "stone_bricks"), d.put(x, 3, 14, "lantern")
    d.put(0, 1, 13, "stone_brick_wall"), d.put(11, 1, 13, "stone_brick_wall"), d.put(0, 1, 12, "stone_brick_wall"), d.put(11, 1, 12, "stone_brick_wall")
    d.flowerbed(1, 13, 5, 13, kinds=("red_tulip", "white_tulip", "allium", "rose_bush")), d.put(10, 1, 13, "flowering_azalea"), d.put(6, 1, 13, "flowering_azalea"), d.put(1, 1, 12, "oak_leaves[persistent=true]"), d.put(5, 1, 12, "oak_leaves[persistent=true]")
    return d


def highstreet(name="highstreet", walls=("white_terracotta", "pink_terracotta"), rugs=("green", "cyan"), twin=False, tile="brick", frame="oak", sleep=((3, 5, 7), (3, 5, 7))):
    """two families under one roof, a door and a bay window each; the hearths share the wall between them"""
    d = Home(name, 18, 18, 10, (6, 0, 9), "south")
    d.fronts = ((6, 0, 9), (11, 0, 9))
    st = Style(wall="white_terracotta", frame=frame, tile=tile, trim="spruce", base=STONE, floor="spruce_planks", shutter="spruce", box="spruce")
    d.plinth(1, 1, 16, 7, st)
    d.room(1, 1, 8, 7, 2, 3, st, wall=STONE), d.room(9, 1, 16, 7, 2, 3, st, wall=STONE)
    d.room(1, 1, 8, 7, 6, 3, st, wall=walls[0]), d.room(9, 1, 16, 7, 6, 3, st, wall=walls[1])
    d.floor(1, 1, 8, 7, 5, st), d.floor(9, 1, 16, 7, 5, st)
    two = lambda x, y, z: walls[x > 8]  # noqa: E731
    if twin:  # two roofs side by side, their gables to the street, a gutter between them
        d.gable(1, 1, 8, 7, 10, "z", st, wall=walls[0]), d.gable(9, 1, 16, 7, 10, "z", st, wall=walls[1])
        d.fill(8, 10, 0, 9, 10, 8, "spruce_planks"), d.fill(8, 11, 0, 9, 11, 8, "spruce_slab[type=bottom]")
        for x in (4, 5, 12, 13):
            d.put(x, 12, 7, "glass_pane"), d.put(x, 12, 1, "glass_pane")
    else:
        d.gable(1, 1, 16, 7, 10, "x", st, wall=two)
    for half in (0, 1):
        m = (lambda x: x) if not half else (lambda x: 17 - x)
        W, E = ("west", "east") if not half else ("east", "west")
        L, R = ("left", "right") if not half else ("right", "left")
        rug = rugs[half]
        lo = lambda a, b: (min(m(a), m(b)), max(m(a), m(b)))  # noqa: E731
        # a gable over the front of each half
        a, b = lo(2, 6)
        if not twin:
            d.gable(a, 5, b, 7, 10, "z", st, wall=walls[half], into=("north",))
        # the bay window, with a seat in it
        a, b = lo(3, 5)
        d.fill(a, 0, 8, b, 0, 8, "dirt"), d.fill(a, 1, 8, b, 2, 8, STONE), d.fill(a, 3, 8, b, 3, 8, "glass_pane"), d.fill(a, 4, 8, b, 4, 8, "brick_stairs[facing=north]"), d.fill(a, 2, 7, b, 3, 7, "air"), d.fill(a, 4, 7, b, 4, 7, f"{frame}_log[axis=x]")
        for x, s in zip((3, 4, 5), (L, "middle", R)):
            d.put(m(x), 2, 7, f"handcrafted:spruce_dining_bench[facing=north,shape={s}]")
        d.window(a, 7, 7, "south", st, 2, 3)
        # the door
        d.door(m(6), 7, "south", "spruce", y=2), d.put(m(7), 4, 8, f"lantern[hanging=true]"), d.put(m(7), 5, 8, "spruce_slab[type=bottom]"), d.put(m(6), 5, 8, "spruce_slab[type=bottom]")
        # behind and beside
        for x in (3, 6):
            d.window(m(x), 7, 1, "north", st, 2)
        d.window(m(3), 3, 1, "north", st, 2, box=True), d.window(m(1), 3, 4, W, st, 2), d.window(m(1), 7, 4, W, st, 2), d.put(m(1), 12, 4, "glass_pane") if not twin else None
        d.put(m(6), 4, 6, "supplementaries:sconce_wall[facing=north,lit=true]"), d.put(m(7), 4, 6, "candlelight:painting[facing=north,painting=%d]" % (3 + half))
        # the hearth against the middle wall
        a, b = lo(8, 8)
        d.fill(a, 2, 3, b, 4, 5, "bricks"), d.put(m(8), 2, 4, f"campfire[lit=true,facing={W}]"), d.put(m(8), 3, 4, "air")
        # the stairs, along the back
        d.steps(m(6), 2, 2, W, 4, "spruce"), d.put(m(5), 2, 2, "spruce_planks"), d.fill(m(4), 2, 2, m(4), 3, 2, "bookshelf"), d.fill(m(3), 2, 2, m(3), 4, 2, "bookshelf"), d.put(m(7), 2, 2, f"another_furniture:spruce_drawer[facing=south,open=false]"), d.put(m(7), 3, 2, "furniture:lamp_white[type=none,lit=true]")
        # the kitchen, on the outer wall
        d.put(m(2), 2, 3, f"handcrafted:spruce_counter[facing={E},type=1,counter=bricks]"), d.put(m(2), 2, 4, f"farmersdelight:stove[facing={E},lit=true]"), d.put(m(2), 2, 5, f"handcrafted:spruce_counter[facing={E},type=2,counter=bricks]"), d.put(m(2), 2, 6, f"handcrafted:spruce_cupboard[facing={E},type=2]")
        d.put(m(2), 3, 4, f"farmersdelight:skillet[facing={E}]" if half else f"farmersdelight:cooking_pot[facing={E},support=none]"), d.put(m(2), 3, 5, f"handcrafted:wood_bowl[facing={E},pieces=3]"), d.put(m(2), 3, 3, f"bakery:breadbox[facing={E}]")
        # the table in the bay
        for x, s in zip((3, 4), ("west_side", "east_side") if not half else ("east_side", "west_side")):
            d.put(m(x), 2, 6, f"handcrafted:spruce_table[shape={s},color={rug}]")
        d.put(m(3), 3, 6, "handcrafted:wood_plate[facing=north,pieces=2]"), d.put(m(4), 3, 6, "supplementaries:candle_holder[face=floor,facing=north,candles=2,lit=true]"), d.put(m(4), 2, 5, f"another_furniture:spruce_chair[facing=south,tucked=false,variant=2]")
        d.fill(m(6), 2, 3, m(7), 2, 5, f"{rug}_carpet"), d.put(m(7), 2, 3, f"another_furniture:{rug}_sofa[facing=south,type=single]"), d.lamp(m(5), 4, 4)
        # upstairs: three beds, a chest of drawers, a rail round the stairs
        for n, x in enumerate(sleep[half]):
            d.bed2(m(x), 6, 5, "south", (rug, "white", "yellow", "yellow")[n], "spruce")
        if not twin:
            d.put(m(4), 6, 6, "handcrafted:spruce_nightstand[facing=north,color=none]"), d.put(m(4), 7, 6, "supplementaries:candle_holder[face=floor,facing=north,candles=1,lit=true]"), d.put(m(6), 6, 6, "handcrafted:spruce_nightstand[facing=north,color=none]"), d.books(m(6), 7, 6, "north", 3)
        d.fill(m(4), 6, 3, m(5), 6, 3, "twilightforest:spruce_banister[facing=north,shape=tall,extended=false]"), d.put(m(6), 6, 2, "bookshelf"), d.put(m(7), 6, 2, "furniture:spruce_dresser[facing=south,type=none]"), d.put(m(7), 7, 2, "supplementaries:globe[facing=south]" if half else "furniture:boat_in_a_jar[facing=south]")
        d.fill(m(3), 6, 4, m(6), 6, 4, f"{rug}_carpet"), d.lamp(m(5), 8, 4)
    # what each family does for a living, by the door
    d.put(8, 2, 2, "bricks"), d.put(9, 2, 2, "bricks")
    d.stack(8, 4, 9, 4, 5, 15)
    for x in (8, 9):
        d.fill(x, 6, 4, x, 8, 4, "bricks")
    d.fill(8, 1, 8, 9, 1, 8, "another_furniture:spruce_bench[facing=south,back=true,horizontal_1=left,horizontal_2=left]"), d.put(9, 1, 8, "another_furniture:spruce_bench[facing=south,back=true,horizontal_1=right,horizontal_2=right]")
    d.fill(0, 0, 8, 17, 0, 9, "grass_block"), d.fill(5, 0, 9, 12, 0, 9, PATH), d.fill(6, 0, 8, 6, 0, 8, PATH), d.fill(11, 0, 8, 11, 0, 8, PATH)
    for x in (1, 2, 15, 16):
        d.flowerbed(x, 8, x, 8)
    return d


def marsh():
    """a net maker's cottage by the lake: weathered boards on stone, and a covered porch on the water side with the nets"""
    d = Home("marsh", 9, 14, 11, (4, 0, 10), "south")
    st = Style(wall="stripped_spruce_wood", frame="spruce", tile="waxed_weathered_cut_copper", trim="spruce", base="cobblestone", floor="spruce_planks", shutter="oak", box="oak")
    d.plinth(1, 3, 7, 9, st), d.room(1, 3, 7, 9, 2, 3, st, bay=3, wall=lambda x, y, z: "cobblestone" if y == 2 else "white_terracotta")
    d.gable(1, 3, 7, 9, 6, "z", st, wall="stripped_spruce_wood[axis=x]")
    d.door(4, 9, "south", "spruce"), d.door(4, 3, "north", "spruce", step=False)
    d.window(2, 3, 9, "south", st, 2, box=True, shut=False), d.window(6, 3, 9, "south", st, 2, box=True, shut=False), d.window(7, 3, 5, "east", st, 2), d.window(1, 3, 5, "west", st, 2), d.window(6, 3, 3, "north", st, 2, box=False, shut=False)
    d.put(4, 8, 9, "glass_pane"), d.put(4, 8, 3, "glass_pane")
    # the porch towards the lake
    d.fill(0, 0, 0, 8, 0, 2, "grass_block"), d.fill(1, 1, 0, 7, 1, 2, "spruce_planks"), d.fill(1, 1, 0, 7, 1, 0, "spruce_slab[type=top]")
    for x in (1, 4, 7):
        d.fill(x, 2, 0, x, 4, 0, "spruce_fence")
    d.fill(0, 5, 0, 8, 5, 2, "waxed_weathered_cut_copper_slab[type=bottom]"), d.fill(0, 5, 0, 8, 5, 0, "spruce_slab[type=bottom]")
    d.fill(5, 2, 0, 6, 3, 0, "lilis_lucky_lures:fish_net_fence"), d.put(2, 2, 0, "lilis_lucky_lures:fish_net_fence")
    d.tall(6, 2, 2, "lilis_lucky_lures:hanging_frame[facing=north]")
    d.put(7, 2, 2, "barrel[facing=up]"), d.put(7, 2, 1, "lilis_lucky_lures:fish_trap"), d.put(7, 3, 2, "lilis_lucky_lures:fish_trap"), d.put(5, 2, 2, "lilis_lucky_lures:fish_bag[facing=north]"), d.put(1, 2, 2, "another_furniture:spruce_bench[facing=north,back=true,horizontal_1=single,horizontal_2=single]"), d.put(2, 2, 2, "aquaculture:tackle_box[facing=north]")
    d.lamp(4, 4, 1)
    # the hearth
    d.fill(0, 0, 7, 0, 5, 7, "cobblestone"), d.fill(1, 2, 6, 1, 4, 8, "cobblestone"), d.put(1, 2, 7, "campfire[lit=true,facing=east]"), d.put(1, 3, 7, "air"), d.stack(1, 7, 1, 7, 5, 9, block="cobblestone")
    # inside: one room, open to the rafters
    for z in (4, 6, 8):
        d.fill(2, 5, z, 6, 5, z, "stripped_spruce_log[axis=x]") if z == 6 else None
    d.put(2, 2, 4, "candlelight:cobblestone_kitchen_sink[facing=south,half=lower,filled=true]"), d.put(2, 3, 4, "candlelight:cobblestone_kitchen_sink[facing=south,half=upper,filled=true]"), d.put(3, 2, 4, "farmersdelight:stove[facing=south,lit=true]"), d.put(3, 3, 4, "farmersdelight:cooking_pot[facing=south,support=none]"), d.put(2, 2, 5, "farmersdelight:spruce_cabinet[facing=east,open=false]"), d.put(2, 3, 5, "farmersdelight:cutting_board[facing=east]")
    d.put(4, 2, 6, "handcrafted:spruce_table[shape=single,color=none]"), d.put(4, 3, 6, "handcrafted:wood_plate[facing=north,pieces=2]"), d.put(3, 2, 6, "another_furniture:spruce_chair[facing=east,tucked=false,variant=1]"), d.put(5, 2, 6, "another_furniture:spruce_chair[facing=west,tucked=false,variant=1]")
    d.bed(6, 2, 5, "north", "light_blue"), d.bed(6, 2, 7, "south", "cyan"), d.put(6, 2, 6, "handcrafted:spruce_nightstand[facing=west,color=none]"), d.put(6, 3, 6, "supplementaries:jar_boat[facing=west]")
    d.put(2, 2, 8, "furniture:copper_fish_tank[facing=east,part=foot]"), d.put(3, 2, 8, "furniture:copper_fish_tank[facing=east,part=head]"), d.put(5, 2, 8, "furniture:spruce_cabinet[facing=north,open=false]"), d.put(5, 4, 4, "handcrafted:salmon_trophy[facing=south]")
    d.fill(3, 2, 7, 4, 2, 7, "light_blue_carpet"), d.lamp(4, 4, 6)
    # the front: a net on a frame, a barrel for rain
    d.fill(0, 0, 10, 8, 0, 10, "grass_block"), d.put(4, 0, 10, PATH(4, 0, 10)), d.put(7, 1, 10, "barrel[facing=up]"), d.flowerbed(1, 10, 2, 10), d.put(5, 1, 10, "supplementaries:planter")
    return d


def oldlane():
    """the Fenns, three generations of them, and the Alders: two gables to the street"""
    return highstreet("oldlane", ("smooth_sandstone", "white_terracotta"), ("yellow", "blue"), True, "brick", "spruce", ((2, 4, 6, 7), (3, 5, 7)))


def lodge():
    """the miners' lodge: stone and squared logs, one hall below with a long table, a row of beds under the roof"""
    d = Home("lodge", 12, 18, 11, (8, 0, 10), "south")
    st = Style(wall="stripped_spruce_log[axis=x]", frame="spruce", tile="stone_brick", trim="spruce", base="cobblestone", floor="spruce_planks", shutter="spruce", box="spruce")
    rough = mix(("cobblestone", 5), ("stone", 2), ("andesite", 2), ("mossy_cobblestone", 1))
    d.plinth(1, 1, 10, 7, st), d.room(1, 1, 10, 7, 2, 3, st, wall=rough), d.floor(1, 1, 10, 7, 5, st)
    d.room(1, 1, 10, 7, 6, 3, st, wall=lambda x, y, z: f"stripped_spruce_log[axis={'x' if z in (1, 7) else 'z'}]")
    d.gable(1, 1, 10, 7, 10, "x", st, wall="spruce_planks")
    # the porch all along the front
    d.fill(1, 0, 8, 10, 0, 9, "dirt"), d.fill(1, 1, 8, 10, 1, 9, rough), d.fill(7, 1, 10, 9, 1, 10, "cobblestone_stairs[facing=north]")
    for x in (1, 5, 10):
        d.fill(x, 2, 9, x, 4, 9, "spruce_log[axis=y]")
    d.fill(0, 5, 8, 11, 5, 8, "stone_brick_slab[type=top]"), d.fill(0, 5, 9, 11, 5, 10, "stone_brick_slab[type=bottom]"), d.fill(1, 2, 9, 4, 2, 9, "air")
    d.fill(2, 2, 9, 4, 2, 9, "spruce_fence"), d.lamp(8, 4, 9), d.lamp(3, 4, 9)
    d.fill(2, 2, 8, 3, 2, 8, "coal_block"), d.put(2, 3, 8, "coal_block"), d.put(4, 2, 8, "raw_iron_block"), d.put(9, 2, 8, "barrel[facing=up]")
    d.door(8, 7, "south", "spruce", step=False), d.window(3, 3, 7, "south", st, 2, 2, box=False), d.window(6, 3, 7, "south", st, 2, box=False)
    d.window(3, 3, 1, "north", st, 2), d.window(10, 3, 4, "east", st, 2), d.window(10, 7, 4, "east", st, 2), d.window(3, 7, 1, "north", st, 2)
    for x in (3, 6, 8):
        d.window(x, 7, 7, "south", st, 2, box=True)
    d.hearth("west", 1, 4, 2, 15, "cobblestone")
    d.steps(9, 2, 2, "west", 4, "spruce"), d.under(9, 2, "west", 4, "spruce_planks")
    d.kitchen(((2, 2), (3, 2), (4, 2)), "south", "spruce", "smooth_stone")
    d.lay_table(4, 6, 5, "spruce", "brown"), d.bench(4, 6, 2, 6, "north", "spruce"), d.bench(4, 6, 2, 4, "south", "spruce"), d.lamp(5, 4, 5), d.lamp(8, 4, 4)
    for x in (2, 4, 6, 8):
        d.bed2(x, 6, 5, "south", ("brown", "gray", "brown", "gray")[x // 2 - 1], "spruce")
    d.bed2(2, 6, 3, "north", "gray", "spruce"), d.rail(6, 9, 6, 3, "spruce"), d.lamp(4, 9, 4, 1), d.lamp(8, 9, 4, 1)
    for x in (4, 8):
        d.fill(x, 9, 2, x, 9, 6, "stripped_spruce_log[axis=z]"), d.put(x, 8, 4, "lantern[hanging=true]")
    return d


def shepherds():
    """the shepherds' house, thatched, with an open shed for wool and hay under the slope of the roof"""
    d = Home("shepherds", 11, 17, 11, (7, 0, 10), "south")
    st = Style(wall="white_terracotta", frame="oak", tile="mud_brick", trim="oak", base="cobblestone", floor="oak_planks", shutter="oak", box="oak")
    low = lambda x, y, z: "cobblestone" if y == 2 else "white_terracotta"  # noqa: E731
    d.plinth(1, 1, 9, 6, st), d.room(1, 1, 9, 6, 2, 3, st, wall=low), d.room(1, 1, 9, 6, 6, 3, st), d.floor(1, 1, 9, 6, 5, st)
    d.gable(1, 1, 9, 6, 10, "x", st)
    # the shed
    d.fill(1, 0, 7, 5, 0, 9, PATH)
    for x in (1, 5):
        d.fill(x, 1, 9, x, 3, 9, "oak_log[axis=y]")
    d.fill(0, 5, 7, 6, 5, 7, "mud_brick_slab[type=bottom]"), d.fill(0, 4, 8, 6, 4, 8, "mud_brick_slab[type=top]"), d.fill(0, 4, 9, 6, 4, 10, "mud_brick_slab[type=bottom]")
    d.fill(1, 1, 8, 1, 1, 8, "oak_fence"), d.fill(1, 1, 7, 1, 1, 7, "oak_fence"), d.fill(2, 1, 9, 2, 1, 9, "oak_fence"), d.put(4, 1, 9, "oak_fence"), d.put(3, 1, 9, "oak_fence_gate[facing=south]")
    d.fill(2, 1, 7, 3, 1, 7, "hay_block"), d.put(2, 2, 7, "hay_block"), d.put(4, 1, 7, "white_wool"), d.put(5, 1, 7, "white_wool"), d.put(5, 2, 7, "brown_wool"), d.put(3, 3, 8, "lantern[hanging=true]")
    d.door(7, 6, "south", "oak"), d.put(8, 4, 7, "lantern[hanging=true]"), d.put(8, 5, 7, "oak_slab[type=bottom]"), d.put(7, 5, 7, "oak_slab[type=bottom]"), d.flowerbed(8, 7, 9, 7)
    d.window(3, 7, 6, "south", st, 2), d.window(6, 7, 6, "south", st, 2, 2), d.window(3, 7, 1, "north", st, 2), d.window(7, 7, 1, "north", st, 2), d.window(1, 3, 4, "west", st, 1), d.window(1, 7, 3, "west", st, 2, 2), d.window(3, 3, 1, "north", st, 1)
    d.hearth("east", 9, 4, 2, 15, "cobblestone")
    d.steps(7, 2, 2, "west", 4, "oak"), d.under(7, 2, "west", 4, "oak_planks")
    d.kitchen(((2, 3), (2, 4), (2, 5)), "east", "oak", "smooth_stone")
    d.lay_table(4, 5, 4, "oak", "white")
    for x in (4, 5):
        d.put(x, 2, 5, "another_furniture:oak_chair[facing=north,tucked=false,variant=2]")
    d.lamp(5, 4, 4)
    d.bed2(8, 6, 3, "north", "white", "oak"), d.bed2(7, 6, 5, "east", "light_gray", "oak"), d.bed2(2, 6, 4, "south", "white", "oak"), d.bed2(5, 6, 5, "west", "light_gray", "oak"), d.rail(4, 7, 6, 3, "oak")
    d.fill(5, 9, 2, 5, 9, 5, "stripped_oak_log[axis=z]"), d.put(5, 8, 4, "lantern[hanging=true]")
    return d


def farmhouse():
    """the farmhouse: ochre walls, its gable to the front over a veranda, a long table for everyone who works the fields"""
    d = Home("farmhouse", 11, 19, 12, (5, 0, 11), "south")
    st = Style(wall="yellow_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, floor="oak_planks", shutter="spruce", box="spruce")
    d.plinth(1, 1, 9, 7, st), d.room(1, 1, 9, 7, 2, 3, st, wall=lambda x, y, z: STONE(x, y, z) if y == 2 else "yellow_terracotta"), d.room(1, 1, 9, 7, 6, 3, st), d.floor(1, 1, 9, 7, 5, st)
    d.gable(1, 1, 9, 7, 10, "z", st)
    for z in (1, 7):
        d.fill(5, 11, z, 5, 12, z, "glass_pane")
    # the veranda
    d.fill(1, 0, 8, 9, 0, 9, "dirt"), d.fill(1, 1, 8, 9, 1, 9, "spruce_planks"), d.fill(4, 1, 10, 6, 1, 10, "spruce_stairs[facing=north]")
    for x in (1, 3, 7, 9):
        d.fill(x, 2, 9, x, 4, 9, "oak_fence")
    d.fill(1, 2, 9, 3, 2, 9, "oak_fence"), d.fill(7, 2, 9, 9, 2, 9, "oak_fence"), d.put(1, 2, 8, "oak_fence"), d.put(9, 2, 8, "oak_fence")
    d.fill(0, 5, 8, 10, 5, 8, "brick_slab[type=top]"), d.fill(0, 5, 9, 10, 5, 10, "brick_slab[type=bottom]"), d.lamp(5, 4, 9)
    d.put(8, 2, 8, "another_furniture:spruce_bench[facing=south,back=true,horizontal_1=single,horizontal_2=single]")
    d.door(5, 7, "south", "spruce", step=False), d.window(3, 3, 7, "south", st, 2), d.window(7, 3, 7, "south", st, 2), d.window(3, 3, 1, "north", st, 2), d.window(1, 3, 4, "west", st, 2), d.window(1, 7, 4, "west", st, 2), d.window(9, 7, 4, "east", st, 2)
    d.window(3, 7, 7, "south", st, 2), d.window(7, 7, 7, "south", st, 2), d.window(3, 7, 1, "north", st, 2), d.window(7, 7, 1, "north", st, 2)
    d.hearth("east", 9, 4, 2, 13)
    d.steps(7, 2, 2, "west", 4, "oak"), d.under(7, 2, "west", 4, "oak_planks")
    d.kitchen(((2, 3), (2, 4), (2, 5)), "east", "oak", "bricks")
    d.lay_table(4, 6, 4, "oak", "yellow"), d.bench(4, 6, 2, 5, "north", "oak"), d.bench(4, 6, 2, 3, "south", "oak"), d.lamp(5, 4, 4)
    for n, x in enumerate((2, 4, 6, 8)):
        d.bed2(x, 6, 5, "south", ("yellow", "green", "yellow", "green")[n], "oak")
    d.rail(4, 7, 6, 3, "oak"), d.fill(2, 9, 4, 8, 9, 4, "stripped_oak_log[axis=x]"), d.put(3, 8, 4, "lantern[hanging=true]"), d.put(7, 8, 4, "lantern[hanging=true]")
    # the front garden
    d.fill(0, 0, 10, 10, 0, 11, "grass_block"), d.fill(4, 0, 11, 6, 0, 11, PATH), d.flowerbed(1, 10, 3, 10), d.flowerbed(7, 10, 9, 10)
    return d


def moss():
    """the lakeside house: white stone and sea-green slate, pillars at the door, a glass room for plants with a terrace on top"""
    d = Home("moss", 14, 20, 11, (7, 0, 10), "south")
    st = Style(wall="smooth_quartz", frame="stripped_spruce_log", tile="dark_prismarine", trim="spruce", base=DRESSED, floor="spruce_planks", shutter="spruce", box="spruce")
    fine = lambda x, y, z: DRESSED(x, y, z) if y == 2 else PALE(x, y, z)  # noqa: E731
    d.plinth(9, 2, 13, 7, st, floor="polished_andesite"), d.plinth(1, 1, 9, 7, st)
    # the glass room
    d.room(9, 2, 13, 7, 2, 4, st, wall=lambda x, y, z: DRESSED(x, y, z) if y == 2 else "glass_pane", bay=2), d.fill(10, 6, 3, 12, 6, 6, "glass")
    d.room(1, 1, 9, 7, 2, 4, st, wall=fine), d.room(1, 1, 9, 7, 7, 3, st), d.floor(1, 1, 9, 7, 6, st)
    d.gable(1, 1, 9, 7, 11, "x", st)
    d.fill(9, 2, 4, 9, 4, 5, "air")
    # the terrace: a path of boards round the glass
    d.ring(10, 7, 2, 13, 7, 7, "twilightforest:spruce_banister[facing=north,shape=tall,extended=false]")
    for x, z, f in [(13, z, "east") for z in range(3, 7)]:
        d.put(x, 7, z, f"twilightforest:spruce_banister[facing={f},shape=tall,extended=false]")
    d.fill(10, 7, 2, 10, 7, 7, "air"), d.fill(10, 7, 2, 10, 7, 2, "twilightforest:spruce_banister[facing=north,shape=tall,extended=false]"), d.put(10, 7, 7, "twilightforest:spruce_banister[facing=north,shape=tall,extended=false]")
    d.fill(10, 6, 3, 12, 6, 4, "spruce_planks"), d.door(9, 4, "east", "spruce", y=7, step=False)
    # the entrance: pillars and a small gable of its own
    d.fill(5, 0, 8, 9, 0, 9, "dirt"), d.fill(5, 1, 8, 9, 1, 9, "polished_andesite"), d.fill(6, 1, 10, 8, 1, 10, "stone_brick_stairs[facing=north]")
    for x in (5, 9):
        d.fill(x, 2, 9, x, 5, 9, "quartz_pillar[axis=y]")
    d.gable(5, 8, 9, 9, 6, "z", st, into=("north",)), d.fill(5, 6, 8, 9, 6, 9, "spruce_planks"), d.lamp(7, 5, 9)
    d.door(7, 7, "south", "spruce", step=False), d.window(3, 3, 7, "south", st, 2, 2), d.window(3, 8, 7, "south", st, 2), d.window(3, 8, 1, "north", st, 2), d.window(7, 8, 1, "north", st, 2)
    d.window(5, 4, 1, "north", st, 1, 1, box=False, shut=False)
    d.hearth("west", 1, 4, 2, 16)
    # inside: the kitchen tucked in under the stairs
    d.steps(7, 2, 2, "west", 5, "spruce"), d.kitchen(((3, 2), (4, 2), (2, 2)), "south", "spruce", "quartz_block"), d.put(4, 3, 2, "air"), d.put(4, 3, 2, "farmersdelight:cooking_pot[facing=south,support=none]"), d.put(5, 2, 2, "spruce_planks"), d.put(5, 3, 2, "spruce_planks"), d.put(6, 2, 2, "spruce_planks")
    d.lay_table(5, 6, 5, "spruce", "light_blue")
    for x in (5, 6):
        d.put(x, 2, 4, "handcrafted:spruce_chair[facing=south,color=light_blue]")
    d.put(4, 2, 5, "handcrafted:spruce_chair[facing=east,color=light_blue]"), d.chandelier(5, 4, 5, 2, "spruce", 1), d.fill(2, 2, 3, 3, 2, 5, "light_blue_carpet"), d.lamp(11, 5, 5)
    # upstairs: a room each side of a wall
    d.fill(5, 7, 4, 5, 9, 6, "smooth_quartz"), d.put(5, 7, 4, "spruce_door[facing=west,half=lower,hinge=left,open=false]"), d.put(5, 8, 4, "spruce_door[facing=west,half=upper,hinge=left,open=false]")
    d.bed2(3, 7, 5, "south", "light_blue", "spruce", "left"), d.bed2(2, 7, 5, "south", "light_blue", "spruce", "right"), d.bed2(7, 7, 5, "south", "cyan", "spruce"), d.rail(3, 7, 7, 3, "spruce"), d.lamp(3, 9, 4), d.lamp(7, 9, 5)
    d.fill(2, 10, 4, 8, 10, 4, "stripped_spruce_log[axis=x]"), d.put(7, 9, 5, "air"), d.put(7, 9, 4, "lantern[hanging=true]")
    # hedges by the steps
    d.fill(0, 0, 8, 4, 0, 10, "grass_block"), d.fill(10, 0, 8, 13, 0, 10, "grass_block"), d.fill(5, 0, 10, 5, 0, 10, "grass_block"), d.fill(9, 0, 10, 9, 0, 10, "grass_block")
    d.fill(1, 1, 9, 4, 1, 9, "oak_leaves[persistent=true]"), d.flowerbed(1, 8, 2, 8, kinds=("white_tulip", "cornflower", "allium")), d.fill(10, 1, 9, 13, 1, 9, "oak_leaves[persistent=true]"), d.flowerbed(10, 8, 13, 8, kinds=("white_tulip", "cornflower", "allium"))
    return d


def northstreet():
    """two homes one over the other: brick below, plaster above, and a stair outside up to the second door"""
    d = Home("northstreet", 11, 18, 11, (3, 0, 10), "south")
    st = Style(wall="white_terracotta", frame="dark_oak", tile="brick", trim="dark_oak", base=DRESSED, floor="spruce_planks", shutter="dark_oak", box="dark_oak")
    d.plinth(1, 1, 9, 7, st), d.room(1, 1, 9, 7, 2, 3, st, wall="bricks"), d.room(1, 1, 9, 7, 6, 3, st), d.floor(1, 1, 9, 7, 5, st)
    d.gable(1, 1, 9, 7, 10, "x", st), d.gable(2, 5, 6, 7, 10, "z", st, into=("north",)), d.put(4, 11, 7, "glass_pane")
    # the stair and the gallery at its head
    d.fill(1, 0, 8, 9, 0, 9, "dirt"), d.fill(1, 1, 8, 5, 1, 8, "stone_bricks"), d.fill(1, 1, 9, 4, 1, 9, "stone_bricks")
    for n in range(5):
        x = 9 - n
        d.fill(x, 1, 9, x, 1 + n, 9, DRESSED), d.put(x, 1 + n, 9, "stone_brick_stairs[facing=west]")
    d.fill(1, 5, 8, 6, 5, 8, "dark_oak_slab[type=top]"), d.fill(1, 5, 9, 4, 5, 9, "dark_oak_slab[type=top]")
    d.fill(1, 6, 9, 3, 6, 9, "dark_oak_fence"), d.put(1, 6, 8, "dark_oak_fence"), d.put(6, 6, 8, "dark_oak_fence"), d.put(1, 7, 9, "lantern")
    for x in (1, 4):
        d.fill(x, 2, 9, x, 4, 9, "stripped_dark_oak_log[axis=y]")
    d.lamp(3, 4, 8), d.fill(2, 1, 10, 3, 1, 10, "stone_brick_stairs[facing=north]"), d.fill(6, 0, 8, 9, 0, 8, "grass_block"), d.flowerbed(6, 8, 9, 8)
    d.door(3, 7, "south", "dark_oak", step=False), d.door(4, 7, "south", "dark_oak", y=6, step=False)
    d.window(6, 3, 7, "south", st, 2, 2, box=True), d.window(7, 7, 7, "south", st, 2), d.window(2, 7, 7, "south", st, 2, box=False, shut=False)
    for y in (3, 7):
        d.window(3, y, 1, "north", st, 2), d.window(7, y, 1, "north", st, 2), d.window(9, y, 4, "east", st, 2)
        d.kitchen(((2, 2), (3, 2), (4, 2)), "south", "dark_oak", "smooth_stone", y - 1)
        d.put(4, y - 1, 4, "handcrafted:dark_oak_table[shape=single,color=%s]" % ("green" if y == 3 else "orange")), d.put(5, y - 1, 4, "another_furniture:dark_oak_chair[facing=west,tucked=false,variant=2]"), d.put(4, y - 1, 5, "another_furniture:dark_oak_chair[facing=north,tucked=false,variant=2]")
    d.hearth("west", 1, 4, 2, 15), d.hearth("west", 1, 4, 6, 15, out=False), d.fill(1, 5, 3, 1, 5, 5, "bricks")
    d.bed2(8, 2, 3, "north", "green", "dark_oak"), d.bed2(6, 2, 3, "north", "green", "dark_oak"), d.lamp(5, 4, 4)
    d.bed2(8, 6, 5, "south", "orange", "dark_oak", "left"), d.bed2(7, 6, 5, "south", "orange", "dark_oak", "right"), d.bed2(8, 6, 3, "north", "white", "dark_oak")
    d.fill(2, 9, 4, 8, 9, 4, "stripped_dark_oak_log[axis=x]"), d.put(5, 8, 4, "lantern[hanging=true]")
    return d


def morcar():
    """the fishmonger's cottage: an old boat, keel up, for a roof"""
    d = Home("morcar", 11, 15, 11, (5, 0, 10), "south")
    st = Style(wall="white_terracotta", frame="stripped_spruce_log", tile="spruce", trim="spruce", base="cobblestone", floor="spruce_planks", shutter="spruce", box="spruce")
    d.plinth(2, 1, 8, 8, st), d.room(2, 1, 8, 8, 2, 3, st, bay=3, wall=lambda x, y, z: "cobblestone" if y == 2 else "white_terracotta")
    # the hull: steep sides, a round bottom, a painted stripe, and the keel on top
    shell = {4: ((5, "spruce_planks"), (6, "warped_planks"), (7, "s")), 3: ((7, "dark_oak_planks"), (8, "s")), 2: ((8, "dark_oak_planks"), (9, "s")), 1: ((9, "dark_oak_planks"),), 0: ((9, "dark_oak_planks"), (10, "spruce_log[axis=z]"))}
    for z in range(0, 11):
        slim = 1 if z in (0, 9) else 9 if z == 10 else 0  # bow and stern draw in, the keel runs on
        for k, rows in shell.items():
            for side in (-1, 1) if k else (1,):
                x = 5 + side * (k - slim) if k else 5
                if k and k <= slim:
                    continue
                for y, b in rows:
                    d.put(x, y, z, f"dark_oak_stairs[facing={'east' if side < 0 else 'west'}]" if b == "s" else b)
    for z in (1, 8):  # the ends, boarded up
        for k, top in ((3, 6), (2, 7), (1, 8), (0, 8)):
            for x in {5 - k, 5 + k}:
                d.fill(x, 5, z, x, top, z, "stripped_spruce_wood[axis=x]")
        d.fill(5, 7, z, 5, 7, z, "glass_pane")
    d.door(5, 8, "south", "spruce"), d.window(3, 3, 8, "south", st, 2, box=True, shut=False), d.window(7, 3, 8, "south", st, 2, box=True, shut=False)
    d.window(2, 3, 3, "west", st, 1, shut=False), d.window(8, 3, 3, "east", st, 1, shut=False), d.window(8, 3, 6, "east", st, 1, shut=False)
    # the fire at the far end, its chimney behind the stern
    d.fill(4, 2, 1, 6, 4, 1, "cobblestone"), d.put(5, 2, 1, "campfire[lit=true,facing=south]"), d.put(5, 3, 1, "air"), d.fill(4, 0, 0, 6, 4, 0, "cobblestone"), d.stack(5, 0, 5, 0, 5, 11, block="cobblestone")
    d.kitchen(((3, 4), (3, 5), (3, 6)), "east", "spruce", "smooth_stone")
    d.put(5, 2, 4, "handcrafted:spruce_table[shape=single,color=none]"), d.put(5, 2, 5, "another_furniture:spruce_chair[facing=north,tucked=false,variant=1]"), d.put(5, 2, 3, "another_furniture:spruce_chair[facing=south,tucked=false,variant=1]")
    d.bed(7, 2, 3, "north", "cyan"), d.bed(7, 2, 6, "south", "light_blue"), d.fill(3, 5, 5, 7, 5, 5, "stripped_spruce_log[axis=x]"), d.lamp(5, 4, 5)
    # outside: where the catch dries
    d.tall(9, 1, 9, "lilis_lucky_lures:hanging_frame[facing=south]"), d.put(8, 1, 9, "barrel[facing=up]"), d.put(2, 1, 9, "lilis_lucky_lures:fish_trap"), d.fill(1, 1, 3, 1, 1, 5, "lilis_lucky_lures:fish_net_fence")
    return d


HOMES = {f.__name__: f for f in (lodge, oldlane, shepherds, farmhouse, osric, moss, northstreet, highstreet, marsh, morcar)}
