"""Shops in houses of Reece where nobody lived (Dylan, 2026-12-31: "replace some of the old uninhabited houses with specialized shops").

Drawn as the homes are (homes.py) and built the same way (settle.py, build_homes.py), but with their goods in them: a shop without its
wares is only another house.
"""
from draft import noise
from homes import PINK, QUARTZ, STONE, WHITE, Home, reece


class Shop(Home):
    def bare(self):
        return self

    def rack(self, x, y, z, size, facing, *bottles):
        """a wine rack with those bottles in it"""
        room = {"small": 4, "mid": 0, "big": 9}[size]
        self.put(x, y, z, f"vinery:oak_wine_rack_{size}[facing={facing}" + (",open=false]" if size == "mid" else "]"))
        if room:
            self.nbt[x, y, z] = "{size:%d,Items:[%s]}" % (room, ",".join(f'{{Slot:{n}b,id:"vinery:{bottles[n % len(bottles)]}",Count:1b}}' for n in range(room) if bottles[n % len(bottles)]))


def icecream():
    """a small house on the shore with a hatch to the street, the ices in a row under it, and tables behind by the water"""
    d = Shop("icecream", 7, 11, 9, (5, 0, 8), "south")
    st = reece(QUARTZ, "spruce")
    # level with the street, so people can look into the tubs
    d.fill(0, 0, 3, 6, 0, 7, STONE), d.fill(1, 0, 4, 5, 0, 6, "smooth_quartz")
    d.room(0, 3, 6, 7, 1, 3, st, bay=9)
    d.fill(4, 1, 7, 4, 3, 7, "oak_log[axis=y]")
    d.gable(0, 3, 6, 7, 5, "x", st, over=0)
    d.door(5, 7, "south", "oak", y=1, step=False), d.door(5, 3, "north", "oak", y=1, step=False)
    d.put(5, 3, 7, "glass_pane"), d.put(5, 3, 3, "glass_pane")
    # the hatch
    for x, ice in ((1, "vanilla"), (2, "sweetberry"), (3, "chocolate")):
        d.put(x, 1, 7, f"alexscaves:{ice}_ice_cream[type=0]")
        d.fill(x, 2, 7, x, 3, 7, "air")
        d.put(x, 3, 8, f"supplementaries:awning_{'white' if x == 2 else 'pink'}[facing=south,slanted=true,bottom=false]")
    d.put(1, 2, 7, "bakery:waffle_block[facing=south,stack=6]"), d.put(3, 2, 7, "bakery:cake_stand[facing=south]")
    d.put(0, 1, 8, "supplementaries:planter"), d.put(0, 2, 8, "pink_tulip"), d.put(4, 1, 8, "supplementaries:planter"), d.put(4, 2, 8, "white_tulip")
    # inside: the keeper's side, a counter, and the way through to the back
    d.put(4, 1, 6, "handcrafted:oak_counter[facing=east,type=1,counter=quartz_block]"), d.put(4, 1, 5, "handcrafted:oak_counter[facing=east,type=2,counter=quartz_block]")
    d.put(4, 2, 5, "bakery:cupcake_display[facing=east]")
    d.put(1, 1, 4, "candlelight:cobblestone_kitchen_sink[facing=south,half=lower,filled=true]"), d.put(1, 2, 4, "candlelight:cobblestone_kitchen_sink[facing=south,half=upper,filled=true]")
    d.put(2, 1, 4, "handcrafted:oak_counter[facing=south,type=3,counter=quartz_block]"), d.put(2, 2, 4, "bakery:small_cooking_pot[facing=south]")
    d.put(1, 1, 5, "packed_ice"), d.put(1, 2, 5, "spruce_trapdoor[facing=east,half=bottom,open=false]")
    d.put(4, 2, 6, "bakery:jar[facing=east,stack=1]")  # nothing at 3, 1, 4: the keeper's way in
    d.lamp(2, 4, 5), d.lamp(5, 4, 5)
    for z in (3, 7):
        d.fill(0, 5, z, 0, 5, z, QUARTZ)
    d.window(0, 2, 5, "west", st, 2, box=False, shut=False), d.window(6, 2, 5, "east", st, 2, box=False, shut=False), d.window(2, 2, 3, "north", st, 2, box=True)
    # behind: a deck by the water
    d.fill(0, 0, 0, 6, 0, 2, "spruce_planks")
    for x, chairs in ((1, "pink"), (4, "white")):
        d.put(x, 1, 1, "bakery:iron_table")
        for a, side in ((x - 1, "east"), (x + 1, "west")):
            d.put(a, 1, 1, f"bakery:iron_chair[facing={side},half=lower]"), d.put(a, 2, 1, f"bakery:iron_chair[facing={side},half=upper]")
    for x in (0, 6):
        d.fill(x, 1, 0, x, 3, 0, "oak_fence"), d.put(x, 4, 0, "lantern")
    d.fill(1, 3, 0, 5, 3, 0, "supplementaries:rope_buntings")
    return d


