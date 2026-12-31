"""Turns town_sites.json (from town.py) into Reece's roster: who works where, lives where, and what each store keeps.

    python tools/reece/crew.py WORLD_FOLDER

WORLD_FOLDER is the same world town.py was given: the build functions are laid over it, and the couriers' routes are
walked out on the result. Rewrites kubejs/data/fotf/reece/roster.json but for its owner and noble, and the places of the
quest characters who move (tools/quests/src/npc_positions.json; run tools/quests/make_quests.py afterwards).
"""
import heapq
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seams")]
import survey  # noqa: E402

PACK = HERE.parents[1]
ROSTER = PACK / "kubejs/data/fotf/reece/roster.json"
FUNCTIONS = PACK / "kubejs/data/fotf/functions/reece"
STREETS = ("dirt_path", "cobblestone", "mossy_cobblestone", "gravel", "planks", "spruce_slab", "stripped_oak_log", "stripped_spruce_log")
# what everyone is called; none of the quest characters' names
NAMES = {
    "miner": ["Miner Garrick", "Miner Tilda", "Miner Osric", "Miner Brunna", "Miner Dunstan", "Miner Helga"],
    "woodcutter": ["Forester Rowan", "Forester Ansel", "Forester Birgit"],
    "farmer": ["Farmer Alder", "Farmer Marjory", "Farmer Tobin", "Farmer Clover", "Farmer Barnaby", "Farmer Wynn"],
    "herder": ["Shepherd Linnet", "Shepherd Jory", "Shepherd Poppy"],
    "fisherman": ["Fisher Fenwick", "Fisher Isemay"],
    "cook": ["Baker Hawise"], "storekeeper": ["Quartermaster Edmund"],
    "merchant": ["Greengrocer Pernel", "Baker Oswin", "Butcher Hamo", "Dairymaid Elswyth", "Fishmonger Morcar", "Weaver Isolde", "Joiner Linden", "Collier Bertram"],
    "courier": ["Carter Wilf", "Carter Nesta", "Carter Hugo", "Carter Sorrel"],
}
RESIDENTS = ["Agnes", "Benedict", "Cecily", "Doran", "Eloise", "Florian", "Gytha", "Harding", "Ivy", "Halden", "Aldith", "Leofric", "Mabel", "Wystan", "Ottilie",
             "Perkin", "Quenna", "Radulf", "Sunniva", "Thurstan", "Una", "Vidar", "Winifred", "Yorick", "Ysolt"]
SEEDS = {"Wheat": "minecraft:wheat_seeds", "Carrots": "minecraft:carrot", "Potatoes": "minecraft:potato", "Beetroot": "minecraft:beetroot_seeds",
         "Corn": "farm_and_charm:kernels", "Barley": "farm_and_charm:barley_seeds", "Oats": "farm_and_charm:oat_seeds",
         "Lettuce": "farm_and_charm:lettuce_seeds", "Strawberries": "farm_and_charm:strawberry_seeds", "Onions": "farmersdelight:onion",
         "Cabbages": "farmersdelight:cabbage_seeds", "Flax": "supplementaries:flax_seeds", "Tea": "herbalbrews:tea_blossom",
         "Coffee": "herbalbrews:coffee_beans", "Ginger": "snowyspirit:ginger_flower"}
PENS = {  # name on the plan: (what the herder treats it as, the animal). No goats: they jump any fence.
    "Cows": ("cow", "minecraft:cow"), "Sheep": ("sheep", "minecraft:sheep"), "Pigs": ("pig", "minecraft:pig"),
    "Chickens": ("chicken", "minecraft:chicken"), "Turkeys": ("chicken", "wildernature:turkey"),
    "Water buffalo": ("cow", "meadow:water_buffalo"), "Mooblooms": ("cow", "friendsandfoes:moobloom"),
    "Bighorn sheep": ("sheep", "twilightforest:bighorn_sheep")}

GUARDS = ["Guard Aldric", "Guard Berta", "Guard Cuthbert", "Guard Dagmar", "Guard Edric", "Guard Freya", "Guard Godwin", "Guard Hilda"]
WATCH = ["Guard Ivo", "Guard Johanna", "Guard Konrad", "Guard Lisbeth", "Guard Merrick", "Guard Norna", "Guard Oswald", "Guard Petronel", "Guard Quentin",
         "Guard Rosamund", "Guard Sigmund", "Guard Theda", "Guard Ulric", "Guard Verena", "Guard Walburga", "Guard Wulfstan"]  # they walk the streets; the others keep the towers
