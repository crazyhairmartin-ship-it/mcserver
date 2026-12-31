"""Sorts every placeable piece of furniture and decoration in the pack, from all mods, into groups by what it is.

    python tools/furniture/groups.py <kubejs server.log> [--rest]

The log must hold the list of all items that dump.js (beside this file) writes there: id, class of the block (or "-" and the class of
the item when it isn't a plain block), name. Writes kubejs/startup_scripts/furniture_groups.js,
which makes the creative tabs, and the item tags for JEI (#seating, #knickknacks, ...). --rest prints what no rule took, to look
through after adding a mod. The first rule that fits an item wins.
Dylan, 2026-12-31: "a section that includes all furniture from mods as well and I also want to be able to see smaller features like
clocks, books, telescopes globes and any placable knick knack or set piece".
"""
import re, sys
from collections import Counter, OrderedDict
from pathlib import Path

PACK = Path(__file__).resolve().parents[2]
OUT = PACK / "kubejs/startup_scripts/furniture_groups.js"

# never: technical, traps, crops, building blocks that sound like furniture, copies hidden from JEI
NEVER = r"""^(ftbquests|irons_patreon_lib|irons_lib|moonlight|gravestone|parcool):|spawner|_ore$|debug|upside_down_hamster|trap_block|trap_bricks|_trap$|^supplementaries:trapped_present|farmersdelight:onion$
|^lootr:|^mcwbridges:|potted_|_portal_frame$|:portal_frame$|:turn_table$|^snowyspirit:gingerbread|sandwaves|creative_|force_field|castle_door|vanishing|reappearing|door_of_seal|furniture:canvas$|crop|(?<!flower)_seeds|kernels$|bamboo_spikes|spring_launcher|relayer|cog_block|speaker_block$|bubble_block|soap_block
|(pressure_plate|_button|_stairs|_slab|_wall|_fence|_fence_gate|_planks|_leaves|_sapling|_log|(?<!silo)_wood|_bricks|_tiles|trapdoor|_door|_ladder)$|^regions_unexplored:.*_branch$|coral|_branch$"""

FIRST = [  # what a rule of another group would take
    (r"_banner$", "walldecor"), (r"^handcrafted:.*_sheet$", "rugs"),
    (r"^butterflies:(?!.*feeder)|jewelry_box|beer_mug|^raccoons:wagasa", "knickknacks"),
]

MODS = ["furniture", "supplementaries", "handcrafted", "another_furniture", "candlelight", "bakery", "snowyspirit", "meadow", "beachparty", "brewery", "herbalbrews", "raccoons",
        "irons_spellbooks", "minecraft", "farm_and_charm", "farmersdelight", "vinery"]  # knick-knacks: these first
LAST = ["waystones", "alexscaves", "alexsmobs", "cataclysm", "realmrpg_skeletons", "butterflies"]  # and these last