def wineshop():
    """a broad house with its door in the middle, racks from floor to beam along the back, and an arbour at the side to try a glass in"""
    d = Shop("wineshop", 12, 14, 9, (6, 0, 8), "south")
    st = reece(WHITE, "oak")
    d.plinth(2, 1, 10, 7, st), d.room(2, 1, 10, 7, 2, 3, st, bay=9)
    for x in (5, 7):
        d.fill(x, 2, 7, x, 4, 7, "oak_log[axis=y]")
    d.gable(2, 1, 10, 7, 6, "x", st)
    d.door(6, 7, "south", "oak"), d.put(6, 4, 7, "glass_pane")
    d.window(3, 3, 7, "south", st, 2), d.window(9, 3, 7, "south", st, 2), d.window(10, 3, 5, "east", st, 2)
    # barrels and vines along the front
    d.put(9, 1, 8, "vinery:fermentation_barrel[facing=south]"), d.put(10, 1, 8, "vinery:dark_cherry_barrel[facing=up,open=false]")
    d.put(2, 1, 8, "vinery:grapevine_pot[stage=6,type=red]"), d.put(4, 1, 8, "vinery:grapevine_pot[stage=6,type=white]")
    # the racks
    red, white, sweet = "red_wine", "chenet_wine", "apple_wine"
    d.rack(3, 2, 2, "mid", "south"), d.rack(4, 2, 2, "mid", "south"), d.put(5, 2, 2, "vinery:fermentation_barrel[facing=south]"), d.put(6, 2, 2, "vinery:fermentation_barrel[facing=south]")
    d.rack(3, 3, 2, "big", "south", red, red, "noir_wine"), d.rack(4, 3, 2, "big", "south", white, sweet), d.rack(5, 3, 2, "big", "south", "noir_wine", red), d.rack(6, 3, 2, "big", "south", sweet, None, white)
    d.rack(3, 4, 2, "small", "south", "cherry_wine"), d.rack(4, 4, 2, "small", "south", red), d.rack(5, 4, 2, "small", "south", "mead"), d.rack(6, 4, 2, "small", "south", white, None)
    # the counter, with the keeper behind it
    for z, n in ((4, 1), (5, 2), (6, 3)):
        d.put(8, 2, z, f"handcrafted:oak_counter[facing=west,type={n},counter=spruce_planks]")
    d.put(8, 3, 4, "candlelight:wine_glass[stack=3]"), d.put(8, 3, 6, "vinery:wine_box[facing=west,open=true]")
    d.put(9, 2, 2, "vinery:apple_press[facing=south,half=lower]"), d.put(9, 3, 2, "vinery:apple_press[facing=south,half=upper]")
    d.put(9, 2, 6, "vinery:red_grape_bag[facing=west]"), d.put(8, 2, 2, "barrel[facing=up]"), d.put(8, 3, 2, "vinery:storage_pot[facing=south,open=false]")
    # a table to taste at
    d.put(4, 2, 5, "handcrafted:oak_table[shape=single,color=none]"), d.put(4, 3, 5, "candlelight:wine_glass[stack=2]")
    d.put(3, 2, 5, "another_furniture:oak_chair[facing=east,tucked=false,variant=1]"), d.put(5, 2, 5, "another_furniture:oak_chair[facing=west,tucked=false,variant=1]")
    d.fill(2, 5, 4, 10, 5, 4, "oak_log[axis=x]"), d.lamp(4, 4, 4), d.lamp(8, 4, 4)
    # the arbour
    d.fill(0, 0, 2, 1, 0, 6, STONE), d.fill(0, 1, 2, 1, 1, 6, STONE)
    d.door(2, 4, "west", "oak", step=False)
    for z in (2, 6):
        d.fill(0, 2, z, 0, 4, z, "oak_fence")
    for z in range(2, 7):
        d.fill(0, 5, z, 1, 5, z, "oak_log[axis=x]" if z % 2 == 0 else "vinery:grapevine_leaves[persistent=true]")
    d.put(0, 4, 3, "vinery:grapevine_leaves[persistent=true]"), d.put(0, 4, 5, "vinery:grapevine_leaves[persistent=true]")
    d.put(0, 2, 5, "handcrafted:oak_table[shape=single,color=none]"), d.put(0, 3, 5, "candlelight:wine_glass[stack=1]")
    d.put(1, 2, 6, "another_furniture:oak_chair[facing=north,tucked=false,variant=1]"), d.put(0, 2, 3, "another_furniture:oak_chair[facing=south,tucked=false,variant=1]"), d.lamp(0, 4, 4)
    d.put(1, 1, 7, "stone_brick_stairs[facing=north]"), d.put(1, 0, 7, STONE)
    return d