# villagers who live in the halls, besides whoever works there
LODGERS = {"Great forge": 1, "School": 1, "Tavern": 3, "Observatory": 1, "Furrow farm": 2, "Sanctuary": 1, "Miners' guild": 2,
           "Weaving house": 2, "Sawmill": 1, "Manor": 4, "Lake villa": 3}
# where the quest characters who move stood before: that ground has to be loaded for them to be fetched
STOOD = {"gil": (3408, -4056), "halloway": (3417, -4068), "hale": (3370, -4089), "brannock": (3362, -4082), "vesna": (3335, -4102),
         "rue": (3316, -4130), "bess": (3356, -4116), "ilse": (3373, -4094), "marta": (3404, -4090), "fern": (3417, -4120),
         "dagna": (3345, -4073), "nell": (3322, -4093), "olsen": (3354, -4145)}

# what each kind of store never runs out of (id: how many); every store also keeps food and emeralds for wages
FLOORS = {
    "wood": {"iron_axe": 2, "oak_sapling": 16, "bone_meal": 16},
    "mine": {"iron_pickaxe": 2, "iron_shovel": 2, "torch": 32},
    # farmers pick whichever field within 64 blocks has waited longest, so every barn keeps seed for every crop
    "farm": {"stone_hoe": 2, "stone_axe": 1, "shears": 1, "bucket": 4, "wheat": 16, **{seed: 32 for seed in SEEDS.values()}},
    "deep": {"iron_pickaxe": 2, "iron_shovel": 1, "torch": 64, "cobblestone": 32},
    "fish": {"fishing_rod": 2},
    "market": {"coal": 8, "bucket": 4},
}
STORES = {  # name: (id, kinds of work done from it)
    "Market store": ("market", ["market"]), "Wood store": ("wood", ["wood"]), "Mine store": ("mine", ["mine"]),
    "North store": ("north", ["wood", "mine"]), "Farm store": ("farm", ["farm"]), "East barn": ("east", ["farm", "mine"]),
    "Shore barn": ("shore", ["farm"]), "Dock store": ("dock", ["fish"]),
    "Mine 1 store": ("hill_west", ["deep"]), "Mine 3 store": ("hill_north", ["deep"]), "Mine 5 store": ("hill_east", ["deep"]),
    "Mine 2 store": ("deep_west", ["deep"]), "Mine 4 store": ("deep_north", ["deep"]), "Mine 6 store": ("deep_east", ["deep"]),
}
HOIST = {"deep_west": "mine", "deep_north": "north", "deep_east": "east",  # what is dug goes on from the mine's store to this one
         "hill_west": "mine", "hill_north": "north", "hill_east": "east"}
CAPS = {"diamond": 64, "raw_gold": 128}  # a store keeps 256 of anything else before the rest is thrown out
# starting stock of the market store, so no stall opens empty
OPENING = [("wheat", 32), ("carrot", 32), ("potato", 32), ("beetroot", 16), ("bread", 18), ("baked_potato", 16), ("beef", 12), ("porkchop", 12),
           ("mutton", 12), ("chicken", 12), ("leather", 8), ("egg", 16), ("milk_bucket", 2), ("cod", 16), ("salmon", 12), ("white_wool", 16),
           ("feather", 16), ("oak_log", 64), ("spruce_log", 32), ("oak_sapling", 8), ("cobblestone", 64), ("coal", 24), ("raw_copper", 16),
           ("raw_iron", 6), ("wheat_seeds", 32), ("apple", 8), ("farm_and_charm:corn", 32), ("farm_and_charm:lettuce", 16),
           ("farm_and_charm:strawberry", 16), ("farm_and_charm:barley", 32), ("farm_and_charm:oat", 32), ("farmersdelight:onion", 32),
           ("farmersdelight:cabbage", 16), ("supplementaries:flax", 16), ("herbalbrews:green_tea_leaf", 16), ("herbalbrews:coffee_beans", 16),
           ("snowyspirit:ginger", 16), ("wildernature:turkey_meat", 8), ("meadow:raw_buffalo_meat", 8)]