GROUPS = OrderedDict([  # tag: (title of the tab, icon, rules on "id class")
    ("seating", ("Seating", "handcrafted:oak_chair", r"""(Chair|Bench|Couch|Sofa|Stool|TallStool|Pouffe|DeskChair|DiningBench|MetalBench|BeachSunLounger|PalmBarStool|StoveBlockBench)(Block)?$|sun_lounger|(_chair|_bench|_stool|_sofa|_couch|pouffe)$""")),
    ("beds", ("Beds, Hammocks & Tents", "handcrafted:oak_fancy_bed", r"""(BedBlock|FancyBed|ModBed|SleepingBag|Hammock|Tent|TentMain|PetBed|HamsterBed)(Block)?$|_bed$|hammock|sleeping_bag|^camping:.*tent|beach_towel""")),
    ("kitchen", ("Kitchen & Workshop", "handcrafted:oven", r"""(Stove|Sink|Oven|KitchenHood|KitchenHoodPipe|CookingPot|LargeCookingPot|SmallCookingPot|CookingPan|Skillet|CuttingBoard|Roaster|Mincer|CraftingBowl|Grill|TeaKettle|Cauldron|CookingCauldron|WoodenCauldron|BrewKettle|FermentationBarrel|ApplePress|NetherApplePress|NetherFermentationBarrel|BigBarrelMain|MiniFridge|BakerStation|CheeseForm|CheeseRack|Fondue|Woodcutter|Counter|BarCounter|PalmBar|Faucet|BambooStove|CStove|WaterSprinkler|SpelunkeryTable|InscriptionTable|AlchemistCauldron|ConfectionOven|ConversionCrucible|UncraftingTable|CinderFurnace|ArcaneAnvil|ScrollForge|TransmutationTable)(Block)?$
|StoveBlock(Main|Wood|Smoker)$|_counter |_stove |^minecraft:(furnace|smoker|blast_furnace|crafting_table|cauldron|loom|composter|cartography_table|fletching_table|grindstone|smithing_table|stonecutter|anvil|chipped_anvil|damaged_anvil|enchanting_table|brewing_stand|lectern|jukebox) |^twilightforest:(smoker|cinder_furnace) |sewing_kit|cash_register|tool_box|blueprints|sewing""")),
    ("tables", ("Tables & Desks", "handcrafted:oak_table", r"""(Table|Desk|SideTable|Nightstand|BigTable|LargeTable|PalmTable)(Block)?$|_(table|desk|nightstand) """)),
    ("cabinets", ("Cabinets, Shelves & Storage", "handcrafted:oak_cupboard", r"""(Cabinet|Drawer|Shelf|Cupboard|SideBoard|Dresser|ItemShelf|PalmCabinet|WoodenCrate|Coffer|ExplorersBox|Safe|Basket|BreadBox|BottleStorage|NineBottleStorage|FourBottleStorage|BigBottleStorage|NetherNineBottleStorage|NetherFourBottleStorage|NetherBigBottleStorage|WineBox|StoragePot|MetalBarrel|WasteDrum|Gingerbarrel|KeepsakeCasket|ToolRack|CardboardBox|RaccoonStash|TrashCan|Bin|TFChest|Barrel|Chest|TrappedChest|EnderChest|Sack|Bookshelf|ChiseledBookShelf|LunchBasket)(Block)?$
|bookshelf |_bookshelf|^minecraft:(chest|barrel|bookshelf|chiseled_bookshelf|trapped_chest|ender_chest|.*shulker_box) |(?<!vallumraptor)_chest """)),
    ("lighting", ("Lighting", "furniture:lamp_white", r"""(Lamp|Lantern|Sconce|CandleHolder|Candelabra|Brazier|StreetLantern|OilLantern|PaperLantern|Torch|Candle|SkullCandle|FirePit|Campfire|TallPalmTorch|BioluminescentTorch|MagneticLight|TeslaBulb|WaywardLantern|EndLamp|SirenLight|FireflyJar|SconceLever|FireLog)(Block)?$|lantern|_lamp|lamp_|sconce|_torch|torch_|:torch |candle|candelabra|brazier|firefly_jar|end_rod|^torchmaster|glow_goop|:sundrop |chandelier""")),
    ("windows", ("Shutters, Curtains & Trim", "another_furniture:oak_shutter", r"""(Shutter|Curtain|Awning|Window|WindowSill|PillarTrim|CornerTrim|Lattice|Chimney|CopperChimney|Banister|WindVane)(Block)?$|shutter|curtain|awning|_window |lattice|beach_parasol|_banister |steam_vent""")),
    ("rugs", ("Rugs & Cushions", "handcrafted:red_cushion", r"""(Cushion|Doormat|CanvasRug|TatamiMat|TatamiHalfMat|WoolCarpet|BisonCarpet|BlockBisonCarpet)(Block)?$|cushion|_carpet |_carpet_block |_rug |doormat|:tatami|moss_carpet""")),
    ("planters", ("Pots, Planters & Flower Boxes", "another_furniture:oak_flower_box", r"""(PotBlock|FlowerBox|FlowerPotBig|FlowerPotSmall|Planter|FlowerPot|DecoratedPot|Urn|Terrarium|GrapevinePot)(Block)?$|PotBlock$|flower_box|planter|flower_pot|_pot |decorated_pot|supplementaries:urn""")),
    ("walldecor", ("Wall Decor, Clocks & Signs", "furniture:oak_mirror", r"""(Mirror|Clock|GrandfatherClock|WallDecoration|WallDisplay|SmallPainting|Wreath|Blackboard|NoticeBoard|WorkBoard|CavePainting|MuralBlock|CompletionistBanner|Flag|Banner|CustomPainting|MagicPainting|ItemFrame|StreetSign|FrameBlock)(Block|Item)?$|mirror|clock |clock_block|painting |_mural_|curved_azure_seastone|:hearth |wreath|banner |_flag|:flag_|standard |item_frame |blackboard|notice_board|street_sign|^meadow:frame |canvas_sign |:sign_post""")),
    ("trophies", ("Trophies, Statues & Plushes", "handcrafted:wolf_trophy", r"""(Trophy|WallTrophy|HangingTrophy|StatueTrophy|Statue|Plush|RaccoonPlush|PlushBear|TanukiStatue|Skull|WitherSkull|PlayerHead|EndermanSkull|MiniatureStructure|Statue_Block|Cataclysm_Skull_Block|ArmorPile|ForsakenIdol|Effigy)(Block)?$|trophy|statue|plush|_skull |_head |_effigy|totem|armor_stand |scarecrow|hat_stand |miniature_structure|tyros""")),
    ("table_food", ("Food & Drink to Place", "bakery:strawberry_cake", r"""(EffectFood|EffectFoodTray|Cake|EatableBox|StackableEatable|StackableJar|ChocolateTart|BundtCake|LinzerTart|ApplePie|GlowberryTart|Pudding|WineBottle|NetherWineBottle|Beverage|Food|TeaCup|TeaJug|Cocktail|Pie|RotatedFeast|Feast|GleamingSalad|RiceRollMedley|Cheese|IceCream|DinosaurChop|BreadBasket|Ham)(Block)?$|_cake |_pie |_wine |^bakery:(jar|.*_jam|bun) |_jam |_jar$|:gingerbread |stuffed_pumpkin|_tart |cooked_ice_spider_egg""")),
    ("farmyard", ("Crates, Sacks & Farm Pieces", "farm_and_charm:feeding_trough", r"""_bag |_crate |_bale |^brewery:dried_|:(oat_ball|barley_ball) |PetBowl|FeedingTrough|Chicken(Nest|Coop)|Silo|(?<!penguin)_egg |food_bowl|raccoon_nest|tree_hollow|live_trap|WheelBarrow|WateringCan|:can |_feeder""")),
    ("knickknacks", ("Knick-knacks & Set Pieces", "supplementaries:globe", r"""(Telescope|Gramophone|Globe|SnowGlobe|HourGlass|Goblet|Crockery|CrockeryCombo|StackableBook|BookStack|TypeWriter|DinnerBell|ServiceBell|Bell|TableSet|Board|CakeStand|CakeDisplay|CupcakeDisplay|Tray|Display|CrystalDisplay|BoatInAJar|Jar|JarBoat|FishTank|Pedestal|TrophyPedestal|Present|Cage|Radio|Camera|WheelBarrow|WateringCan|Can|Jug|BeerMugFlowerPot|MessageInABottle|Seashell|SandBucket|BeachGoal|HummingbirdFeeder|ButterflyFeeder|ButterflyMicroscope|ButterflyOrigami|BottledButterfly|BottledCaterpillar|PetBowl|FoodBowl|FeedingTrough|ChickenNest|ChickenCoop|RaccoonBell|LiveTrap|Wagasa|Gong|Drum|Cannon|CannonBall|Bellows|HologramProjector|Stackable|StackableLog|Backpack|Enderpack|RopeAndNail|Starfish|SnailShell|PaperLantern|Beacon|Conduit|Cursed_Tombstone_Block|BlockReptileEgg|MultipleDinosaurEggs|DinosaurEgg|TreeHollow|RaccoonNest|Silo|Crank|Pulley|TurnTable|Waystone|Gumdrop|SugarCube|GummyRing|CandyCane|SmallCandyCane|Peppermint|BoneRibs|ThinBone|HollowBone|AmberMonolith|Beholder|CopperValve|Altar_Of_\w+)(Block|_Block)?$
|GumdropButton$|^realmrpg_skeletons:|_starfish |popcorn_tin |^brewery:dried_|:(sugar_cube|stink_bottle|banana_peel|capsid|void_worm_beak|oat_ball|barley_ball|iron_gate|gold_gate) |^minecraft:(carved_pumpkin|jack_o_lantern|bell|cake|chain|book|writable_book|note_block|lightning_rod|scaffolding) |_bag |_crate |^beachparty:(radio|beach_goal|seashell|sand_bucket|message) |^dinner:rose |:bunting |:lunch_basket |^waystones:|^raccoons:|^camping:|chrysalis|_egg |beer_mug|firefly |cicada|moonworm|basket|_barrel|jewelry|cookbook|_pack |rope |_bale |wheelbarrow|snowglobe|bottled_|origami|tombstone|altar""")),
])
WOODS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "bamboo", "crimson", "warped", "pine", "palm", "dark_cherry"]
COLOURS = ["white", "light_gray", "gray", "black", "brown", "red", "orange", "yellow", "lime", "green", "cyan", "light_blue", "blue", "purple", "magenta", "pink"]