def pots(d, cells, flowers):
    for n, (x, y, z) in enumerate(cells):
        d.put(x, y, z, "potted_" + flowers[n % len(flowers)])


def chair(d, x, y, z, side, wood="oak"):
    """`side`: where whoever sits there looks"""
    d.put(x, y, z, f"another_furniture:{wood}_chair[facing={side},tucked=false,variant=1]")


def teahouse():
    """tea and coffee by the school: a fire with the kettle beside it, and tables in the sun at the side"""
    d = Shop("teahouse", 11, 13, 7, (4, 0, 6), "south")
    st = reece(WHITE, "spruce")
    d.plinth(1, 1, 7, 5, st), d.room(1, 1, 7, 5, 2, 3, st, bay=9)
    d.gable(1, 1, 7, 5, 6, "x", st)
    d.hearth("west", 1, 3, 2, 10)
    d.door(4, 5, "south", "oak"), d.put(4, 4, 5, "glass_pane")
    d.window(2, 3, 5, "south", st, 2), d.window(6, 3, 5, "south", st, 2)
    d.blocks.pop((3, 3, 6)), d.blocks.pop((3, 4, 6)), d.blocks.pop((5, 3, 6)), d.blocks.pop((5, 4, 6))  # room for the number by the door
    # the back wall: what it is brewed with and what it is brewed from
    d.put(3, 2, 2, "herbalbrews:stove[facing=south,lit=true]"), d.put(3, 3, 2, "herbalbrews:copper_tea_kettle[facing=south,lit=true,cooking=false]")
    d.put(4, 2, 2, "handcrafted:spruce_counter[facing=south,type=2,counter=oak_planks]"), d.put(4, 3, 2, "herbalbrews:tea_kettle[facing=south,lit=false,cooking=false]")
    d.put(5, 2, 2, "herbalbrews:tea_leaf_crate"), d.put(5, 3, 2, "supplementaries:sack[open=true]"), d.put(6, 2, 2, "supplementaries:sack[open=true]")
    d.put(2, 2, 2, "barrel[facing=up]"), d.put(2, 3, 2, "herbalbrews:potted_wild_coffee")
    d.fill(3, 4, 2, 5, 4, 2, "another_furniture:spruce_shelf[facing=south,horizontal=single]")
    # the counter and one table by the window
    d.put(5, 2, 4, "handcrafted:spruce_counter[facing=west,type=1,counter=oak_planks]"), d.put(5, 3, 4, "herbalbrews:coffee_block[facing=west]")
    d.put(2, 2, 4, "handcrafted:spruce_table[shape=single,color=none]"), d.put(2, 3, 4, "herbalbrews:green_tea_block[facing=south]"), chair(d, 3, 2, 4, "west", "spruce")
    d.lamp(4, 4, 3)
    for x in (4,):
        d.put(x, 5, 3, "oak_log[axis=z]"), d.put(x, 5, 2, "oak_log[axis=z]"), d.put(x, 5, 4, "oak_log[axis=z]")
    # outside: an awning, tables at the side
    d.fill(8, 0, 1, 10, 0, 5, STONE)
    d.door(7, 3, "east", "spruce", step=False), d.put(8, 1, 3, "stone_brick_stairs[facing=west]")
    for z, tea in ((1, "hibiscus_tea_block"), (5, "milk_coffee_block")):
        d.put(9, 1, z, "handcrafted:spruce_table[shape=single,color=none]"), d.put(9, 2, z, f"herbalbrews:{tea}[facing=south]"), chair(d, 8, 1, z, "east", "spruce"), chair(d, 10, 1, z, "west", "spruce")
    d.fill(10, 1, 3, 10, 3, 3, "oak_fence"), d.put(10, 4, 3, "lantern")
    d.put(1, 1, 6, "supplementaries:planter"), d.put(1, 2, 6, "fern"), d.put(7, 1, 6, "supplementaries:planter"), d.put(7, 2, 6, "azure_bluet")
    return d