STALLS = {  # what each merchant sells: (item, how many, emeralds), at most 12
    "Produce": [("wheat", 16, 1), ("carrot", 16, 1), ("potato", 16, 1), ("beetroot", 12, 1), ("farm_and_charm:corn", 12, 1),
                ("farmersdelight:onion", 16, 1), ("farmersdelight:cabbage", 8, 1), ("farm_and_charm:lettuce", 8, 1),
                ("farm_and_charm:strawberry", 12, 1), ("wheat_seeds", 32, 1), ("beetroot_seeds", 16, 1), ("apple", 4, 1)],
    "Bakery": [("bread", 6, 1), ("baked_potato", 8, 1), ("farm_and_charm:barley", 16, 1), ("farm_and_charm:oat", 16, 1),
               ("herbalbrews:green_tea_leaf", 8, 1), ("herbalbrews:coffee_beans", 8, 1), ("snowyspirit:ginger", 8, 1),
               ("farm_and_charm:kernels", 16, 1), ("farm_and_charm:barley_seeds", 16, 1), ("farm_and_charm:oat_seeds", 16, 1),
               ("farm_and_charm:strawberry_seeds", 16, 1), ("herbalbrews:tea_blossom", 8, 1)],
    "Butcher": [("beef", 6, 1), ("porkchop", 6, 1), ("mutton", 6, 1), ("chicken", 6, 1), ("cooked_beef", 4, 1), ("cooked_porkchop", 4, 1),
                ("cooked_mutton", 4, 1), ("cooked_chicken", 5, 1), ("leather", 4, 1),
                ("wildernature:turkey_meat", 4, 1), ("meadow:raw_buffalo_meat", 4, 1)],
    "Dairy & eggs": [("milk_bucket", 1, 2), ("egg", 8, 1)],
    "Fish": [("cod", 8, 1), ("salmon", 6, 1), ("cooked_cod", 5, 1), ("cooked_salmon", 4, 1), ("tropical_fish", 2, 1), ("pufferfish", 2, 1)],
    "Wool": [("white_wool", 4, 1), ("black_wool", 4, 1), ("gray_wool", 4, 1), ("light_gray_wool", 4, 1), ("brown_wool", 4, 1),
             ("feather", 12, 1), ("leather", 4, 1), ("supplementaries:flax", 8, 1), ("supplementaries:flax_seeds", 16, 1)],
    "Timber": [("oak_log", 16, 1), ("spruce_log", 16, 1), ("dark_oak_log", 16, 1), ("oak_sapling", 4, 1), ("stick", 32, 1)],
    "Stone & coal": [("cobblestone", 32, 1), ("coal", 8, 1), ("raw_copper", 12, 1), ("raw_iron", 3, 1), ("raw_gold", 2, 1), ("redstone", 8, 1),
                     ("lapis_lazuli", 6, 1), ("diamond", 1, 16), ("cobbled_deepslate", 32, 1), ("gravel", 16, 1), ("flint", 8, 1), ("dirt", 32, 1)],
}
# what couriers carry, in loads. A courier has room for nine stacks, so eight kinds at a time and back to the market after each.
TIMBER = [("oak_log", 64), ("spruce_log", 64), ("dark_oak_log", 64), ("oak_sapling", 8), ("stick", 32)]
STONE = [("cobblestone", 64), ("coal", 32), ("raw_copper", 32), ("raw_iron", 32), ("raw_gold", 16), ("redstone", 32), ("lapis_lazuli", 32),
         ("diamond", 8)]
FIELD = [("wheat", 64), ("carrot", 64), ("potato", 64), ("beetroot", 64), ("farm_and_charm:corn", 64), ("farmersdelight:onion", 64),
         ("farmersdelight:cabbage", 64), ("farm_and_charm:lettuce", 64)]
GARDEN = [("farm_and_charm:barley", 64), ("farm_and_charm:oat", 64), ("farm_and_charm:strawberry", 64), ("supplementaries:flax", 64),
          ("herbalbrews:green_tea_leaf", 32), ("herbalbrews:coffee_beans", 32), ("snowyspirit:ginger", 32), ("wheat_seeds", 32)]