def clean(rule):
    return re.compile(rule.replace("\n", ""))


def shape(path):
    """(the piece without its wood or colour, that wood or colour's place in the list)"""
    p = path.split("/")[-1]
    for names, base in ((COLOURS, 100), (WOODS, 0)):
        for n in sorted(names, key=len, reverse=True):
            if p.startswith(n + "_"):
                return p[len(n) + 1:], base + names.index(n)
            if p.endswith("_" + n):
                return p[:-len(n) - 1], base + names.index(n)
    return p, 50


def hidden():
    """the copies that duplicate_groups.js hides: all but the first of a group"""
    text = (PACK / "kubejs/startup_scripts/duplicate_groups.js").read_text(encoding="utf-8")
    text = re.sub(r"//.*", "", text)
    return {i for row in re.findall(r"items: \[([^\]]*)\]", text) for i in re.findall(r"'([^']+)'", row)[1:]}


def sort_items(items):
    copies = hidden()
    never, rules = clean(NEVER), [(tag, clean(g[2])) for tag, g in GROUPS.items()]
    out, rest = {tag: [] for tag in GROUPS}, []
    for i, cls, _ in items:
        if never.search(i) or i in copies:
            continue
        text = f"{i} {cls}".replace("candlelight:", "dinner:")  # that mod's name is no candle
        tag = next((t for r, t in FIRST if re.search(r, i) and (not cls.startswith("-") or i in LOOSE or "_sheet" in i)), None) or next((t for t, r in rules if (r.search(text) or r.search(cls)) and (not cls.startswith("-") or i in LOOSE)), None)
        if tag:
            out[tag].append((i, cls))
        else:
            rest.append((i, cls))
    for tag, row in out.items():
        kind = lambda i: re.sub(r"^.*_(?=[a-z]+$)", "", shape(i.split(":")[1])[0])
        size = Counter(kind(i) for i, _ in row)
        if tag == "knickknacks":
            rank = lambda m: MODS.index(m) if m in MODS else len(MODS) + (1 + LAST.index(m) if m in LAST else 0)
            row.sort(key=lambda e: (rank(e[0].split(":")[0]), e[0].split(":")[0], -size[kind(e[0])], kind(e[0]), shape(e[0].split(":")[1])))
            continue
        # woods of other mods all the way at the end; a kind with many pieces first; within that by mod, piece, wood or colour
        row.sort(key=lambda e: (e[0].startswith("everycomp:"), -size[kind(e[0])], kind(e[0]), e[0].split(":")[0], shape(e[0].split(":")[1])))
    return out, rest