def cheesery():
    """a dairy: cool stone half-way up the walls, wheels ripening all along the back, and the cauldron the curd is made in"""
    d = Shop("cheesery", 11, 14, 8, (5, 0, 7), "south")
    st = reece(lambda x, y, z: STONE(x, y, z) if y < 3 else WHITE, "oak")
    d.plinth(1, 1, 9, 6, st), d.room(1, 1, 9, 6, 2, 3, st, bay=9)
    for x in (4, 6):
        d.fill(x, 2, 6, x, 4, 6, "oak_log[axis=y]")
    d.gable(1, 1, 9, 6, 6, "x", st)
    d.door(5, 6, "south", "oak"), d.put(5, 4, 6, "glass_pane")
    d.window(2, 3, 6, "south", st, 2), d.window(8, 3, 6, "south", st, 2), d.window(9, 3, 4, "east", st, 2), d.window(1, 3, 4, "west", st, 2)
    # the wheels, on two shelves
    wheels = ("cheese_block", "goat_cheese_block", "sheep_cheese_block", "grain_cheese_block", "buffalo_cheese_block", "cheese_block", "sheep_cheese_block")
    for n, x in enumerate(range(2, 9)):
        d.put(x, 2, 2, f"handcrafted:oak_counter[facing=south,type={1 + n % 3},counter=oak_planks]" if x not in (4, 6) else "barrel[facing=up]")
        d.put(x, 3, 2, f"meadow:{wheels[n]}[facing=south,cuts={(0, 1, 0, 0, 2, 0, 1)[n]}]")
        d.put(x, 4, 2, "meadow:cheese_rack[facing=south]" if n % 2 == 0 else "air")
    # the making of it
    d.put(2, 2, 4, "meadow:cooking_cauldron[facing=east,lit=true,cooking=false,hanging=false]"), d.put(2, 2, 5, "meadow:cheese_form[facing=east,done=false,working=false]"), d.put(2, 2, 3, "meadow:can[facing=east,fluid=1]")
    # the counter
    for z, n in ((4, 1), (5, 2)):
        d.put(7, 2, z, f"handcrafted:oak_counter[facing=west,type={n},counter=quartz_block]")
    d.put(7, 3, 4, "meadow:cheese_block[facing=west,cuts=2]"), d.put(7, 3, 5, "meadow:cheese_tart[facing=west,cuts=1]"), d.put(8, 2, 5, "barrel[facing=up]")
    d.fill(5, 5, 2, 5, 5, 5, "oak_log[axis=z]"), d.lamp(5, 4, 4)
    # outside
    d.put(3, 1, 7, "meadow:can[facing=south,fluid=1]"), d.put(2, 1, 7, "meadow:can[facing=south,fluid=0]"), d.put(8, 1, 7, "meadow:wheelbarrow[facing=south]")
    return d


