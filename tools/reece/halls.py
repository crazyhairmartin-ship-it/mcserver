"""Reece's own buildings, each drawn for the character or trade it belongs to. town.py sets them on their plots.

    HALLS[name]() -> Draft

Every Draft is drawn facing the side its `front` names; the plan's "front" turns it. Quest characters who move in are
marked with npc().
"""
from draft import BACK, DIRS, Draft, Style, mix, noise, short

STONE = mix(("stone_bricks", 6), ("cracked_stone_bricks", 2), ("mossy_stone_bricks", 2), ("cobblestone", 1))
PATH = mix(("dirt_path", 5), ("cobblestone", 3), ("mossy_cobblestone", 2), ("gravel", 1))


def smithy():
    """Reece's great forge: a stone hall with rooms above, and an open forge under its own roof beside it"""
    d = Draft("smithy", 14, 20, 14, (6, 0, 12), "south")
    st = Style(wall="white_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, shutter="spruce")
    d.plinth(0, 1, 7, 9, st, floor="stone_bricks")
    d.room(0, 1, 7, 9, 2, 3, st, wall=STONE)
    d.room(0, 1, 7, 9, 6, 3, st)
    d.fill(1, 5, 2, 6, 5, 8, "spruce_planks")
    d.gable(0, 1, 7, 9, 10, "x", st)
    # the forge: posts, a lower roof, all open to the yard
    d.fill(8, 1, 1, 13, 1, 9, mix(("stone_bricks", 3), ("andesite", 2), ("cobblestone", 2)))
    for x, z in ((13, 1), (13, 5), (13, 9), (10, 9), (8, 9), (10, 1)):
        d.fill(x, 2, z, x, 5, z, "oak_log[axis=y]")
    for z in (1, 9):
        d.fill(8, 5, z, 13, 5, z, "oak_log[axis=x]")
    d.fill(13, 5, 2, 13, 5, 8, "oak_log[axis=z]")
    d.fill(8, 2, 1, 13, 4, 1, STONE)
    d.rooms.append((7, 2, 1, 14, 5, 9))
    d.gable(8, 1, 13, 9, 6, "x", st, wall="spruce_planks", into=("west",))
    # the hearth and its chimney, through the roof
    d.fill(9, 2, 1, 12, 2, 3, "bricks")
    d.fill(9, 3, 1, 12, 4, 2, "bricks")
    d.fill(10, 2, 2, 11, 2, 3, "magma_block")
    d.fill(10, 3, 2, 11, 3, 3, "air")
    d.put(10, 2, 3, "campfire[lit=true]"), d.put(11, 2, 3, "campfire[lit=true]")
    d.fill(9, 5, 1, 12, 7, 3, "bricks")
    d.fill(11, 8, 3, 11, 14, 3, "bricks"), d.put(11, 15, 3, "campfire[lit=true]")
    d.put(9, 2, 3, "blast_furnace[facing=south,lit=true]"), d.put(12, 2, 3, "blast_furnace[facing=south]")
    d.put(11, 2, 6, "anvil[facing=east]"), d.put(9, 2, 7, "smithing_table"), d.put(12, 2, 7, "water_cauldron[level=3]")
    d.put(9, 2, 5, "grindstone[face=floor,facing=east]"), d.put(12, 2, 5, "barrel[facing=up]")
    for x in (9, 12):
        d.lamp(x, 4, 5)
    # indoors: the shop below, two beds above
    d.door(6, 9, "south", "oak")
    d.fill(7, 2, 5, 7, 3, 5, "air")
    d.windows(0, 1, 7, 9, 3, st, sides=("south", "west"), skip={(6, 9)})
    d.windows(0, 1, 7, 9, 7, st, sides=("south", "north", "west"))
    d.ladder(1, 2, 2, 5, "south")
    d.fill(3, 2, 2, 5, 2, 2, "barrel[facing=up]")
    d.put(2, 2, 6, "chiseled_bookshelf[facing=east]"), d.put(4, 2, 5, "spruce_slab[type=top]"), d.put(5, 2, 5, "spruce_slab[type=top]")
    d.put(5, 3, 5, "lantern"), d.lamp(3, 4, 5)
    d.bed(4, 6, 3, "north"), d.bed(2, 6, 6, "south")
    d.put(6, 6, 2, "chest[facing=west]"), d.lamp(3, 9, 5), d.put(5, 6, 8, "crafting_table")
    # the yard: coal, iron, and a piece of the Nether its keeper brought home
    d.fill(0, 0, 10, 13, 0, 13, PATH)
    for x, z, h in ((1, 11, 2), (2, 11, 1), (1, 12, 1), (0, 11, 1)):
        d.fill(x, 1, z, x, h, z, "coal_block" if (x + z) % 2 == 0 else "deepslate_coal_ore")
    d.put(3, 1, 12, "raw_iron_block"), d.put(3, 1, 11, "barrel[facing=up]")
    for x, y, b in ((9, 1, "obsidian"), (10, 1, "crying_obsidian"), (11, 1, "obsidian"), (12, 1, "obsidian"), (9, 2, "crying_obsidian"), (9, 3, "obsidian"),
                    (9, 4, "obsidian"), (12, 2, "obsidian"), (10, 5, "crying_obsidian"), (9, 5, "obsidian")):
        d.put(x, y, 12, b)
    d.put(12, 3, 12, "polished_blackstone_brick_wall"), d.put(8, 1, 12, "gold_block"), d.put(13, 1, 12, "magma_block")
    d.put(8, 0, 13, "netherrack"), d.put(10, 0, 13, "netherrack"), d.put(12, 0, 13, "magma_block"), d.put(11, 0, 11, "netherrack")
    d.sign(5, 3, 10, "west", "", "", "Great Forge", "of Reece", wood="spruce", hanging=True)
    d.npc("vesna", 8, 2, 8, "south")
    return d


def school():
    """a schoolroom under a bell, joined to a two-storey library"""
    d = Draft("school", 25, 21, 12, (19, 0, 9), "south")
    st = Style(wall="pink_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, shutter="spruce")
    lib = Style(wall=STONE, frame="oak", tile="brick", trim="spruce", base=STONE, floor="oak_planks", box="oak")
    # the schoolroom, east
    d.plinth(10, 1, 24, 8, st, floor="oak_planks")
    d.room(10, 1, 24, 8, 2, 5, st)
    d.gable(10, 1, 24, 8, 7, "x", st, into=("west",))
    # the library, west, taller, with a reading bay to the south
    d.plinth(0, 0, 10, 8, lib)
    d.room(0, 0, 10, 8, 2, 4, lib, bay=5)
    d.room(0, 0, 10, 8, 7, 4, lib, bay=5, wall="white_terracotta")
    d.floor(0, 0, 10, 8, 6, lib)
    d.gable(0, 0, 10, 8, 12, "z", lib, wall="white_terracotta")
    d.plinth(3, 8, 7, 11, lib)
    for y in (2, 3, 4):
        for x, z in ((3, 9), (3, 10), (7, 9), (7, 10), (4, 11), (5, 11), (6, 11)):
            d.put(x, y, z, "glass_pane" if y > 2 else "bookshelf")
        for x in (3, 7):
            d.put(x, y, 11, "oak_log[axis=y]")
        d.fill(4, y, 8, 6, y, 10, "air")
    d.fill(3, 5, 9, 7, 5, 11, "spruce_slab[type=bottom]")
    d.fill(4, 5, 9, 6, 5, 10, "spruce_slab[type=double]")
    d.put(4, 2, 10, "oak_stairs[facing=west]"), d.put(6, 2, 10, "oak_stairs[facing=east]"), d.lamp(5, 4, 9)
    # books, books
    for z in range(1, 8):
        if z != 4:
            d.fill(1, 2, z, 1, 4, z, "bookshelf"), d.fill(1, 7, z, 1, 9, z, "bookshelf")
    for x in (3, 5, 7):
        d.fill(x, 2, 2, x, 3, 4, "bookshelf")
        d.put(x, 4, 3, "lantern")
    d.put(4, 2, 6, "lectern[facing=south]"), d.put(8, 2, 6, "cartography_table"), d.ladder(9, 1, 2, 6, "south")
    for x, y, z in ((4, 7, 4), (7, 7, 4)):
        d.table(x, y, z, "oak"), d.put(x, y + 1, z, "oak_pressure_plate")
    d.put(4, 8, 4, "candle[candles=3,lit=true]"), d.lamp(5, 11, 4, 2)
    d.fill(3, 7, 1, 7, 8, 1, "bookshelf")
    d.bed(8, 7, 6, "south", "blue")
    d.windows(0, 0, 10, 8, 3, lib, sides=("north", "west"), bay=5)
    d.windows(0, 0, 10, 8, 8, lib, bay=5)
    d.fill(10, 2, 5, 10, 3, 5, "air")
    d.put(10, 4, 5, "oak_log[axis=z]")
    # benches facing the board
    d.fill(23, 3, 3, 23, 5, 6, "green_terracotta"), d.put(22, 2, 5, "lectern[facing=west]")
    for x in (13, 15, 17):
        for z in (2, 3, 5, 6):
            d.put(x, 2, z, "oak_stairs[facing=west]"), d.put(x + 1, 2, z, "oak_slab[type=top]")
    d.put(21, 2, 2, "chiseled_bookshelf[facing=south]"), d.put(20, 2, 2, "flower_pot"), d.put(22, 2, 7, "potted_fern")
    for x in (13, 17, 21):
        d.lamp(x, 6, 4)
    d.door(19, 8, "south", "oak", wide=2)
    d.windows(10, 1, 24, 8, 3, st, sides=("north", "south", "east"), skip={(19, 8), (20, 8)}, tall=3)
    # the bell turret
    for x in (16, 18):
        for z in (3, 6):
            d.fill(x, 11, z, x, 14, z, "stripped_oak_log[axis=y]")
    d.fill(16, 11, 3, 18, 11, 6, "spruce_planks")
    for z in (4, 5):
        d.put(16, 11, z, "stripped_oak_log[axis=z]"), d.put(18, 11, z, "stripped_oak_log[axis=z]")
    d.fill(17, 12, 3, 17, 13, 6, "air")
    d.put(17, 14, 4, "stripped_oak_log[axis=z]"), d.put(17, 14, 5, "stripped_oak_log[axis=z]")
    d.put(17, 14, 3, "stripped_oak_log[axis=z]"), d.put(17, 14, 6, "stripped_oak_log[axis=z]")
    d.put(17, 13, 4, "bell[attachment=ceiling,facing=north]")
    for z in range(2, 8):
        d.put(15, 15, z, "spruce_stairs[facing=east]"), d.put(19, 15, z, "spruce_stairs[facing=west]")
        d.put(16, 16, z, "brick_stairs[facing=east]"), d.put(18, 16, z, "brick_stairs[facing=west]")
        d.put(17, 16, z, "spruce_planks"), d.put(17, 17, z, "spruce_slab[type=bottom]")
        for x in (16, 17, 18):
            d.put(x, 15, z, "spruce_planks")
    # the yard
    d.fill(18, 0, 9, 21, 0, 11, PATH)
    d.flowerbed(11, 9, 16, 9)
    d.fill(11, 0, 9, 16, 0, 9, "rooted_dirt")
    d.put(23, 1, 10, "hay_block"), d.put(22, 1, 11, "oak_stairs[facing=south]"), d.put(23, 1, 11, "oak_stairs[facing=south]")
    d.sign(18, 3, 9, "west", "", "Reece School", "& Library", "", wood="oak", hanging=True)
    return d


def stump():
    """Mother Rue's house: a squat old stump gone back to the forest. Roots sprawl out from it, moss runs down one side,
    shelf fungus grows on the other and a great red mushroom stands on top"""
    import math
    d = Draft("stump", 14, 19, 17, (13, 0, 9), "east")
    cx, cz, top = 6, 8, 8
    dist = lambda x, z: math.hypot(x - cx, z - cz)
    turned = lambda x, z: math.degrees(math.atan2(z - cz, x - cx)) % 360  # 0 = east, where the door is; 90 = south
    apart = lambda a, b: abs((a - b + 180) % 360 - 180)

    def bark(x, y, z):
        r = noise(x, y // 2, z, 3)
        return "stripped_spruce_log[axis=y]" if r < .28 else "dark_oak_log[axis=y]" if r < .42 else "spruce_log[axis=y]"

    def rim(x, z):
        a = turned(x, z)
        return top + round(1.2 * math.cos(math.radians(a * 3 + 40)) + (noise(x, 1, z, 6) * 2.4 - .8) + (1.2 if apart(a, 180) < 70 else 0))
    # the ground: forest floor
    for x in range(14):
        for z in range(17):
            if dist(x, z) < 8.6:
                n = noise(x, 0, z, 12)
                d.put(x, 0, z, "podzol" if n < .45 else "moss_block" if n < .7 else "coarse_dirt")
                if noise(x, 1, z, 13) < .22 and dist(x, z) > 5.6:
                    d.put(x, 1, z, ("fern", "grass", "fern", "brown_mushroom", "azure_bluet")[int(noise(x, 2, z, 14) * 5)])
    # the trunk, a little wider at the foot
    for x in range(14):
        for z in range(17):
            r = dist(x, z)
            for y in range(1, top + 5):
                out = 5.7 if y <= 2 else 5.35 if y <= 5 else 5.05
                if r > out:
                    continue
                if r > 4.2:
                    if y <= rim(x, z):
                        d.put(x, y, z, bark(x, y, z))
                elif y == 1:
                    d.put(x, y, z, "spruce_planks" if noise(x, y, z) < .75 else "moss_block")
                elif y == 5:
                    d.put(x, y, z, "spruce_planks")
                elif y == top:  # the cut, sunk inside the rim: moss over old wood
                    d.put(x, y, z, "moss_block" if noise(x, y, z, 5) < .6 else "stripped_spruce_wood")
                elif y < top:
                    d.put(x, y, z, "air")
            if 4.2 < r <= 5.35 and noise(x, 0, z, 15) < .55:
                h = rim(x, z)
                d.put(x, h + 1, z, "moss_carpet")
    # roots: each runs out and down, and ends in a stair
    for a, long in ((38, 4), (72, 3), (105, 4), (140, 3), (172, 2), (205, 3), (238, 4), (270, 3), (300, 4), (328, 4)):
        side = ("east", "south", "west", "north")[round(a / 90) % 4]
        last = None
        for n in range(0, long * 2 + 1):
            r = 5.2 + n / 2
            bend = a + 9 * math.sin(n * .9 + a)
            x, z = round(cx + r * math.cos(math.radians(bend))), round(cz + r * math.sin(math.radians(bend)))
            if (x, z) == last or dist(x, z) < 5.2 or apart(turned(x, z), 0) < 24:
                continue
            last = (x, z)
            high = max(0, 3 - round(n * 3 / (long * 2)))
            for y in range(1, high + 1):
                d.put(x, y, z, bark(x, y, z))
            d.put(x, high + 1, z, f"spruce_stairs[facing={BACK[side]}]" if n > 1 else "moss_carpet" if noise(x, 5, z) < .5 else bark(x, high, z))
    # moss, running down the south-east side from the rim to the ground
    for x in range(14):
        for z in range(17):
            a, r = turned(x, z), dist(x, z)
            for y in range(1, top + 4):
                lean = 48 + (top - y) * 2.2
                if apart(a, lean) < 13 + 5 * noise(x, y, z, 17) - (4 if y > top else 0) and short(d.at(x, y, z)).endswith("_log"):
                    d.put(x, y, z, "moss_block")
            if apart(a, 66) < 16 and 5.3 < r < 8:
                step = max(1, round(8.4 - r))
                for y in range(1, step):
                    d.put(x, y, z, "moss_block" if noise(x, y, z, 18) < .8 else bark(x, y, z))
                d.put(x, step, z, "moss_carpet")
    # shelf fungus on the north-east side
    for y, a, w in ((4, 322, 2), (6, 312, 2), (7, 334, 1)):
        x0, z0 = cx + 5.4 * math.cos(math.radians(a)), cz + 5.4 * math.sin(math.radians(a))
        for x in range(14):
            for z in range(17):
                r = math.hypot(x - x0, z - z0)
                if r <= w + .3 and dist(x, z) > 4.9:
                    d.put(x, y, z, "stripped_acacia_wood" if r <= w - .6 else "acacia_slab[type=bottom]")
    # the door: mossy steps, an awning, two lanterns
    for y in (2, 3):
        for z in (8, 9, 10):
            d.put(11, y, z, "air"), d.put(12, y, z, "air")
        d.put(10, y, 9, "air")
    d.fill(11, 2, 8, 11, 4, 8, "spruce_log[axis=y]"), d.fill(11, 2, 10, 11, 4, 10, "spruce_log[axis=y]"), d.fill(11, 4, 9, 11, 4, 9, "stripped_spruce_log[axis=z]")
    d.fill(11, 1, 8, 11, 1, 10, "spruce_planks")
    d.door(11, 9, "east", "warped", step=False)
    d.fill(12, 1, 8, 12, 1, 10, "mossy_cobblestone_slab[type=bottom]"), d.put(12, 1, 9, "mossy_cobblestone_stairs[facing=west]")
    d.put(13, 0, 8, "mossy_cobblestone"), d.put(13, 0, 9, "cobblestone"), d.put(13, 0, 10, "coarse_dirt"), d.put(13, 1, 9, "air"), d.put(13, 1, 8, "air"), d.put(13, 1, 10, "air")
    for z in range(6, 13):
        d.put(12, 5, z, "spruce_slab[type=bottom]" if z % 3 else "mangrove_slab[type=bottom]")
        if 7 <= z <= 11:
            d.put(12, 5, z, "mangrove_stairs[facing=west]"), d.put(13, 4, z, "mangrove_slab[type=top]" if z % 2 else "spruce_slab[type=top]"), d.put(12, 4, z, "air")
    d.put(12, 6, 8, "mangrove_slab[type=bottom]"), d.put(12, 6, 9, "spruce_slab[type=bottom]")
    d.put(13, 3, 7, "lantern[hanging=true]"), d.put(13, 3, 11, "lantern[hanging=true]")
    # windows: green light behind warped shutters
    for x, y, z, side in ((11, 7, 9, "east"), (6, 3, 13, "south"), (6, 7, 13, "south"), (6, 3, 3, "north"), (1, 7, 8, "west"), (9, 7, 4, "north")):
        i, k = DIRS[side]
        for n in range(3):  # find the bark
            if short(d.at(x + i * n, y, z + k * n)).endswith("_log"):
                x, z = x + i * n, z + k * n
                break
        d.put(x, y, z, "green_stained_glass")
        if (x + i, y, z + k) not in d.blocks:
            d.put(x + i, y, z + k, f"warped_trapdoor[facing={side},open=true,half=bottom]")
    # the mushroom: a bent white stem and a cap over it
    for x, y, z in ((6, 9, 10), (6, 10, 10), (6, 11, 9), (6, 10, 9), (6, 12, 9), (6, 13, 9)):
        d.put(x, y, z, "mushroom_stem")
    for x in range(2, 11):
        for z in range(5, 14):
            r = max(abs(x - 6), abs(z - 9)) + min(abs(x - 6), abs(z - 9)) * .5
            if r <= 3 and (x, z) != (6, 9):
                d.put(x, 13, z, "red_mushroom_block")
            if r <= 1.6:
                d.put(x, 14, z, "red_mushroom_block")
    for x, z in ((4, 6), (8, 6), (3, 9), (8, 5), (4, 11), (9, 8)):
        if short(d.at(x, top, z)) in ("moss_block", "stripped_spruce_wood"):
            d.put(x, top + 1, z, ("red_mushroom", "fern", "allium", "moss_carpet", "fern", "red_tulip")[(x * 5 + z) % 6])
    # her chimney, poking up through the cut
    d.fill(3, 2, 6, 3, top + 2, 6, mix(("mossy_cobblestone", 3), ("cobblestone", 3))), d.put(3, top + 3, 6, "campfire[lit=true]")
    # downstairs: herbs, a still, a cauldron over the fire
    d.put(3, 2, 7, "campfire[lit=true]"), d.put(4, 2, 5, "water_cauldron[level=3]"), d.put(5, 2, 5, "brewing_stand"), d.put(8, 2, 5, "composter[level=5]")
    d.put(3, 2, 10, "bookshelf"), d.put(3, 3, 10, "potted_azalea_bush"), d.put(4, 2, 11, "barrel[facing=up]"), d.put(4, 3, 11, "potted_brown_mushroom")
    d.put(6, 2, 12, "chest[facing=north]"), d.put(8, 2, 11, "spruce_stairs[facing=south]"), d.put(9, 2, 6, "potted_flowering_azalea_bush"), d.put(7, 2, 4, "potted_blue_orchid")
    for x, z, what in ((5, 6, "hanging_roots"), (8, 9, "hanging_roots"), (5, 10, "spore_blossom"), (7, 7, "lantern[hanging=true]")):
        d.put(x, 4, z, what)
    d.fill(6, 2, 4, 6, 5, 4, "ladder[facing=south]")
    # upstairs, under the cut
    d.bed(4, 6, 10, "west", "green"), d.put(4, 6, 6, "bookshelf"), d.put(8, 6, 11, "chest[facing=north]"), d.fill(5, 6, 7, 7, 6, 9, "green_carpet"), d.put(9, 6, 8, "lantern"), d.put(8, 7, 6, "hanging_roots")
    d.sign(12, 3, 7, "north", "", "Mother Rue's", "Herbs & Remedies", "", wood="spruce", hanging=True)
    d.npc("rue", 8, 2, 9, "east")
    return d


def tavern():
    """Bess's tavern by the lake: a long hall with rooms above it and a gabled front. The porch over the water is porch() in town.py"""
    d = Draft("tavern", 21, 22, 12, (10, 0, 1), "north")
    st = Style(wall="pink_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, shutter="spruce", box="spruce")
    d.plinth(0, 2, 20, 11, st, floor="spruce_planks")
    d.room(0, 2, 20, 11, 2, 4, st, wall=STONE, bay=5)
    d.room(0, 2, 20, 11, 7, 3, st, bay=5)
    d.floor(0, 2, 20, 11, 6, st)
    d.gable(0, 2, 20, 11, 11, "x", st)
    # the front gable, standing out over the door
    for x in (7, 13):
        d.fill(x, 1, 1, x, 6, 1, "oak_log[axis=y]")
    d.fill(8, 0, 1, 12, 0, 1, PATH), d.fill(8, 1, 1, 12, 1, 1, "stone_brick_slab[type=bottom]")
    d.room(7, 1, 13, 4, 7, 3, st, bay=3, wall="white_terracotta")
    d.fill(8, 7, 2, 12, 10, 5, "air")
    d.fill(7, 6, 1, 13, 6, 1, "oak_log[axis=x]")
    d.gable(7, 1, 13, 6, 11, "z", st, wall="white_terracotta", into=("south",))
    d.fill(8, 6, 2, 12, 6, 2, "spruce_planks")
    d.door(9, 2, "north", "oak", wide=2, step=False), d.put(11, 3, 2, "glass_pane")
    for x in (8, 12):
        d.put(x, 5, 1, "lantern[hanging=true]")
    # doors to the porch
    d.door(10, 11, "south", "oak", wide=2, step=False)
    d.windows(0, 2, 20, 11, 3, st, sides=("north",), bay=5, skip={(9, 2), (10, 2)}, box=False)
    d.windows(0, 2, 20, 11, 3, st, sides=("south", "west"), bay=5, tall=3, box=False)
    d.windows(0, 2, 20, 11, 8, st, bay=5), d.window(9, 8, 1, "north", st, 2, 3)
    # the bar on the west side, a great hearth on the east
    d.fill(5, 2, 3, 5, 2, 9, "spruce_slab[type=top]"), d.fill(2, 2, 3, 4, 2, 3, "barrel[facing=south]"), d.fill(1, 2, 4, 1, 3, 8, "barrel[facing=east]")
    d.put(5, 3, 4, "lantern"), d.put(5, 3, 7, "candle[candles=4,lit=true]"), d.put(1, 2, 9, "smoker[facing=east]"), d.put(1, 2, 10, "furnace[facing=east]")
    d.put(5, 2, 10, "spruce_fence_gate[facing=south]"), d.put(2, 2, 10, "crafting_table")
    d.fill(6, 2, 4, 6, 2, 4, "spruce_stairs[facing=east]"), d.put(6, 2, 6, "spruce_stairs[facing=east]"), d.put(6, 2, 8, "spruce_stairs[facing=east]")
    d.fill(19, 2, 5, 19, 4, 8, "bricks"), d.fill(19, 2, 6, 19, 3, 7, "campfire[lit=true]"), d.fill(19, 3, 6, 19, 3, 7, "air")
    d.fill(20, 2, 5, 20, 14, 8, "bricks"), d.fill(20, 15, 6, 20, 17, 6, "bricks")
    d.put(20, 18, 6, "campfire[lit=true]"), d.fill(21, 2, 6, 21, 14, 7, "bricks")
    for x, z in ((9, 5), (13, 4), (16, 9), (9, 8), (13, 8), (16, 5)):
        d.table(x, 2, z, "spruce", chairs=("west", "east") if x != 13 else ("north", "south"))
    for x, z in ((8, 6), (13, 6), (17, 7)):
        d.lamp(x, 5, z)
    d.fill(3, 5, 6, 3, 5, 6, "lantern[hanging=true]")
    # rooms above, four beds
    d.ladder(18, 3, 2, 6, "south"), d.put(18, 2, 3, "ladder[facing=south]")
    for x in (5, 15):
        d.fill(x, 7, 3, x, 9, 10, "spruce_planks"), d.put(x, 7, 6, "spruce_door[facing=west,half=lower]"), d.put(x, 8, 6, "spruce_door[facing=west,half=upper]")
    for x, z, head, colour in ((2, 4, "north", "red"), (2, 9, "south", "yellow"), (12, 9, "south", "green"), (17, 9, "south", "blue")):
        d.bed(x, 7, z, head, colour)
    for x in (3, 10, 17):
        d.lamp(x, 10, 6)
    d.put(8, 7, 9, "chest[facing=north]"), d.put(9, 7, 9, "bookshelf"), d.fill(9, 7, 5, 11, 7, 7, "red_carpet")
    d.sign(13, 4, 0, "north", "", "The Copperpot", "Tavern & Inn", "", wood="spruce")
    d.npc("bess", 3, 2, 6, "east")
    return d


def barn():
    """the great barn with its hayloft, two silos behind it"""
    d = Draft("barn", 12, 20, 21, (6, 0, 20), "south")
    st = Style(wall="pink_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, floor="coarse_dirt")
    x1, z1, x2, z2 = 0, 7, 11, 19
    d.plinth(x1, z1, x2, z2, st, floor=mix(("coarse_dirt", 3), ("dirt_path", 2), ("rooted_dirt", 1)))
    d.room(x1, z1, x2, z2, 2, 5, st, bay=4, wall="pink_terracotta")
    d.floor(x1, z1, x2, z2, 6, Style(floor="spruce_planks"), hole={(a, c) for a in range(3, 9) for c in range(12, 19)})
    # a gambrel roof: steep, then flat
    for z in range(z1 - 1, z2 + 2):
        end = z in (z1 - 1, z2 + 1)
        tile = "spruce" if end else "brick"
        for n, (a, y, half) in enumerate(((0, 7, 0), (0, 8, 1), (1, 9, 0), (1, 10, 1), (2, 11, 0), (3, 12, 0), (4, 13, 0), (5, 14, 0))):
            for x, f in ((a, "east"), (11 - a, "west")):
                d.put(x, y, z, ("spruce_planks" if end else "bricks") if half == 0 and n in (0, 2) else f"{tile}_stairs[facing={f}]")
        if z in (z1, z2):
            for y, a in ((7, 1), (8, 1), (9, 2), (10, 2), (11, 3), (12, 4), (13, 5)):
                d.fill(a, y, z, 11 - a, y, z, "pink_terracotta")
    # white crossed doors, wide open, and the loft's hatch with its hoist
    for x in (4, 5, 6, 7):
        d.fill(x, 2, z2, x, 5, z2, "air")
    for x in (3, 8):
        d.fill(x, 2, z2, x, 6, z2, "stripped_spruce_log[axis=y]")
    d.fill(3, 6, z2, 8, 6, z2, "stripped_spruce_log[axis=x]")
    for x, f in ((2, "north"), (1, "north"), (9, "north"), (10, "north")):
        for y in (2, 3, 4):
            d.put(x, y, z2 + 1, "spruce_trapdoor[facing=south,open=true,half=bottom]")
    d.fill(5, 8, z2, 6, 9, z2, "air"), d.fill(4, 8, z2, 4, 9, z2, "stripped_spruce_log[axis=y]"), d.fill(7, 8, z2, 7, 9, z2, "stripped_spruce_log[axis=y]")
    d.fill(5, 10, z2 - 1, 5, 10, z2 + 1, "spruce_log[axis=z]"), d.put(5, 9, z2 + 1, "chain[axis=y]"), d.put(5, 8, z2 + 1, "hay_block")
    for z in (9, 13, 17):
        for x, s in ((0, "west"), (11, "east")):
            if short(d.at(x, 4, z)) == "pink_terracotta":
                d.put(x, 4, z, "glass_pane")
    d.fill(4, 1, z2, 7, 1, z2, "dirt_path"), d.fill(3, 0, 20, 8, 0, 20, PATH), d.fill(4, 1, 20, 7, 1, 20, "stone_brick_stairs[facing=north]")
    # stalls on both sides, hay everywhere
    for z in (9, 12, 15):
        for a, b in ((1, 3), (8, 10)):
            d.fill(a, 2, z, b, 2, z, "spruce_fence")
        d.put(3, 2, z + 1, "spruce_fence"), d.put(3, 2, z + 2, "spruce_fence_gate[facing=east]")
        d.put(8, 2, z + 1, "spruce_fence"), d.put(8, 2, z + 2, "spruce_fence_gate[facing=west]")
        d.put(1, 2, z + 1, "hay_block"), d.put(10, 2, z + 1, "water_cauldron[level=3]")
    for x, y, z in ((4, 2, 8), (5, 2, 8), (5, 3, 8), (7, 2, 8), (1, 7, 8), (2, 7, 8), (1, 8, 8), (3, 7, 8), (9, 7, 8), (10, 7, 8), (10, 7, 9), (1, 7, 9), (10, 8, 8), (2, 7, 14), (9, 7, 16)):
        d.put(x, y, z, "hay_block[axis=x]" if (x + z) % 2 else "hay_block")
    d.ladder(6, 8, 2, 6, "south"), d.lamp(5, 5, 10), d.lamp(5, 10, 14, 2), d.lamp(2, 5, 17), d.lamp(9, 5, 17)
    # the silos: round towers with domed caps
    for cx in (2, 8):
        for x in range(cx - 2, cx + 3):
            for z in range(1, 6):
                r = abs(x - cx) + abs(z - 3)
                if r > 3:
                    continue
                edge = r >= 3 or abs(x - cx) == 2 or abs(z - 3) == 2
                high = 13 if cx == 2 else 10
                d.fill(x, 0, z, x, high, z, "stone_bricks" if not edge else "stone_bricks")
                if edge:
                    for y in (3, 6, 9, 12):
                        if y < high:
                            d.put(x, y, z, "stone_bricks")
                d.put(x, high + 1, z, "bricks" if not edge else "brick_slab[type=bottom]")
                if r <= 1:
                    d.put(x, high + 2, z, "brick_slab[type=bottom]" if r else "bricks")
        d.put(cx, high + 3, 3, "lightning_rod[facing=up]")
    d.fill(4, 9, 3, 6, 9, 3, "spruce_fence"), d.fill(5, 1, 3, 5, 8, 3, "spruce_fence")
    d.sign(9, 5, 20, "south", "", "The Great Barn", "of the East Fields", "", wood="spruce")
    return d


def observatory():
    """Ilse's tower on the hill: round, with a copper dome that opens on the sky"""
    d = Draft("observatory", 15, 24, 15, (7, 0, 14), "south")
    wall = mix(("stone_bricks", 5), ("cracked_stone_bricks", 1), ("mossy_stone_bricks", 1), ("stone_bricks", 1))
    c, zc = 7, 6
    import math
    for x in range(15):
        for z in range(13):
            r = math.hypot(x - c, z - zc)
            if r > 5.5:
                if r <= 6.4:
                    d.put(x, 0, z, "stone_bricks" if noise(x, 0, z) < .5 else "mossy_stone_bricks")
                continue
            edge = r > 4.5
            d.put(x, 0, z, "stone_bricks"), d.put(x, 1, z, wall(x, 1, z)) if edge else d.put(x, 1, z, "spruce_planks" if (x + z) % 2 else "spruce_planks")
            for y in range(2, 13):
                d.put(x, y, z, ("stripped_oak_log[axis=y]" if y in (6, 12) else wall(x, y, z)) if edge else "air")
            if not edge:
                d.put(x, 6, z, "spruce_planks"), d.put(x, 12, z, "spruce_planks")
            # the dome
            h = 13 + (int(math.sqrt(max(0, 5.6 ** 2 - r ** 2))) if r <= 5.5 else 0)
            for y in range(13, h + 1):
                shell = math.sqrt(r * r + (y - 13) ** 2) > 4.4
                slit = abs(x - c) <= 0 and z > zc - 1 and y > 13
                d.put(x, y, z, "air" if not shell or slit else "bricks" if (y - 13) % 3 else "spruce_planks")
    # buttresses
    for a in range(0, 360, 60):
        x, z = round(c + 5.9 * math.cos(math.radians(a + 30))), round(zc + 5.9 * math.sin(math.radians(a + 30)))
        d.fill(x, 0, z, x, 4, z, wall), d.put(x, 5, z, "stone_brick_slab[type=bottom]")
    for x, z in ((2, 6), (12, 6), (7, 1), (4, 2), (10, 2)):
        for y in (3, 4, 8, 9, 10):
            pane = "" if z == 2 else "_pane"  # where the wall runs aslant a pane would stand there by itself
            d.put(x, y, z, "light_blue_stained_glass" + pane if y > 5 else "glass" + pane)
    # the way in
    d.fill(6, 1, 11, 8, 4, 12, "air"), d.fill(6, 1, 11, 8, 1, 12, "stone_bricks")
    for x in (5, 9):
        d.fill(x, 1, 12, x, 4, 12, "oak_log[axis=y]")
    for x in range(4, 11):
        d.put(x, 5, 12, "brick_slab[type=bottom]"), d.put(x, 5, 11, "brick_slab[type=bottom]") if 5 <= x <= 9 and short(d.at(x, 5, 11)) in ("air",) else None
    d.fill(6, 2, 11, 8, 4, 11, wall), d.door(7, 11, "south", "oak", step=False)
    d.put(5, 4, 13, "lantern[hanging=true]"), d.put(9, 4, 13, "lantern[hanging=true]"), d.put(5, 5, 13, "brick_slab[type=bottom]"), d.put(9, 5, 13, "brick_slab[type=bottom]")
    d.fill(6, 1, 13, 8, 1, 13, "stone_brick_stairs[facing=north]"), d.fill(6, 0, 13, 8, 0, 14, PATH)
    # below: charts and a bed; between: books; above: the glass
    d.fill(3, 2, 4, 3, 3, 5, "bookshelf"), d.put(4, 2, 3, "cartography_table"), d.put(10, 2, 3, "lectern[facing=south]"), d.put(11, 2, 5, "chest[facing=west]")
    d.bed(10, 2, 8, "north", "light_blue"), d.put(4, 2, 9, "spruce_stairs[facing=west]"), d.lamp(7, 5, 6), d.fill(6, 2, 5, 8, 2, 7, "blue_carpet")
    d.fill(7, 2, 2, 7, 12, 2, "ladder[facing=south]"), d.put(7, 2, 1, wall(7, 2, 1))
    for x, z in ((3, 7), (3, 8), (11, 7), (11, 8), (5, 9), (9, 9)):
        d.fill(x, 7, z, x, 9, z, "bookshelf")
    d.put(7, 7, 6, "spruce_fence"), d.put(7, 8, 6, "light_blue_carpet"), d.lamp(7, 11, 6)
    # the telescope, looking out of the slit
    d.put(7, 13, 6, "waxed_copper_block"), d.put(7, 14, 6, "waxed_cut_copper"), d.put(7, 15, 7, "waxed_copper_block"), d.put(7, 15, 6, "waxed_cut_copper"), d.put(7, 16, 8, "waxed_copper_block")
    d.put(7, 16, 9, "end_rod[facing=south]"), d.put(6, 13, 4, "spruce_stairs[facing=north]"), d.put(9, 13, 6, "lantern"), d.put(5, 13, 7, "lectern[facing=east]")
    d.put(7, 19, 6, "lightning_rod[facing=up]")
    d.sign(4, 3, 12, "south", "", "Reece", "Observatory", "", wood="spruce")
    d.npc("ilse", 8, 2, 9, "south")
    return d


def farmstead():
    """Marta Furrow's farm: a long low house with a porch, bees, washing on the line and too many vegetables"""
    d = Draft("farmstead", 20, 17, 15, (8, 0, 14), "south")
    st = Style(wall="smooth_quartz", frame="oak", tile="brick", trim="spruce", base=STONE, floor="oak_planks", shutter="spruce", box="spruce")
    d.plinth(1, 1, 13, 8, st), d.room(1, 1, 13, 8, 2, 3, st), d.gable(1, 1, 13, 8, 5, "x", st)
    # the kitchen wing, to the north-east
    d.plinth(13, 0, 18, 6, st), d.room(13, 0, 18, 6, 2, 3, st, wall="bricks"), d.gable(13, 0, 18, 6, 5, "x", st, into=("west",), wall="spruce_planks")
    d.fill(13, 2, 4, 13, 3, 4, "air")
    # the porch
    d.fill(1, 0, 9, 13, 0, 10, "dirt"), d.fill(1, 1, 9, 13, 1, 10, "spruce_planks")
    for x in (1, 5, 11, 13):
        d.fill(x, 2, 10, x, 4, 10, "stripped_spruce_log[axis=y]")
    for x in (2, 3, 4, 12):
        d.put(x, 2, 10, "spruce_fence")
    for x in range(0, 15):
        d.put(x, 5, 10, "spruce_slab[type=bottom]"), d.put(x, 5, 11, "spruce_slab[type=bottom]"), d.put(x, 5, 9, "spruce_slab[type=top]")
    d.fill(6, 1, 11, 10, 1, 11, "spruce_stairs[facing=north]")
    d.put(3, 2, 9, "spruce_stairs[facing=north]"), d.put(4, 2, 9, "barrel[facing=up]"), d.put(12, 2, 9, "potted_red_tulip"), d.put(8, 4, 10, "lantern[hanging=true]")
    d.door(8, 8, "south", "oak", step=False)
    d.windows(1, 1, 13, 8, 3, st, skip={(8, 8)}, sides=("south", "north", "west"), box=False), d.windows(13, 0, 18, 6, 3, st, sides=("north", "east", "south"))
    d.chimney(18, 3, 2, 11)
    # inside
    d.put(17, 2, 3, "smoker[facing=west]"), d.put(17, 2, 2, "furnace[facing=west]"), d.put(17, 2, 4, "crafting_table"), d.put(15, 2, 1, "barrel[facing=up]"), d.put(14, 2, 1, "composter[level=4]")
    d.table(15, 2, 4, "oak", ("north", "south")), d.lamp(15, 4, 3), d.lamp(7, 4, 5), d.lamp(3, 4, 5)
    d.bed(3, 2, 3, "north", "yellow"), d.bed(5, 2, 3, "north", "orange"), d.put(4, 2, 2, "chest[facing=south]"), d.fill(6, 2, 2, 6, 3, 2, "bookshelf")
    d.table(10, 2, 4, "oak"), d.put(12, 2, 2, "loom[facing=south]"), d.fill(7, 2, 5, 9, 2, 6, "orange_carpet")
    # the yard: kitchen garden, pumpkins, hives, washing
    d.fill(6, 0, 12, 10, 0, 14, PATH)
    d.fill(12, 0, 12, 18, 0, 14, "farmland[moisture=7]"), d.put(15, 0, 13, "water")
    for x in range(12, 19):
        for z in range(12, 15):
            if (x, z) != (15, 13):
                d.put(x, 1, z, {12: "carrots[age=7]", 13: "wheat[age=6]", 14: "potatoes[age=7]"}[z])
    d.put(16, 1, 8, "bee_nest[facing=south,honey_level=3]"), d.put(18, 1, 8, "beehive[facing=south]"), d.flowerbed(14, 9, 18, 9)
    for x in (0, 4):
        d.fill(x, 1, 13, x, 2, 13, "spruce_fence")
    d.fill(1, 2, 13, 3, 2, 13, "spruce_fence")
    d.put(1, 1, 13, "white_wall_banner[facing=south]"), d.put(2, 1, 13, "yellow_wall_banner[facing=south]"), d.put(3, 1, 13, "red_wall_banner[facing=south]")
    d.put(0, 1, 11, "pumpkin"), d.put(1, 1, 11, "carved_pumpkin[facing=south]"), d.put(0, 1, 10, "hay_block"), d.put(0, 2, 10, "melon")
    d.sign(9, 3, 9, "south", "", "Furrow Farm", "Grain & Produce", "", wood="spruce")
    d.npc("marta", 7, 2, 9, "south")
    return d


def sanctuary():
    """Keeper Fern's place: a cottage grown over with leaves, a pond, hutches, and a paddock for whoever needs one"""
    d = Draft("sanctuary", 18, 15, 14, (4, 0, 0), "north")
    st = Style(wall="green_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, floor="oak_planks", box="oak")
    st.wall = mix(("white_terracotta", 6), ("moss_block", 1))
    d.plinth(0, 2, 8, 9, st), d.room(0, 2, 8, 9, 2, 3, st), d.gable(0, 2, 8, 9, 5, "z", st, wall="oak_planks")
    d.door(4, 2, "north", "oak"), d.windows(0, 2, 8, 9, 3, st, skip={(4, 2)}, sides=("north", "west", "south"))
    for x, y, z in ((0, 7, 4), (1, 8, 5), (0, 6, 7), (8, 6, 8), (7, 8, 3), (2, 9, 8), (-1, 5, 3), (9, 5, 6)):
        d.put(x, y, z, "oak_leaves[persistent=true]" if x % 2 else "flowering_azalea_leaves[persistent=true]")
    d.bed(2, 2, 7, "south", "lime"), d.put(1, 2, 3, "chest[facing=south]"), d.put(7, 2, 8, "bookshelf"), d.put(7, 2, 3, "composter[level=6]"), d.put(5, 2, 8, "smoker[facing=north]")
    d.table(6, 2, 6, "oak", ("west",)), d.lamp(4, 4, 6), d.put(1, 2, 5, "hay_block"), d.put(1, 3, 5, "white_carpet")
    d.fill(3, 0, 0, 5, 0, 1, PATH)
    # the paddock, east: fence, shelter, hutches
    d.ring(9, 1, 1, 17, 1, 13, "oak_fence"), d.put(9, 1, 5, "oak_fence_gate[facing=west]"), d.put(13, 1, 1, "oak_fence_gate[facing=north]")
    d.put(9, 1, 1, "oak_log[axis=y]"), d.put(17, 1, 1, "oak_log[axis=y]"), d.put(17, 1, 13, "oak_log[axis=y]"), d.put(9, 1, 13, "oak_log[axis=y]")
    for p in ((9, 2, 1), (17, 2, 1), (17, 2, 13), (9, 2, 13)):
        d.put(*p, "lantern")
    for x in (13, 16):
        for z in (9, 12):
            d.fill(x, 1, z, x, 3 if z == 12 else 2, z, "oak_log[axis=y]")
    d.fill(12, 3, 8, 17, 3, 9, "oak_slab[type=bottom]"), d.fill(12, 3, 10, 17, 3, 11, "oak_slab[type=top]"), d.fill(12, 4, 12, 17, 4, 13, "oak_slab[type=bottom]")
    d.fill(14, 1, 12, 15, 1, 12, "hay_block"), d.fill(13, 0, 9, 16, 0, 12, "coarse_dirt")
    # the pond
    for x, z in ((11, 3), (12, 3), (13, 3), (11, 4), (12, 4), (13, 4), (14, 4), (12, 5), (13, 5), (14, 5), (12, 6), (13, 6)):
        d.put(x, 0, z, "water")
    d.put(11, 1, 4, "lily_pad"), d.put(13, 1, 6, "lily_pad"), d.put(14, 0, 3, "moss_block"), d.put(11, 0, 5, "clay"), d.put(14, 1, 3, "azalea")
    # hutches by the house, and a perch for the birds
    for x in (1, 3, 5):
        d.put(x, 1, 11, "barrel[facing=south]" if x != 3 else "composter"), d.put(x, 2, 11, "oak_slab[type=bottom]")
    d.put(2, 1, 11, "oak_fence"), d.put(4, 1, 11, "oak_fence"), d.put(7, 1, 12, "oak_fence"), d.put(7, 2, 12, "oak_fence"), d.put(7, 3, 12, "bee_nest[facing=south]")
    d.flowerbed(0, 12, 5, 13), d.fill(0, 0, 12, 5, 0, 13, "moss_block")
    d.sign(3, 3, 1, "north", "", "Thistlewood", "Sanctuary", "", wood="oak")
    d.npc("fern", 6, 1, 1, "north")
    return d


def guild():
    """the Miners' Guild: deepslate and heavy beams, a pick over the door and a hall to boast in"""
    d = Draft("guild", 15, 19, 13, (7, 0, 0), "north")
    st = Style(wall="white_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, floor="stone_bricks", box="spruce")
    d.plinth(0, 2, 14, 12, st), d.room(0, 2, 14, 12, 2, 5, st, wall=STONE, bay=5)
    d.gable(0, 2, 14, 12, 7, "x", st, wall="spruce_planks")
    # the front bay, with the guild's sign
    for x in (4, 10):
        d.fill(x, 1, 1, x, 7, 1, "spruce_log[axis=y]")
    d.fill(5, 0, 0, 9, 0, 1, PATH), d.fill(5, 1, 1, 9, 1, 1, "stone_brick_slab[type=bottom]")
    d.fill(4, 7, 1, 10, 7, 1, "spruce_log[axis=x]")
    d.fill(5, 6, 1, 9, 6, 1, STONE), d.gable(4, 1, 10, 7, 8, "z", st, wall="spruce_planks", into=("south",))
    d.put(6, 9, 1, "stone_bricks"), d.put(7, 9, 1, "raw_iron_block"), d.put(8, 9, 1, "stone_bricks"), d.put(7, 8, 1, "stripped_oak_log[axis=y]"), d.put(5, 8, 1, "stone_bricks"), d.put(9, 8, 1, "stone_bricks")
    d.door(6, 2, "north", "oak", wide=2, step=False), d.put(8, 3, 2, "glass_pane")
    d.put(5, 5, 1, "lantern[hanging=true]"), d.put(9, 5, 1, "lantern[hanging=true]")
    d.windows(0, 2, 14, 12, 3, st, sides=("south", "east", "west"), bay=5, tall=3, box=False), d.window(2, 3, 2, "north", st, 3, 1, False), d.window(12, 3, 2, "north", st, 3, 1, False)
    # the hall: a long table, a wall of ores, a truck of coal on its rails
    for x in range(4, 11):
        d.put(x, 2, 7, "spruce_slab[type=top]")
        if x % 2:
            d.put(x, 2, 6, "spruce_stairs[facing=north]"), d.put(x, 2, 8, "spruce_stairs[facing=south]")
    for x in (5, 9):
        d.put(x, 3, 7, "lantern")
    for n, ore in enumerate(("coal_ore", "copper_ore", "iron_ore", "gold_ore", "lapis_ore", "redstone_ore", "emerald_ore", "diamond_ore")):
        d.put(3 + n + (n > 3), 3, 11, "deepslate_" + ore), d.put(3 + n + (n > 3), 2, 11, "stone_bricks"), d.put(3 + n + (n > 3), 4, 11, "stone_brick_slab[type=bottom]")
    d.fill(7, 2, 11, 7, 5, 11, "bricks"), d.put(7, 2, 10, "campfire[lit=true]"), d.fill(7, 6, 11, 7, 15, 11, "cobblestone"), d.put(7, 16, 11, "campfire[lit=true]")
    d.fill(1, 2, 5, 1, 2, 9, "rail[shape=north_south]"), d.put(1, 2, 4, "coal_block"), d.put(1, 2, 10, "raw_copper_block"), d.put(1, 3, 10, "raw_gold_block")
    d.put(13, 2, 5, "anvil[facing=north]"), d.put(13, 2, 7, "smithing_table"), d.put(13, 2, 8, "stonecutter[facing=west]"), d.put(13, 2, 10, "chest[facing=west]"), d.put(13, 2, 3, "barrel[facing=up]")
    for x in (3, 7, 11):
        d.lamp(x, 6, 7) if x != 7 else d.lamp(x, 7, 5, 2)
    # the loft where the master sleeps
    d.fill(11, 6, 3, 13, 6, 11, "spruce_planks"), d.put(11, 7, 4, "spruce_fence"), d.put(11, 7, 6, "spruce_fence"), d.put(11, 7, 8, "spruce_fence")
    d.fill(13, 2, 4, 13, 6, 4, "ladder[facing=west]"), d.put(13, 2, 4, "ladder[facing=west]"), d.bed(12, 7, 9, "north", "gray"), d.put(12, 7, 6, "chest[facing=west]")
    d.put(3, 1, 0, "raw_iron_block"), d.put(2, 1, 0, "cobblestone"), d.put(2, 1, 1, "raw_copper_block"), d.put(12, 1, 1, "barrel[facing=up]"), d.put(12, 2, 1, "lantern"), d.put(13, 1, 1, "coal_block")
    d.sign(4, 4, 0, "north", "", "Miners' Guild", "of Reece", "", wood="spruce")
    d.npc("dagna", 5, 2, 4, "north")
    return d


def weaver():
    """Nell's weaving house: everything square, everything counted, and the cloth hung out by colour"""
    d = Draft("weaver", 15, 18, 13, (7, 0, 12), "south")
    st = Style(wall="magenta_terracotta", frame="oak", tile="brick", trim="spruce", base=STONE, floor="spruce_planks", box="spruce")
    st.wall = "pink_terracotta"
    d.plinth(0, 0, 8, 8, st), d.room(0, 0, 8, 8, 2, 3, st), d.room(0, 0, 8, 8, 6, 3, st, wall="white_terracotta"), d.floor(0, 0, 8, 8, 5, st)
    d.gable(0, 0, 8, 8, 10, "z", st, wall="white_terracotta")
    d.door(4, 8, "south", "oak"), d.windows(0, 0, 8, 8, 3, st, skip={(4, 8)}), d.windows(0, 0, 8, 8, 7, st)
    for x, z in ((2, 2), (2, 4), (2, 6)):
        d.put(x, 2, z, "loom[facing=east]")
    d.fill(6, 2, 1, 7, 3, 1, "white_wool"), d.put(6, 3, 1, "pink_wool"), d.put(7, 2, 2, "light_blue_wool"), d.put(7, 2, 3, "yellow_wool"), d.put(7, 2, 5, "chest[facing=west]")
    d.fill(3, 2, 3, 5, 2, 5, "magenta_carpet"), d.lamp(4, 4, 4), d.lamp(4, 9, 4), d.ladder(4, 1, 2, 5, "south")
    d.bed(2, 6, 2, "north", "pink"), d.bed(6, 6, 6, "south", "magenta"), d.put(2, 6, 7, "bookshelf"), d.put(1, 6, 7, "bookshelf"), d.put(7, 6, 2, "chest[facing=west]")
    # the drying yard: frames with cloth by colour, dye vats under a lean-to
    d.fill(9, 0, 1, 14, 0, 12, mix(("dirt_path", 4), ("cobblestone", 2), ("gravel", 1)))
    for n, z in enumerate((2, 5)):
        for x in (10, 14):
            d.fill(x, 1, z, x, 4, z, "spruce_fence")
        d.fill(10, 4, z, 14, 4, z, "spruce_fence")
        for i, colour in enumerate((("red", "orange", "yellow"), ("lime", "light_blue", "purple"))[n]):
            d.fill(11 + i, 2, z, 11 + i, 3, z, f"{colour}_wool")
    for x, z in ((10, 9), (14, 9), (10, 11), (14, 11)):
        d.fill(x, 1, z, x, 3 if z == 9 else 2, z, "oak_log[axis=y]")
    for x in range(9, 15):
        d.put(x, 4, 8, "spruce_slab[type=bottom]"), d.put(x, 4, 9, "brick_slab[type=bottom]"), d.put(x, 3, 10, "brick_slab[type=top]"), d.put(x, 3, 11, "brick_slab[type=bottom]")
    d.put(11, 1, 9, "water_cauldron[level=3]"), d.put(12, 1, 9, "water_cauldron[level=2]"), d.put(13, 1, 9, "water_cauldron[level=3]"), d.put(12, 1, 11, "barrel[facing=up]"), d.put(12, 2, 10, "lantern[hanging=true]")
    d.fill(3, 0, 9, 5, 0, 12, PATH), d.flowerbed(0, 10, 2, 11, kinds=("pink_tulip", "red_tulip", "white_tulip", "orange_tulip")), d.fill(0, 0, 10, 2, 0, 11, "rooted_dirt"), d.flowerbed(6, 10, 8, 11, kinds=("allium", "cornflower"))
    d.fill(6, 0, 10, 8, 0, 11, "rooted_dirt")
    d.sign(3, 3, 9, "west", "", "Weaving House", "Cloth & Dyes", "", wood="spruce", hanging=True)
    d.npc("nell", 5, 2, 6, "south")
    return d


def sawmill():
    """Olsen's yard: the carpenter's cottage, an open saw shed, and timber stacked the old way"""
    d = Draft("sawmill", 14, 15, 12, (3, 0, 11), "south")
    st = Style(wall="spruce_planks", frame="oak", tile="brick", trim="spruce", base=STONE, floor="oak_planks", box="oak")
    d.plinth(0, 1, 6, 8, st), d.room(0, 1, 6, 8, 2, 3, st), d.gable(0, 1, 6, 8, 5, "z", st)
    d.door(3, 8, "south", "oak"), d.windows(0, 1, 6, 8, 3, st, skip={(3, 8)})
    d.bed(1, 2, 4, "north", "brown"), d.put(5, 2, 2, "chest[facing=west]"), d.put(5, 2, 4, "crafting_table"), d.put(5, 2, 5, "fletching_table"), d.put(1, 2, 7, "furnace[facing=north]"), d.lamp(3, 4, 5)
    d.chimney(0, 6, 2, 10, "cobblestone")
    # the saw shed
    d.fill(7, 0, 1, 13, 0, 7, mix(("coarse_dirt", 3), ("dirt_path", 3), ("gravel", 1)))
    for x in (7, 13):
        for z in (1, 7):
            d.fill(x, 1, z, x, 4, z, "oak_log[axis=y]")
    for z in range(0, 9):
        h = 6 - abs(z - 4) // 2 + 0
        for x in range(7, 14):
            d.put(x, h, z, "spruce_slab[type=bottom]" if abs(z - 4) % 2 else "spruce_slab[type=top]")
    for z in (1, 7):
        d.fill(8, 4, z, 12, 4, z, "oak_fence")
    d.put(10, 1, 4, "stonecutter[facing=south]"), d.fill(8, 1, 4, 9, 1, 4, "stripped_oak_log[axis=x]"), d.fill(11, 1, 4, 12, 1, 4, "stripped_oak_log[axis=x]")
    d.put(9, 3, 1, "lantern[hanging=true]"), d.put(11, 3, 7, "lantern[hanging=true]")
    d.fill(12, 1, 2, 12, 2, 2, "barrel[facing=south]"), d.put(8, 1, 2, "crafting_table")
    # stacks
    for y, xs in ((1, range(8, 13)), (2, range(9, 12)), (3, range(10, 11))):
        for x in xs:
            d.fill(x, y, 9, x, y, 11, ("oak_log[axis=z]", "spruce_log[axis=z]")[x % 2])
    d.fill(0, 1, 10, 1, 1, 11, "oak_planks"), d.put(0, 2, 10, "oak_slab[type=bottom]"), d.put(1, 2, 11, "oak_planks"), d.put(5, 1, 10, "stripped_spruce_log[axis=x]"), d.put(6, 1, 10, "stripped_spruce_log[axis=x]")
    d.fill(2, 0, 9, 4, 0, 11, PATH)
    d.sign(2, 3, 9, "west", "", "Reece Sawmill", "& Joinery", "", wood="oak", hanging=True)
    d.npc("olsen", 4, 2, 6, "south")
    return d


def manor():
    """a rich merchant's house: two wings, a turret, and a garden with clipped hedges"""
    d = Draft("manor", 15, 24, 16, (7, 0, 15), "south")
    st = Style(wall="smooth_quartz", frame="oak", tile="brick", trim="spruce", base=STONE, floor="spruce_planks", box="spruce")
    d.plinth(1, 2, 13, 9, st), d.room(1, 2, 13, 9, 2, 4, st, wall=mix(("stone_bricks", 6), ("stone_bricks", 2))), d.room(1, 2, 13, 9, 7, 3, st), d.floor(1, 2, 13, 9, 6, st)
    d.gable(1, 2, 13, 9, 11, "x", st)
    # the turret, on the south-west corner
    d.plinth(0, 7, 4, 11, st), d.room(0, 7, 4, 11, 2, 4, st, wall="stone_bricks"), d.room(0, 7, 4, 11, 7, 3, st), d.room(0, 7, 4, 11, 11, 2, st, wall="glass_pane"), d.floor(0, 7, 4, 11, 6, st), d.floor(0, 7, 4, 11, 10, st)
    for n in range(4):
        a, b, c, e, h = -1 + n, 5 - n, 6 + n, 12 - n, 14 + 2 * n
        for up in (0, 1):
            for x in range(max(a, 0), b + 1):
                for z in (c, e):
                    d.put(x, h + up, z, f"brick_stairs[facing={'south' if z == c else 'north'}]" if up == 0 else "bricks")
            for z in range(c, e + 1):
                for x in (a, b):
                    d.put(x, h + up, z, f"brick_stairs[facing={'east' if x == a else 'west'}]" if up == 0 and c < z < e else "bricks" if up else d.at(x, h, z).replace("minecraft:", "") if x >= 0 else "air")
    d.ring(0, 14, 7, 4, 15, 11, lambda x, y, z: "bricks" if d.at(x, y, z) == "minecraft:air" else d.at(x, y, z).removeprefix("minecraft:"))  # up to the steep roof
    d.fill(2, 21, 9, 2, 22, 9, "stone_brick_wall"), d.put(2, 23, 9, "lightning_rod[facing=up]")
    d.fill(4, 2, 8, 4, 4, 8, "air"), d.fill(2, 2, 9, 3, 4, 9, "air"), d.fill(4, 7, 8, 4, 8, 8, "air")
    # the front: steps, columns, a balcony over the door
    d.fill(6, 0, 10, 10, 0, 15, "stone_bricks"), d.fill(6, 1, 10, 10, 1, 11, "stone_bricks"), d.fill(7, 1, 12, 9, 1, 12, "stone_brick_stairs[facing=north]")
    for x in (6, 10):
        d.fill(x, 2, 11, x, 5, 11, "oak_log[axis=y]")
    d.fill(6, 6, 10, 10, 6, 11, "spruce_slab[type=top]")
    for x, z in ((6, 10), (10, 10), (6, 11), (7, 11), (8, 11), (9, 11), (10, 11)):
        d.put(x, 7, z, "spruce_fence")
    d.door(8, 9, "south", "oak", y=2, step=False), d.put(8, 7, 9, "spruce_door[facing=north,half=lower]"), d.put(8, 8, 9, "spruce_door[facing=north,half=upper]"), d.put(8, 5, 10, "lantern[hanging=true]")
    d.windows(1, 2, 13, 9, 3, st, tall=3, skip={(8, 9)}), d.windows(1, 2, 13, 9, 8, st, skip={(8, 9)}), d.windows(0, 7, 4, 11, 3, st, sides=("west", "south"), tall=2), d.windows(0, 7, 4, 11, 8, st, sides=("west", "south"))
    d.chimney(13, 5, 2, 17)
    # inside: a hall with a hearth, books, a dining table; bedrooms above
    d.put(12, 2, 5, "campfire[lit=true]"), d.fill(12, 2, 4, 12, 4, 4, "bricks"), d.fill(12, 2, 6, 12, 4, 6, "bricks"), d.fill(12, 4, 5, 12, 5, 5, "bricks")
    d.fill(6, 2, 5, 9, 2, 5, "spruce_slab[type=top]"), d.put(7, 3, 5, "candle[candles=3,lit=true]"), d.put(5, 2, 5, "spruce_stairs[facing=west]"), d.put(10, 2, 5, "spruce_stairs[facing=east]")
    for x in (6, 8):
        d.put(x, 2, 4, "spruce_stairs[facing=north]"), d.put(x, 2, 6, "spruce_stairs[facing=south]")
    d.fill(2, 2, 3, 2, 4, 5, "bookshelf"), d.put(3, 2, 3, "lectern[facing=south]"), d.ladder(11, 3, 2, 6, "south"), d.lamp(8, 4, 5, 2), d.lamp(2, 5, 9), d.lamp(4, 5, 5)
    d.bed(3, 7, 4, "north", "purple"), d.bed(4, 7, 4, "north", "purple"), d.bed(12, 7, 7, "south", "cyan"), d.put(2, 7, 3, "chest[facing=south]"), d.put(5, 7, 3, "bookshelf"), d.fill(3, 7, 5, 5, 7, 6, "purple_carpet"), d.lamp(8, 10, 5), d.lamp(3, 10, 5), d.lamp(2, 9, 9)
    d.fill(7, 7, 3, 7, 9, 8, "spruce_planks"), d.put(7, 7, 6, "spruce_door[facing=west,half=lower]"), d.put(7, 8, 6, "spruce_door[facing=west,half=upper]")
    # the garden, walled
    for x in range(0, 15):
        if not 6 <= x <= 10:
            d.put(x, 1, 15, "stone_brick_wall")
    for x in (5, 11):
        d.fill(x, 1, 15, x, 2, 15, "stone_bricks"), d.put(x, 3, 15, "lantern")
    for z in range(10, 15):
        d.put(14, 1, z, "stone_brick_wall")
        if z > 11:
            d.put(0, 1, z, "stone_brick_wall")
    for x in (12, 13):
        d.put(x, 1, 11, "oak_leaves[persistent=true]"), d.put(x, 1, 13, "oak_leaves[persistent=true]")
    d.put(11, 1, 13, "oak_leaves[persistent=true]"), d.put(11, 1, 11, "oak_leaves[persistent=true]"), d.flowerbed(11, 12, 13, 12, kinds=("red_tulip", "white_tulip"))
    d.fill(1, 1, 13, 4, 1, 13, "oak_leaves[persistent=true]"), d.flowerbed(1, 14, 4, 14, kinds=("allium", "cornflower"))
    return d


def villa():
    """a summer house on the lake shore: white and blue, a covered terrace on the water side"""
    d = Draft("villa", 14, 17, 14, (6, 0, 0), "north")
    st = Style(wall="smooth_quartz", frame="stripped_spruce_log", tile="brick", trim="spruce", base=STONE, floor="spruce_planks", box="spruce")
    d.plinth(0, 1, 13, 8, st), d.room(0, 1, 13, 8, 2, 4, st), d.floor(0, 1, 13, 8, 6, st), d.room(3, 1, 13, 8, 7, 3, st)
    d.gable(3, 1, 13, 8, 11, "x", st)
    # the low west end is a roof terrace
    d.fill(0, 6, 1, 2, 6, 8, "spruce_planks"), d.ring(0, 7, 1, 2, 7, 8, "spruce_fence"), d.fill(3, 7, 4, 3, 8, 4, "air"), d.put(3, 7, 4, "spruce_door[facing=east,half=lower]"), d.put(3, 8, 4, "spruce_door[facing=east,half=upper]")
    d.put(1, 7, 3, "spruce_stairs[facing=west]"), d.put(1, 7, 6, "potted_bamboo"), d.put(0, 8, 1, "lantern"), d.put(0, 8, 8, "lantern"), d.fill(2, 7, 4, 2, 7, 4, "air")
    d.door(6, 1, "north", "oak"), d.windows(0, 1, 13, 8, 3, st, tall=2, skip={(6, 1)}, sides=("north", "east", "west")), d.windows(3, 1, 13, 8, 8, st, sides=("north", "south", "east"))
    # terrace and arcade to the south
    d.fill(0, 0, 9, 13, 0, 13, "dirt"), d.fill(0, 1, 9, 13, 1, 12, STONE)
    for x in (0, 4, 9, 13):
        d.fill(x, 2, 11, x, 4, 11, "oak_log[axis=y]")
    d.fill(0, 5, 9, 13, 5, 12, "spruce_slab[type=bottom]"), d.fill(0, 5, 11, 13, 5, 11, "stripped_spruce_log[axis=x]")
    d.fill(5, 2, 8, 8, 4, 8, "glass_pane"), d.put(6, 2, 8, "spruce_door[facing=north,half=lower]"), d.put(6, 3, 8, "spruce_door[facing=north,half=upper]")
    d.fill(3, 1, 13, 10, 1, 13, "stone_brick_stairs[facing=north]"), d.table(2, 2, 10, "oak"), d.put(11, 2, 10, "potted_azalea_bush"), d.put(12, 2, 10, "spruce_stairs[facing=east]"), d.lamp(6, 4, 10), d.lamp(11, 4, 10)
    d.table(9, 2, 4, "oak"), d.lamp(8, 5, 4), d.put(12, 2, 2, "bookshelf"), d.put(12, 3, 2, "bookshelf"), d.put(1, 2, 2, "smoker[facing=south]"), d.put(2, 2, 2, "crafting_table"), d.put(1, 2, 4, "barrel[facing=east]"), d.ladder(12, 7, 2, 6, "north")
    d.fill(5, 2, 4, 7, 2, 6, "light_blue_carpet"), d.bed(5, 7, 3, "north", "light_blue"), d.bed(10, 7, 3, "north", "cyan"), d.put(7, 7, 2, "chest[facing=south]"), d.lamp(7, 10, 5), d.put(4, 7, 7, "bookshelf")
    d.chimney(13, 4, 2, 15)
    return d


def watchtower():
    """a timber watchtower on a stone foot"""
    d = Draft("watchtower", 7, 18, 7, (3, 0, 6), "south")
    st = Style(wall="spruce_planks", frame="oak", tile="brick", trim="spruce", base=STONE)
    d.fill(1, 0, 1, 5, 0, 5, "cobblestone"), d.ring(1, 1, 1, 5, 3, 5, STONE), d.fill(2, 1, 2, 4, 3, 4, "air")
    for x in (1, 5):
        for z in (1, 5):
            d.fill(x, 1, z, x, 8, z, "spruce_log[axis=y]")
    for y in (4, 8):
        d.ring(1, y, 1, 5, y, 5, "stripped_spruce_log[axis=x]")
        for z in (2, 3, 4):
            d.put(1, y, z, "stripped_spruce_log[axis=z]"), d.put(5, y, z, "stripped_spruce_log[axis=z]")
    for n in (1, 5):  # brackets in the corners, under the beams (fences only join in straight lines, so no slanting braces of those)
        d.put(2, 7, n, "spruce_stairs[facing=west,half=top]"), d.put(4, 7, n, "spruce_stairs[facing=east,half=top]")
        d.put(n, 7, 2, "spruce_stairs[facing=north,half=top]"), d.put(n, 7, 4, "spruce_stairs[facing=south,half=top]")
    d.fill(0, 9, 0, 6, 9, 6, "spruce_planks"), d.ring(0, 10, 0, 6, 10, 6, "spruce_fence")
    for x, z in ((0, 0), (6, 0), (0, 6), (6, 6)):
        d.fill(x, 10, z, x, 12, z, "spruce_fence")
    d.fill(2, 10, 2, 4, 12, 4, "air")
    for n in range(4):
        a, b = n - 0, 6 - n
        for x in range(a, b + 1):
            d.put(x, 13 + n, a, "brick_stairs[facing=south]"), d.put(x, 13 + n, b, "brick_stairs[facing=north]")
        for z in range(a + 1, b):
            d.put(a, 13 + n, z, "brick_stairs[facing=east]"), d.put(b, 13 + n, z, "brick_stairs[facing=west]")
    d.put(3, 16, 3, "spruce_planks"), d.put(3, 17, 3, "lantern"), d.put(3, 15, 3, "chain[axis=y]"), d.put(3, 14, 3, "bell[attachment=ceiling,facing=north]")
    d.fill(3, 1, 2, 3, 9, 2, "ladder[facing=south]"), d.fill(3, 4, 1, 3, 8, 1, "spruce_planks"), d.fill(3, 1, 5, 3, 2, 5, "air")
    d.put(3, 0, 6, "dirt_path"), d.put(5, 10, 3, "barrel[facing=up]"), d.put(5, 11, 3, "lantern"), d.put(4, 1, 4, "hay_block"), d.put(2, 1, 4, "chest[facing=north]")
    d.put(2, 6, 6, "red_wall_banner[facing=south]"), d.put(4, 6, 6, "white_wall_banner[facing=south]")
    return d


def stonetower():
    """a stone tower for the gates, crenellated"""
    d = Draft("stonetower", 7, 17, 7, (3, 0, 6), "south")
    d.fill(0, 0, 0, 6, 0, 6, STONE)
    d.ring(1, 1, 1, 5, 10, 5, STONE), d.fill(2, 1, 2, 4, 10, 4, "air"), d.fill(1, 1, 1, 5, 1, 5, STONE), d.fill(2, 1, 2, 4, 1, 4, "spruce_planks")
    for x in (0, 6):
        for z in (0, 6):
            d.fill(x, 1, z, x, 3, z, STONE), d.put(x, 4, z, "stone_brick_slab[type=bottom]")
    d.fill(2, 6, 2, 4, 6, 4, "spruce_planks"), d.fill(0, 11, 0, 6, 11, 6, STONE), d.fill(1, 10, 0, 5, 10, 0, "stone_brick_stairs[facing=south,half=top]"), d.fill(1, 10, 6, 5, 10, 6, "stone_brick_stairs[facing=north,half=top]")
    d.fill(0, 10, 1, 0, 10, 5, "stone_brick_stairs[facing=east,half=top]"), d.fill(6, 10, 1, 6, 10, 5, "stone_brick_stairs[facing=west,half=top]")
    d.ring(0, 12, 0, 6, 12, 6, "stone_brick_wall")
    for x in range(0, 7, 2):
        for z in range(0, 7, 2):
            if x in (0, 6) or z in (0, 6):
                d.fill(x, 12, z, x, 13 if (x + z) % 4 == 0 else 12, z, "stone_bricks")
    d.fill(3, 2, 2, 3, 11, 2, "ladder[facing=south]")
    d.door(3, 5, "south", "oak"), d.put(3, 0, 6, "cobblestone")
    for x, y, z in ((1, 4, 3), (5, 4, 3), (1, 8, 3), (5, 8, 3), (3, 8, 5)):
        d.put(x, y, z, "iron_bars")
    d.put(2, 2, 4, "chest[facing=north]"), d.put(4, 2, 4, "hay_block"), d.put(4, 5, 4, "lantern[hanging=true]"), d.put(4, 7, 4, "barrel[facing=up]"), d.put(4, 10, 4, "lantern[hanging=true]")
    d.fill(5, 12, 5, 5, 15, 5, "spruce_fence"), d.put(5, 16, 5, "lantern"), d.put(4, 15, 5, "red_wall_banner[facing=west]")
    d.put(2, 7, 6, "red_wall_banner[facing=south]"), d.put(4, 7, 6, "white_wall_banner[facing=south]")
    return d


def sound(draw):
    """a hall as drawn, with something solid behind every rung of its ladders (a window won't hold one)"""
    def drawn():
        d = draw()
        behind = {"west": (1, 0), "east": (-1, 0), "south": (0, -1), "north": (0, 1)}
        for (x, y, z), state in list(d.blocks.items()):
            if "ladder[" in state:
                i, k = behind[state.split("facing=")[1].rstrip("]").split(",")[0]]
                if any(w in d.blocks.get((x + i, y, z + k), "air") for w in ("air", "pane", "glass", "slab", "stairs", "trapdoor")):
                    d.put(x + i, y, z + k, "spruce_planks")
        windows(d)
        hang(d)
        return d
    return drawn


THIN = ("air", "carpet", "torch", "lantern", "chain", "banner", "sign", "potted", "bed", "trapdoor", "ladder", "candle", "pane", "slab", "stairs", "fence", "bars", "door",
        "flower", "poppy", "tulip", "bluet", "allium", "daisy", "fern", "campfire", "grass", "bush")
GOODS = ("bookshelf", "barrel", "wool", "_ore", "raw_")


def windows(d):
    """every window looks out on both sides, and every shutter and flower box has a window to go with"""
    at = lambda x, y, z: "sign" if d.at(x, y, z)[0] == "@" else short(d.at(x, y, z))
    solid = lambda *p: not any(t in at(*p) for t in THIN)
    way = {side: DIRS[side] for side in ("north", "south", "east", "west")}
    for (x, y, z), state in sorted(d.blocks.items()):
        if not at(x, y, z).endswith("pane"):
            continue
        held = lambda i, k: all(solid(x + s * i, y, z + s * k) or at(x + s * i, y, z + s * k).endswith(("pane", "door")) for s in (1, -1))
        a, c = (1, 0) if held(1, 0) else (0, 1)  # the way the wall runs
        for s in (1, -1):
            p = (x + s * c, y, z + s * a)
            if not solid(*p):
                continue
            over = at(p[0], y + 1, p[2])
            if any(g in at(*p) for g in GOODS) and (over == "air" or solid(p[0], y + 1, p[2])):
                d.put(*p, "air")  # goods stacked before a window go
            else:  # a chimney or an inner wall behind it: no window here
                row = [(x + n * a, y, z + n * c) for n in (1, -1, 2, -2, 3, -3)] + [(x, y + n, z) for n in (-1, 1, -2, 2)]
                d.put(x, y, z, next((short(d.at(*q)) for q in row if solid(*q) and not at(*q).endswith(("log", "wood"))), "spruce_planks"))
                break
    for (x, y, z), state in list(d.blocks.items()):
        if not at(x, y, z).endswith("trapdoor") or "facing=" not in state or d.name == "barn":  # the barn's are its gates
            continue
        i, k = way[state.split("facing=")[1].rstrip("]").split(",")[0]]
        if "open=true" in state:
            if at(x - i, y, z - k) != "campfire" and not (solid(x - i, y, z - k) and any(at(x - i + s * k, y, z - k + s * i).endswith("pane") for s in (1, -1))):
                d.put(x, y, z, "air")
        elif not at(x - i, y + 1, z - k).endswith("pane") or "potted" not in at(x, y + 1, z):
            d.put(x, y, z, "air")
            if "potted" in at(x, y + 1, z):
                d.put(x, y + 1, z, "air")


def hang(d):
    """every hanging lantern has a chain up to whatever is over it"""
    for (x, y, z), state in list(d.blocks.items()):
        if "hanging=true" not in state or "lantern" not in state:
            continue
        up = next((b for b in range(y + 1, d.size[1]) if short(d.at(x, b, z)) not in ("air", "chain")), None)
        if up is None:  # nothing at all: it stands on the ground instead, or goes
            d.put(x, y, z, "lantern" if short(d.at(x, y - 1, z)) != "air" else "air")
            continue
        for b in range(y + 1, up):
            d.put(x, b, z, "chain[axis=y]")
        if "slab[type=top]" in d.at(x, up, z):  # its underside is half a block up
            d.put(x, up, z, d.at(x, up, z).removeprefix("minecraft:").replace("type=top", "type=double"))


HALLS = {f.__name__: sound(f) for f in (smithy, school, stump, tavern, barn, observatory, farmstead, sanctuary, guild, weaver, sawmill, manor, villa, watchtower, stonetower)}