MEAT = [("beef", 32), ("porkchop", 32), ("mutton", 32), ("chicken", 32), ("wildernature:turkey_meat", 32), ("meadow:raw_buffalo_meat", 32),
        ("leather", 16), ("feather", 16)]
WOOL = [("white_wool", 32), ("black_wool", 16), ("gray_wool", 16), ("light_gray_wool", 16), ("brown_wool", 16), ("egg", 32), ("milk_bucket", 4)]
CATCH = [("cod", 64), ("salmon", 64), ("tropical_fish", 16), ("pufferfish", 16)]
BARN = [FIELD, GARDEN, MEAT, WOOL]


def rounds(*stops):
    """market, store, market, store...: one load a trip"""
    return [leg for name, load in stops for leg in (("Market store", None), (name, [load]))]


ROUTES = [  # couriers go round for ever; at the market they put down everything
    rounds(("Wood store", TIMBER), ("Mine store", STONE), ("North store", TIMBER), ("North store", STONE)),
    rounds(*(("Farm store", load) for load in BARN)),
    rounds(*(("East barn", load) for load in BARN + [STONE])),
    rounds(*(("Shore barn", load) for load in BARN), ("Dock store", CATCH)),
]


def areas_of(worker):
    return ([worker["area"]] if "area" in worker else []) + worker.get("extra_areas", [])


def mc(item):
    return item if ":" in item else "minecraft:" + item


class Built(survey.World):
    """the world with the build functions laid over it"""

    def __init__(self):
        super().__init__()
        self.over = {}
        for f in [*FUNCTIONS.glob("build_*.mcfunction"), *FUNCTIONS.glob("crops_*.mcfunction")]:
            for text in f.read_text(encoding="utf-8").splitlines():
                t = text.split(" ", 7 if text.startswith("fill") else 4)
                n = [int(v) for v in t[1:-1]]
                (x, y, z), (x2, y2, z2) = n[:3], n[-3:]
                name = t[-1].split("[")[0].split("{")[0]
                for a in range(x, x2 + 1):
                    for b in range(y, y2 + 1):
                        for c in range(z, z2 + 1):
                            self.over[a, b, c] = name if ":" in name else "minecraft:" + name

    def name(self, x, y, z):
        return self.over.get((x, y, z)) or super().name(x, y, z)


class Walk:
    """finds a way on foot between two spots, along the streets where it can"""

    def __init__(self, world):
        self.world, self.seen = world, {}

    def stand(self, x, y, z):
        if (x, y, z) not in self.seen:
            name = lambda b: self.world.name(x, b, z).split(":")[-1]
            soft = lambda s: s in ("air", "cave_air", "carpet") or s.endswith("carpet") or any(
                w in s for w in ("grass", "fern", "flower", "tulip", "poppy", "dandelion", "bluet", "daisy", "wild_", "petal", "clover")) and s != "grass_block"
            under = name(y - 1)
            ok = soft(name(y)) and soft(name(y + 1)) and not soft(under) and not any(
                w in under for w in ("water", "fence", "wall", "leaves", "lantern", "farmland", "door", "chain", "lava", "sign", "campfire"))
            self.seen[x, y, z] = (1 if any(w in under for w in STREETS) else 5) if ok else 0
        return self.seen[x, y, z]

    def path(self, start, end):
        settle = lambda p: next(([p[0] + i, p[1] + j, p[2] + k] for r in range(4) for i in range(-r, r + 1) for k in range(-r, r + 1)
                                 for j in (0, 1, -1, 2, -2, 3, -3) if self.stand(p[0] + i, p[1] + j, p[2] + k)), None)
        a, b = tuple(settle(start)), tuple(settle(end))
        far = lambda p: abs(p[0] - b[0]) + abs(p[2] - b[2])
        best, came, queue = {a: 0}, {a: None}, [(far(a), a)]
        while queue:
            _, p = heapq.heappop(queue)
            if p == b:
                out = []
                while p:
                    out.append(p)
                    p = came[p]
                return out[::-1]
            for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for j in (0, 1, -1):
                    n = (p[0] + i, p[1] + j, p[2] + k)
                    if not (3210 < n[0] < 3700 and -4320 < n[2] < -4020):
                        continue
                    cost = self.stand(*n)
                    if cost and best[p] + cost < best.get(n, 1e9):
                        best[n], came[n] = best[p] + cost, p
                        heapq.heappush(queue, (best[n] + far(n), n))
        raise SystemExit(f"no way on foot from {start} to {end}")