def flowershop():
    """a small house with its flowers out on the street, and a glasshouse behind it where they are raised"""
    d = Shop("flowershop", 9, 12, 9, (4, 0, 8), "south")
    st = reece(QUARTZ, "oak")
    d.fill(1, 0, 3, 7, 0, 7, STONE), d.fill(2, 0, 4, 6, 0, 6, "spruce_planks"), d.room(1, 3, 7, 7, 1, 3, st, bay=9)
    for x in (3, 5):
        d.fill(x, 1, 7, x, 3, 7, "oak_log[axis=y]")
    d.gable(1, 3, 7, 7, 5, "x", st)
    d.door(4, 7, "south", "oak", y=1, step=False), d.put(4, 3, 7, "glass_pane"), d.fill(4, 1, 3, 4, 2, 3, "air")
    d.window(2, 2, 7, "south", st, 2, box=False, shut=False), d.window(6, 2, 7, "south", st, 2, box=False, shut=False), d.window(7, 2, 5, "east", st, 2), d.window(1, 2, 5, "west", st, 2)
    # on the street, in two steps
    for x, a, b in ((1, "allium", "red_tulip"), (2, "oxeye_daisy", "poppy"), (6, "cornflower", "white_tulip"), (7, "pink_tulip", "blue_orchid")):
        d.put(x, 1, 8, "supplementaries:planter"), d.put(x, 2, 8, a if x in (1, 7) else b)
    for x in (2, 6):
        d.put(x, 3, 8, f"supplementaries:awning_{'green' if x == 2 else 'green'}[facing=south,slanted=true,bottom=false]")
    for x in (1, 7):
        d.put(x, 3, 8, "supplementaries:awning_white[facing=south,slanted=true,bottom=false]")
    # inside: flowers in steps along the west wall, the counter with the keeper behind it, and the way through to the glasshouse
    for z, lower in ((4, "peony[half=lower]"), (5, "allium"), (6, "rose_bush[half=lower]")):
        d.put(2, 1, z, "supplementaries:planter"), d.put(2, 2, z, lower)
        if "half" in lower:
            d.put(2, 3, z, lower.replace("lower", "upper"))
    d.put(3, 1, 4, "spruce_planks"), pots(d, [(3, 2, 4)], ("lily_of_the_valley",))
    d.put(5, 1, 6, "handcrafted:oak_counter[facing=west,type=1,counter=spruce_planks]"), d.put(5, 1, 5, "handcrafted:oak_counter[facing=west,type=2,counter=spruce_planks]")
    pots(d, [(5, 2, 6), (5, 2, 5)], ("poppy", "cornflower"))
    d.lamp(4, 4, 5)
    # the glasshouse
    d.fill(1, 0, 0, 7, 0, 2, STONE), d.fill(2, 0, 1, 6, 0, 2, "gravel"), d.fill(2, 1, 1, 6, 3, 2, "air")
    for x in range(1, 8):
        for z in range(0, 3):
            edge = x in (1, 7) or z == 0
            post = (x in (1, 4, 7) and z == 0)
            if edge:
                d.fill(x, 1, z, x, 3, z, "oak_log[axis=y]" if post else "glass")
            d.put(x, 4, z, "oak_log[axis=x]" if z == 0 else "oak_log[axis=z]" if x in (1, 4, 7) else "glass")
    for x, f in ((2, "red_tulip"), (3, "cornflower"), (5, "allium"), (6, "orange_tulip")):
        d.put(x, 0, 1, "dirt"), d.put(x, 1, 1, "rooted_dirt"), d.put(x, 2, 1, f)
    d.put(2, 1, 2, "composter[level=4]"), d.put(6, 1, 2, "water_cauldron[level=3]"), d.lamp(4, 3, 1)
    return d


def bookshop():
    """two floors of books: shelves to the ceiling below, and above a place to sit and read under the roof"""
    d = Shop("bookshop", 9, 17, 9, (4, 0, 8), "south")
    st = reece(WHITE, "spruce")
    d.plinth(1, 1, 7, 7, st), d.room(1, 1, 7, 7, 2, 3, st, bay=9), d.floor(1, 1, 7, 7, 5, st)
    d.room(1, 1, 7, 7, 6, 2, st, bay=9)
    d.gable(1, 1, 7, 7, 9, "z", st)
    for x in (3, 5):
        d.fill(x, 2, 7, x, 4, 7, "oak_log[axis=y]"), d.fill(x, 6, 7, x, 7, 7, "oak_log[axis=y]")
    d.door(4, 7, "south", "oak"), d.put(4, 4, 7, "glass_pane")
    d.window(2, 3, 7, "south", st, 2, shut=False), d.window(6, 3, 7, "south", st, 2, shut=False), d.window(4, 6, 7, "south", st, 2), d.window(1, 6, 4, "west", st, 2), d.window(7, 6, 4, "east", st, 2), d.window(4, 6, 1, "north", st, 2)
    # books below
    for y in (2, 3, 4):
        for x in range(2, 6):
            d.put(x, y, 2, "bookshelf" if noise(x, y, 2) < 0.75 else "chiseled_bookshelf[facing=south,slot_0_occupied=true,slot_1_occupied=true,slot_2_occupied=false,slot_3_occupied=true,slot_4_occupied=true,slot_5_occupied=true]")
        for z in (3, 4):
            d.put(2, y, z, "bookshelf")
    d.put(2, 2, 6, "handcrafted:spruce_table[shape=single,color=none]"), d.books(2, 3, 6, "south", 4)
    d.put(5, 2, 6, "handcrafted:spruce_counter[facing=west,type=1,counter=spruce_planks]"), d.books(5, 3, 6, "west", 3), d.put(6, 2, 6, "supplementaries:globe_sepia[facing=south]")
    d.steps(6, 2, 5, "north", 4, "spruce"), d.under(6, 5, "north", 4, "spruce_planks")
    d.lamp(4, 4, 4)
    # the reading room
    for z in range(2, 6):
        d.put(6, 5, z, "air" if z > 2 else "spruce_stairs[facing=north]")
    d.fill(5, 6, 3, 5, 6, 5, "spruce_fence")
    d.put(2, 6, 5, "another_furniture:red_sofa[facing=east,type=right]"), d.put(2, 6, 6, "another_furniture:red_sofa[facing=east,type=left]")
    d.fill(3, 6, 5, 3, 6, 6, "red_carpet")
    d.put(2, 6, 2, "bookshelf"), d.put(2, 7, 2, "bookshelf"), d.put(3, 6, 2, "bookshelf"), d.put(3, 7, 2, "supplementaries:hourglass[facing=up]"), d.put(5, 6, 2, "lectern[facing=south,has_book=false]")
    d.lamp(3, 9, 4, 2)
    d.put(2, 1, 8, "supplementaries:planter"), d.put(2, 2, 8, "fern"), d.put(6, 1, 8, "barrel[facing=up]"), d.books(6, 2, 8, "south", 4)
    return d