LOOSE = {"minecraft:painting", "minecraft:item_frame", "minecraft:glow_item_frame", "minecraft:armor_stand", "minecraft:book", "minecraft:writable_book",
         "handcrafted:fancy_painting", "twilightforest:magic_painting", "supplementaries:hat_stand", "supplementaries:bunting", "supplementaries:lunch_basket", "supplementaries:sign_post"}  # placed, though not as blocks (books: piles of Supplementaries)


def write(out):
    def lines(row):
        by = OrderedDict()
        rows, now = [], None
        for i, _ in row:
            mod, path = i.split(":")
            if mod != now:
                rows.append([mod, []])
                now = mod
            rows[-1][1].append(path)
        return ",\n".join(f"    ['{m}', '{' '.join(p)}']" for m, p in rows)
    text = ["// Written by tools/furniture/groups.py: change the rules there, not this list.",
            "// Every placeable piece of furniture and decoration, from all mods, by what it is. Each group is a creative tab, and an item tag",
            "// (server_scripts/furniture_tags.js) to look for in JEI: #seating, #tables, #knickknacks, ... and #all_furniture.", "",
            "global.FURNITURE_GROUPS = ["]
    for tag, (title, icon, _) in GROUPS.items():
        text.append(f"  {{ tag: '{tag}', furniture: {'false' if tag in ('trophies', 'table_food', 'farmyard', 'knickknacks') else 'true'}, title: \"{title}\", icon: '{icon}', items: [\n{lines(out[tag])}\n  ] }},")
    text += ["]", ""]
    OUT.write_text("\n".join(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
    items = [e.split("|")[:3] for line in text.splitlines() if "ZZ " in line for e in line.split("ZZ ", 1)[1].split(";;")]
    out, rest = sort_items(items)
    known = {i for i, *_ in items}
    for tag, row in out.items():
        print(f"{tag:12} {len(row):5} ({sum(i.startswith('everycomp:') for i, _ in row)} modded woods)", "" if GROUPS[tag][1] in known else "NO SUCH ICON " + GROUPS[tag][1])
    if "--rest" in sys.argv:
        plain = re.compile(r"(Stair|Slab|Fence|FenceGate|Wall|RotatedPillar|Leaves|Sapling|Button|PressurePlate|Flower|TallGrass|Bush|Grass|Glass|Door|TrapDoor|Ore|Sand|Log|Plant|Vine|Bridge|Sign|Crop|Mushroom)\w*$|^Block$|Bridge|^-|Branch|Shrub|HollowLog")
        for i, c in rest:
            if not plain.search(c):
                print("  rest", i, c)
    else:
        write(out)
        print(OUT, OUT.stat().st_size, "bytes")