def main():
    survey.WORLD = Path(sys.argv[1])
    data = json.loads((HERE / "town_sites.json").read_text(encoding="utf-8"))
    sites, old = data["sites"], json.loads(ROSTER.read_text(encoding="utf-8"))
    named = {s["name"]: s for s in sites if s["name"] not in ("Home",)}
    middle = lambda s: (s["box"][0] + s["box"][2] / 2, s["box"][1] + s["box"][3] / 2)
    apart = lambda p, q: ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5
    beds = {id(s): [] for s in sites}

    def live(site, must=True):
        """the best free sleeping spot of a house, downstairs if there is one"""
        spots = sorted(site["homes"], key=lambda h: h[1] != site["floor"])
        for x, y, z in spots:
            if all(abs(x - a) > 2 or abs(z - c) > 2 or abs(y - b) > 2 for a, b, c in beds[id(site)]):
                beds[id(site)].append((x, y, z))
                return [x, y, z]
        if must:
            raise SystemExit(f"no bed left in {site['name']} {site['box']}")
        print("no bed left in", site["name"])

    spare = [s for s in sites if s["kind"] == "home" and s["homes"]]

    def nearest_home(point):
        site = min(spare, key=lambda s: apart(middle(s), point))
        spare.remove(site)
        return live(site)

    stores = []
    for name, (sid, kinds) in STORES.items():
        s = named[name]
        floors = {}
        for kind in kinds:
            floors.update({mc(i): n for i, n in FLOORS[kind].items()})
        stores.append({"id": sid, "name": name, "pos": s["area"]["pos"], "size": s["area"]["size"], "containers": s["chests"], "floors": floors,
                       "door": [s["door"][0], s["ground"] + 1 if "ground" in s else s["floor"], s["door"][1]],
                       **({"hoist": HOIST[sid]} if sid in HOIST else {})})
    store = {s["name"]: s["id"] for s in stores}
    workers = []

    def hire(wid, kind, home, where, areas, **more):
        first, *rest = areas or [None]
        w = {"id": wid, "entity": f"workers:{kind}", "name": NAMES[wid.split("_")[0]][int(wid.split("_")[1]) - 1 if "_" in wid else 0], "home": home, "store": store[where], **({"area": first} if first else {}), **more}
        if rest:
            w["extra_areas"] = rest
        workers.append(w)

    # mines
    for n in range(1, 7):
        m = named[f"Mine {n}"]
        rooms = [{"type": "workers:miningarea", "pos": [r["corner"][0], r["corner"][1] - 1, r["corner"][2]], "size": [16, 8, 16],
                  "facing": r["facing"], "room": r["room"], "door": r["door"]} for r in m["rooms"]]
        deep = {"lift": m["lift"]} if "lift" in m else {}
        where = f"Mine {n} store"
        # reece_town.js opens the rooms one after the other; the first is the area everything else here goes by
        hire(f"miner_{n}", "miner", live(named[f"Miner {n}"]), where, rooms[:1], vein=m["vein"], rooms=rooms, **deep)
    # woods
    lots = sorted((s for s in sites if s["kind"] == "wood"), key=lambda s: s["name"])
    for n, (mine, where) in enumerate([((0, 2), "Wood store"), ((1, 3), "Wood store"), ((4, 5), "North store")], 1):
        areas = [{"type": "workers:lumberarea", "pos": lots[i]["area"]["pos"], "size": lots[i]["area"]["size"], "sapling": "minecraft:oak_sapling"} for i in mine]
        hire(f"woodcutter_{n}", "lumberjack", live(named[f"Woodcutter {n}"]), where, areas)
    # fields: every 9x9 plot goes to a farmer whose barn is in reach (workers look 64 blocks round for storage), nearest home first
    farmers, barns = [named[f"Farmer {n}"] for n in range(1, 7)], ("Farm store", "East barn", "Shore barn")
    barn = [min(barns, key=lambda b: apart(middle(named[b]), middle(f))) for f in farmers]
    plots = {n: [] for n in range(6)}
    options = lambda p: [n for n in range(6) if apart(middle(named[barn[n]]), (p[0] - 4, p[2] + 4)) < 62]
    fields = [(crop, p) for s in sites if s["kind"] == "field" for crop, p in zip(s["crops"], s["plots"])]
    for crop, p in sorted(fields, key=lambda f: len(options(f[1]))):
        spot = (p[0] - 4, p[2] + 4)
        near = min(options(p) or range(6), key=lambda n: apart(middle(farmers[n]), spot) + (0 if options(p) else 1000 * apart(middle(named[barn[n]]), spot)) + 5 * len(plots[n]))
        plots[near].append({"type": "workers:croparea", "pos": p, "size": [9, 2, 9], "seed": SEEDS[crop]})
    for n, f in enumerate(farmers):
        hire(f"farmer_{n + 1}", "farmer", live(f), barn[n], plots[n])
    # pastures
    herders = [("herder_1", live(named["Animal farmer 1"]), "Farm store"), ("herder_2", live(named["Animal farmer 2"]), "East barn"),
               ("herder_3", nearest_home(middle(named["Shore barn"])), "Shore barn")]
    pens = {h[0]: [] for h in herders}
    for s in sites:
        if s["kind"] == "pasture":
            near = min(herders, key=lambda h: apart(middle(named[h[2]]), middle(s)))
            pens[near[0]].append({"type": "workers:animalpenarea", "pos": s["area"]["pos"], "size": s["area"]["size"],
                                  "animal": PENS[s["animal"]][0], "entity": PENS[s["animal"]][1], "spots": s["spots"], "gate": s["gate"],
                                  "rows": s["rows"], "most": min(max(round(s["cells"] / 45), 5), 14)})
    for wid, home, where in herders:
        hire(wid, "animal_farmer", home, where, pens[wid])
    # the docks
    water = named["Fishing water"]
    area = {"type": "workers:fishingarea", "pos": water["area"]["pos"], "size": water["area"]["size"]}
    hire("fisherman_1", "fisherman", live(named["Fisher's house"]), "Dock store", [area], spot=water["spots"][0])
    hire("fisherman_2", "fisherman", nearest_home((3426, -4128)), "Dock store", [dict(area)], spot=water["spots"][1])
    # the market
    kitchen = named["Cook's bakery"]
    hire("cook", "cook", nearest_home(middle(kitchen)), "Market store",
         [{"type": "workers:kitchenarea", "pos": kitchen["area"]["pos"], "size": kitchen["area"]["size"], "containers": kitchen["chests"]}])
    market = next(s for s in stores if s["id"] == "market")
    hire("storekeeper", "storekeeper", nearest_home(middle(named["Market store"])), "Market store",
         [{"type": "workers:storagearea", "pos": market["pos"], "size": market["size"]}])
    for n, (name, trades) in enumerate(STALLS.items(), 1):
        s = named[name]
        home = live(named["Merchant homes"]) if n == 1 else nearest_home(middle(s))
        hire(f"merchant_{n}", "merchant", home, "Market store",
             [{"type": "workers:marketarea", "pos": s["area"]["pos"], "size": s["area"]["size"], "name": f"Reece {name}", "containers": s["chests"],
               "stand": s["stand"]}],
             trades=[{"give": {"item": mc(i), "count": c}, "cost": {"item": "minecraft:emerald", "count": e}, "limit": -1} for i, c, e in trades])
    # couriers
    walk, doors = Walk(Built()), {s["name"]: s["door"] for s in stores}
    for n, stops in enumerate(ROUTES, 1):
        route, length = [], 0
        for i, (stop, loads) in enumerate(stops):
            here = {"pos": None, "store": store[stop]}
            way = walk.path(doors[stop], doors[stops[(i + 1) % len(stops)][0]])
            if loads is None:
                route.append({**here, "pos": list(way[0]), "put": True})
            else:
                for load in loads:
                    for part in range(0, len(load), 8):
                        route.append({**here, "pos": list(way[0]), "take": [[mc(a), c] for a, c in load[part:part + 8]]})
            route += [{"pos": list(p)} for p in way[14:-8:14]]
            length += len(way)
        house = live(named[f"Courier {n}"]) if f"Courier {n}" in named else nearest_home(middle(named["Market store"]))
        hire(f"courier_{n}", "courier", house, "Market store", [], route=route)
        print("Courier", n, len(route), "waypoints,", length, "blocks round")
    # and the way to the lift for those who go down one: too far for a worker to find without help
    for w in workers:
        if "lift" in w:
            x, y, z = w["home"]
            site = next(s for s in sites if [x, y, z] in s.get("homes", []))
            way = walk.path([site["door"][0], site["ground"] + 1, site["door"][1]], w["lift"]["top"])
            w["lift"]["way"] = [list(p) for p in way[4:-4:8]] + [w["lift"]["top"]]
    residents = [live(s) for s in spare] + [bed for hall, count in LODGERS.items() for _ in range(count) if (bed := live(named[hall], must=False))]

    # a guard by every tower, walking up and down the streets near it
    guards, streets = [], [(int(x), h + 1, int(z)) for (x, z), h in ((c.split(","), h) for c, h in data["street"].items())] + [tuple(c) for s in sites for c in s.get("trail", [])]
    for name, s in zip(GUARDS, (s for s in sites if "guard" in s)):
        x, y, z = s["guard"]
        beat = []
        for p in sorted((p for p in streets if 8 < apart((x, z), (p[0], p[2])) < 26 and walk.stand(*p)), key=lambda p: -apart((x, z), (p[0], p[2]))):
            if len(beat) < 3 and all(apart((p[0], p[2]), (q[0], q[2])) > 9 for q in beat):
                beat.append(list(p))
        guards.append({"name": name, "post": [x, y, z], "beat": beat})

    # The towers are too far out to see the houses (a guard notices monsters within 20 blocks), so a watch walks the streets:
    # each one goes where most of what is not yet looked after lies within reach of a short round. A leg has to stay
    # under those 20 blocks too, or they don't find the way.
    feet = sorted(p for p in streets if walk.stand(*p) and p[0] % 2 == 0 and p[2] % 2 == 0)
    lonely = [(h[0], h[2]) for h in residents] + [(w["home"][0], w["home"][2]) for w in workers] + [(s["door"][0], s["door"][2]) for s in stores if s["pos"][1] > 0]
    lonely += [(s["door"][0], s["door"][1]) for s in sites if s["kind"] == "home" and "door" in s]
    lonely = [c for c in lonely if min(apart(c, (p[0], p[2])) for p in feet) < 22]
    for name in WATCH:
        near = lambda p: sum(apart(c, (p[0], p[2])) < 22 for c in lonely)
        posts = sorted((p for p in feet if all(apart((p[0], p[2]), (g["post"][0], g["post"][2])) > 24 for g in guards)), key=near, reverse=True)
        for post in posts:
            round_ = [list(post)]
            for p in sorted((p for p in feet if 9 < apart((post[0], post[2]), (p[0], p[2])) < 16), key=lambda p: -apart((post[0], post[2]), (p[0], p[2]))):
                if len(round_) == 4:
                    break
                if all(apart((p[0], p[2]), (q[0], q[2])) > 9 for q in round_) and all(len(walk.path(p, tuple(q)) or [0] * 99) < 30 for q in (round_[0], round_[-1])):
                    round_.append(list(p))
            if len(round_) > 2:
                break
        else:
            break
        if not near(post):
            break
        guards.append({"name": name, "post": round_[0], "beat": round_[1:]})
        lonely = [c for c in lonely if min(apart(c, (q[0], q[2])) for q in round_) > 20]
        print(name, round_, "left alone:", len(lonely), lonely if len(lonely) < 12 else "")

    source = PACK / "tools/quests/src/npc_positions.json"
    positions = json.loads(source.read_text(encoding="utf-8"))
    for s in sites:
        positions.update(s.get("npcs") or {})
    source.write_text(json.dumps(positions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    moved = {who: positions[who] for who in STOOD}

    # chunks to keep loaded: everywhere somebody works, lives or stores things
    chunks = set()
    def cover(x1, z1, x2, z2):
        chunks.update((a, c) for a in range(x1 >> 4, (x2 >> 4) + 1) for c in range(z1 >> 4, (z2 >> 4) + 1))
    def area_box(a):
        (x, _, z), (w, _, d) = a["pos"], a["size"]
        return {"south": (x - w + 1, z, x, z + d - 1), "north": (x, z - d + 1, x + w - 1, z), "west": (x - d + 1, z - w + 1, x, z),
                "east": (x, z, x + d - 1, z + w - 1)}[a.get("facing", "south")]
    for w in workers:
        x, _, z = w["home"]
        cover(x - 2, z, x, z + 2)
        for a in areas_of(w):
            cover(*area_box(a))
    for s in stores:
        cover(*area_box(s))
    for x, _, z in residents:
        cover(x - 2, z, x, z + 2)
    for x, z in [*STOOD.values()] + [(int(p['pos'][0] // 1), int(p['pos'][2] // 1)) for p in moved.values()] + [(g["post"][0], g["post"][2]) for g in guards]:
        cover(x, z, x, z)
    rects = []
    left = set(chunks)
    while left:  # few rectangles, every chunk once
        x, z = min(left, key=lambda c: (c[1], c[0]))
        x2 = x
        while (x2 + 1, z) in left:
            x2 += 1
        z2 = z
        while all((a, z2 + 1) in left for a in range(x, x2 + 1)):
            z2 += 1
        left -= {(a, c) for a in range(x, x2 + 1) for c in range(z, z2 + 1)}
        rects.append([[x << 4, z << 4], [(x2 << 4) + 15, (z2 << 4) + 15]])

    # the build functions, with the ground each one needs loaded
    parts = []
    for f in sorted(FUNCTIONS.glob("build_*.mcfunction"), key=lambda f: int(f.stem.split("_")[1])):
        xs, zs = [], []
        for text in f.read_text(encoding="utf-8").splitlines():
            t = text.split()
            xs += [int(t[1])] + ([int(t[4])] if t[0] == "fill" else [])
            zs += [int(t[3])] + ([int(t[6])] if t[0] == "fill" else [])
        n = int(f.stem.split("_")[1])
        parts.append({"n": n, "crops": (FUNCTIONS / f"crops_{n}.mcfunction").exists(), "load": [[min(xs) - 16, min(zs) - 16], [max(xs) + 16, max(zs) + 16]]})

    roster = {
        "_about": "Written by tools/reece/crew.py from town_sites.json; edit those, not this. An area's pos is where its entity is summoned and size is "
                  "[width, height, depth]: facing south (the default) it runs west and south from pos, facing north east and north, facing west west and "
                  "north, facing east east and south. A home is 3x4x3, west and south of its pos.",
        "owner": old["owner"], "centre": old["centre"], "radius": old["radius"], "forceloads": rects, "villager_target": old["villager_target"],
        "fq_npc_positions": {**old["fq_npc_positions"], **{who: [int(v // 1) for v in p["pos"]] for who, p in moved.items()}},
        "npc_moves": moved, "noble": old["noble"], "stores": stores,
        "caps": {mc(i): n for i, n in CAPS.items()},
        "containers": [c for s in stores for c in s["containers"]] + [c for w in workers if "area" in w for c in w["area"].get("containers", [])],
        "opening": [[mc(i), n] for i, n in OPENING], "residents": residents, "resident_names": RESIDENTS, "guards": guards, "workers": workers,
        "build": {"parts": parts, "things": data["things"], "check": [3407, 64, -4048, "minecraft:stripped_oak_log"]},
    }
    text = json.dumps(roster, indent=1, ensure_ascii=False)
    # one line per small list, or the file is all brackets
    import re
    text = re.sub(r"\[[^\[\]{}]*\]", lambda m: re.sub(r"\s+", " ", m[0]).replace("[ ", "[").replace(" ]", "]"), text)
    ROSTER.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(len(workers), "workers,", len(residents), "residents,", len(guards), "guards,", len(chunks), "chunks in", len(rects), "rectangles,",
          sum(len(p) for p in plots.values()), "plots:", [len(p) for p in plots.values()], "pens:", {k: len(v) for k, v in pens.items()})
    for w in workers:
        s = next(s for s in stores if s["id"] == w["store"])
        for a in areas_of(w):
            d = apart((a["pos"][0], a["pos"][2]), (s["pos"][0], s["pos"][2]))
            h = apart((a["pos"][0], a["pos"][2]), (w["home"][0], w["home"][2]))
            if d > 60 or h > 110:
                print("far:", w["id"], a["type"], a["pos"], f"store {d:.0f} home {h:.0f}")


if __name__ == "__main__":
    main()