def petshop():
    """a narrow house with beds, bowls and baskets, and a fenced yard at its side for the animals"""
    d = Shop("petshop", 9, 13, 9, (3, 0, 8), "south")
    st = reece(WHITE, "oak")
    d.fill(1, 0, 1, 5, 0, 7, STONE), d.fill(2, 0, 2, 4, 0, 6, "spruce_planks"), d.room(1, 1, 5, 7, 1, 3, st, bay=9)
    d.fill(1, 1, 4, 1, 3, 4, "oak_log[axis=y]")
    d.gable(1, 1, 5, 7, 5, "z", st)
    d.door(3, 7, "south", "oak", y=1, step=False), d.put(3, 3, 7, "glass_pane"), d.door(5, 5, "east", "oak", y=1, step=False), d.put(5, 3, 5, "glass_pane")
    d.window(2, 2, 7, "south", st, 2, box=False, shut=False), d.window(4, 2, 7, "south", st, 2, box=False, shut=False), d.window(3, 2, 1, "north", st, 2)
    d.window(1, 2, 2, "west", st, 2, shut=False), d.window(1, 2, 6, "west", st, 2, shut=False), d.window(5, 2, 2, "east", st, 2, shut=False, box=False)
    # inside
    for z, c in ((2, "red"), (3, "light_blue")):
        d.put(2, 1, z, f"domesticationinnovation:pet_bed_{c}[facing=east]")
    d.put(4, 1, 2, "supplementaries:cage"), d.put(4, 1, 3, "domesticationinnovation:pet_bed_yellow[facing=west]")
    d.put(3, 1, 2, "farm_and_charm:pet_bowl[facing=south,food_type=cat,has_name_tag=false]")
    d.put(2, 1, 5, "handcrafted:oak_counter[facing=east,type=1,counter=spruce_planks]"), d.put(2, 1, 4, "handcrafted:oak_counter[facing=east,type=2,counter=spruce_planks]"), d.put(2, 2, 4, "farm_and_charm:pet_bowl[facing=east,food_type=dog,has_name_tag=false]")
    d.put(2, 1, 6, "barrel[facing=up]"), d.put(4, 1, 6, "supplementaries:sack[open=true]")
    d.lamp(3, 4, 4)
    # the yard
    d.fill(6, 0, 1, 8, 0, 7, "grass_block")
    for z in range(1, 8):
        d.put(8, 1, z, "oak_fence")
    for x in (6, 7):
        d.put(x, 1, 1, "oak_fence"), d.put(x, 1, 7, "oak_fence" if x == 6 else "oak_fence_gate[facing=south,open=false]")
    d.put(6, 1, 2, "hay_block[axis=y]"), d.put(7, 1, 2, "hay_block[axis=x]"), d.put(6, 2, 2, "domesticationinnovation:pet_bed_orange[facing=south]"), d.put(6, 1, 3, "farm_and_charm:pet_bowl[facing=east,food_type=dog,has_name_tag=false]")
    d.put(7, 1, 4, "water_cauldron[level=3]"), d.put(8, 2, 7, "lantern"), d.put(8, 2, 1, "lantern")
    return d


SHOPS = {f.__name__: f for f in (icecream, wineshop, teahouse, cheesery, flowershop, bookshop, petshop)}
