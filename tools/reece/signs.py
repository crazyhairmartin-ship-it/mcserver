"""Dresses the signs of Reece: neutral canvas, the town's own lettering, names of families on their businesses, numbers on houses.

    python tools/reece/signs.py <world> <plan.json of addresses.py> <out folder> [undo.json of the number posts to take away]

Reads the saved world and writes setblocks.txt (commands) and undo.json (what was there, block entities too). Changes nothing itself.
Every family keeps to one canvas, on whatever it runs. White canvas: places that belong to the town or to someone without a
family here; plain canvas: streets and fields. Houses have only their number, on a sign post board fixed to the wall by the door.
Can be run again on a town that has been dressed already.
The lettering is assets/fotf/font/reece.json (Jacquard 12, SIL Open Font Licence). A sign retyped by a player loses it.
Dylan, 2026-12-31: "swap to using variations of the canvas signs", "on houses use just their number on sign post signs", "more
creative names for buildings and businesses that relate to the families involved with them", font: "8", "I want the signpost signs directly
on the buildings and I'd like to limit the canvas colors to the neutral ones".
"""
import json, os, sys
from pathlib import Path
from PIL import ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import survey

FONT = "fotf:reece"
TTF = Path(__file__).resolve().parents[2] / "kubejs/assets/fotf/font/jacquard12.ttf"
SIZE = 10.5
FAMILY = {"Flint": "gray", "Greenwood": "brown", "Barley": "", "Appleby": "light_gray", "Barrow": "brown", "Lindley": "", "Wickham": "light_gray", "Reed": "brown",
          "Moss": "brown", "Marsh": "black", "Fenn": "light_gray", "Harrow": "gray", "Alder": "black", "Thatcher": "", "Town": "white", "": ""}  # neutral ones only
DARK = {"gray", "brown", "black"}  # white letters on these
RENAMED = {"Miners' Row": "West Road", "Mine Lane": "Miners' Rise", "Sanctuary Lane": "Thistle Way", "Merchant Street": "Carter Street", "Carter Street": "Merchants' Row",
           "Vineyard Street": "Manor Row", "Tanner Street": "Copperpot Lane", "Field Street": "Harvest Road", "Observatory Lane": "Furrow Road"}  # the first plan's names
SAME = None  # the words stay as they are
SIGNS = {  # where: (whose colour, the words)
    # the market
    (3367, 66, -4148): ("Appleby", ["Appleby's", "Orchard Cart", "Fruit & Greens"]), (3375, 67, -4148): ("Lindley", ["The Warm Loaf", "Oswin & Lindley"]),
    (3388, 67, -4148): ("Town", ["The Cleaver", "Hamo's Meats"]), (3397, 67, -4148): ("Barrow", ["The Barrow Churn", "Dairy & Eggs"]),
    (3367, 66, -4144): ("Marsh", ["The Silver Net", "Morcar & Marsh"]), (3375, 67, -4144): ("Wickham", ["Wickham Fleece", "Wool & Cloth"]),
    (3388, 67, -4144): ("Reed", ["Reed & Greenwood", "Good Timber"]), (3397, 67, -4144): ("Flint", ["Flint & Bertram", "Stone & Coal"]),
    (3395, 71, -4165): ("Town", ["Edmund's", "Market", "Storehouse"]),
    # workshops and stores
    (3343, 72, -4162): ("Town", ["Olsen's", "Sawmill", "& Joinery"]), (3378, 73, -4174): ("Town", ["Ashwalker's", "Great", "Forge"]), (3427, 71, -4190): ("Town", ["Nell's", "Weaving", "House"]),
    (3425, 68, -4141): ("Lindley", ["The Lindley", "Hearth", "Bakery"]), (3297, 76, -4106): ("Flint", ["Flint's", "Stone", "Store"]), (3321, 75, -4168): ("Greenwood", ["Greenwood", "Timber", "Store"]),
    (3377, 75, -4197): ("Town", ["Osric's", "Northwood", "Store"]), (3485, 72, -4172): ("Barley", ["The Barley", "Farm", "Store"]), (3509, 68, -4118): ("Barley", ["Tobin's", "Lakeside", "Barn"]),
    (3597, 76, -4207): ("Town", ["Clover's", "Eastfield", "Barn"]), (3466, 68, -4130): ("Moss", ["Moss &", "Saddle", "Tannery"]), (3527, 73, -4161): ("Moss", ["Ivy Moss", "Alchemist", "Potions", "& Salves"]),
    (3322, 72, -4084): ("Fenn", ["Harding", "Fenn", "Map Maker"]), (3331, 72, -4092): ("Fenn", ["The Long", "Road", "Map Maker"]), (3335, 73, -4154): ("Alder", ["The Alder", "Compass", "Map Maker"]),
    (3331, 70, -4114): ("Marsh", ["Marsh &", "Fenwick", "Fish &", "Tackle"]), (3354, 70, -4137): ("Thatcher", ["Thatcher", "& Stone", "Masons"]), (3345, 71, -4072): ("Harrow", ["Harrow &", "Hammer", "Masons"]),
    (3370, 71, -4121): ("Flint", ["Flint &", "Chisel", "Masons"]), (3394, 67, -4083): ("Town", ["Brask's", "Joiners", "& Masons"]), (3415, 67, -4094): ("Town", ["Hamo's", "Old Town", "Butcher"]),
    (3401, 69, -4044): ("Marsh", ["The Marsh", "Fishing Hut"]), (3407, 68, -4052): ("Marsh", ["The Marsh", "Fishing", "Dock"]),
    (3315, 70, -4114): ("Flint", ["The Flint", "Anvil", "Smithy"]),
    # the town's own
    (3403, 67, -4127): ("Town", SAME), (3320, 72, -4130): ("Town", SAME), (3471, 68, -4120): ("Town", SAME), (3468, 67, -4121): ("Town", SAME), (3474, 67, -4121): ("Town", SAME),
    (3410, 71, -4194): ("Town", SAME), (3531, 75, -4213): ("Town", SAME), (3583, 80, -4146): ("Town", SAME), (3587, 79, -4161): ("Town", SAME), (3607, 77, -4145): ("Town", SAME),
    # fields, pens and mines
    (3456, 71, -4197): ("Barrow", ["The Barrow", "Vineyard"]), (3451, 72, -4207): ("Lindley", ["Lindley's", "Kitchen", "Garden"]), (3471, 72, -4189): ("Alder", ["The Alder", "Tea & Coffee", "Terraces"]),
    (3453, 71, -4171): ("", ["Linnet's", "Hen Yard"]), (3485, 74, -4207): ("Barley", ["The Barley", "Golden", "Acre"]), (3532, 72, -4181): ("Barley", ["The Barley", "Golden", "Acre"]),
    (3532, 74, -4166): ("Barley", ["The Barley", "Golden", "Acre"]), (3528, 72, -4201): ("Barley", ["Barley's", "Brewing", "Field"]), (3523, 74, -4120): ("Barley", ["Tobin's", "Corn Field"]),
    (3596, 75, -4218): ("Barley", SAME), (3595, 74, -4191): ("Wickham", ["Wickham", "Blue Flax"]), (3631, 75, -4162): ("Barrow", ["Barrow's", "Eastfield", "Dairy"]),
    (3279, 83, -4087): ("Flint", ["Flint's", "Westridge", "Mines"]), (3349, 79, -4220): ("", ["Osric's", "Northwood", "Mines"]), (3552, 75, -4244): ("", ["Dunstan's", "Eastfield", "Mine"]),
    (3612, 75, -4233): ("", ["Helga's", "Deep Mine"]), (3512, 68, -4108): ("", ["Poppy's", "Lakeside", "Fold"]), (3576, 75, -4181): ("", ["Wynn's", "Corn Field"]), (3569, 75, -4172): ("", ["Wynn's", "Tea Garden"]),
    (3604, 75, -4172): ("", ["Clover's", "Long Field"]), (3604, 76, -4154): ("", ["Clover's", "Corn Field"]), (3631, 72, -4192): ("", ["Jory's", "High Fold"]), (3652, 74, -4194): ("", ["Barnaby's", "Potato Hill"]),
    **{at: ("", SAME) for at in ((3424, 68, -4069), (3486, 73, -4189), (3504, 73, -4215), (3526, 72, -4184), (3533, 74, -4123), (3529, 78, -4106), (3549, 75, -4234), (3575, 75, -4204), (3645, 72, -4187),
                                 (3306, 70, -4105), (3600, 72, -4180), (3388, 69, -4165), (3402, 68, -4152), (3437, 69, -4165), (3474, 67, -4142), (3528, 70, -4168), (3572, 73, -4180))},
}
SIDES = [(1, 0), (-1, 0), (0, 1), (0, -1)]
NOT_A_WALL = ("air", "stairs", "slab", "fence", "door", "shutter", "glass", "pane", "_wall", "leaves", "lantern", "torch", "sign", "chimney", "ladder", "bars", "vine", "carpet", "water", "pot", "box", "banner", "button", "path")
FLAT = lambda name: not any(t in name for t in NOT_A_WALL)
short = lambda name: name.split(":")[1]


def wide(text):
    font = ImageFont.truetype(str(TTF), 210)
    return font.getlength(text) * SIZE / 210


def words(line):
    return "'" + json.dumps({"text": line, "font": FONT} if line else {"text": ""}).replace("\\", "\\\\").replace("'", "\\'") + "'"


def canvas(kind, colour, props, front, back=None):
    """a setblock argument. kind: canvas_wall_sign, hanging_canvas_sign, wall_hanging_canvas_sign"""
    most = 88 if kind == "canvas_wall_sign" else 60

    def text(lines):
        lines = ([""] + lines if len(lines) < 4 else lines) + [""] * 3
        for l in lines[:4]:
            if wide(l) > most:
                print(f"too wide: {l!r} is {wide(l):.0f} of {most}")
        return f"{{color:\"{'white' if colour in DARK else 'black'}\",messages:[{','.join(words(l) for l in lines[:4])}]}}"
    state = ",".join(f"{k}={v}" for k, v in props.items())
    return f"farmersdelight:{colour + '_' if colour else ''}{kind}[{state}]{{is_waxed:1b,front_text:{text(front)},back_text:{text(back or front)}}}"


def lines_of(entity, side):
    out = []
    for m in entity.get(side, {}).get("messages", []):
        try:
            m = json.loads(m)
        except ValueError:
            pass
        out.append(m.get("text", "") if isinstance(m, dict) else str(m))
    while out and not out[0]:
        out.pop(0)
    while out and not out[-1]:
        out.pop()
    return out


def main():
    survey.WORLD = Path(sys.argv[1])
    world, plan, target = survey.World(), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    target.mkdir(parents=True, exist_ok=True)
    entities = {}
    for cx in range(3230 >> 4, (3670 >> 4) + 1):
        for cz in range(-4250 >> 4, (-4030 >> 4) + 1):
            for b in (world.chunk("region", cx, cz) or {}).get("block_entities", []):
                entities[b["x"], b["y"], b["z"]] = b
    put, cleared = {}, set()  # where: setblock argument
    look = lambda at: put[at].split("[")[0].split("{")[0].split(":")[1] if at in put else short(world.name(*at))

    # the signs that are there
    for at, e in entities.items():
        name, props = world.block(*at)
        if "sign" not in e["id"] or not any(t in name for t in ("spruce", "oak", "canvas")) or "sign_post" in name:
            continue
        front, back = lines_of(e, "front_text"), lines_of(e, "back_text")
        home = next((f for f in FAMILY if f and f in front), None) if "Home" in front or "Home of" in front else None
        if home:  # houses have only their number
            put[at] = "minecraft:air"
            continue
        elif at in SIGNS:
            whose, text = SIGNS[at]
        else:
            if "canvas" not in name and not any(tuple(p["at"]) == at for p in plan):
                print("left alone:", at, name, front)
            continue
        kind = "wall_hanging_canvas_sign" if "wall_hanging" in name else "hanging_canvas_sign" if "hanging" in name else "canvas_wall_sign"
        put[at] = canvas(kind, FAMILY[whose], {k: v for k, v in props.items() if k != "waterlogged"}, text or front, text or back or front)
    for at in SIGNS:
        if at not in put:
            print("no sign at", at)

    merge, boards = [], set()
    # street names: they hang from an arm of the lamp, or of the post
    for p in (p for p in plan if p["put"] == "supplementaries:sign_post"):
        x, y, z = p["at"]
        if short(world.name(x, y, z)) == "oak_fence":  # hangs already
            continue
        arrows = p["lamp"] and world.name(x, y + 1, z).endswith("sign_post")
        arm = y + (3 if arrows else 2) if p["lamp"] else y + 1
        free = [(i, k) for i, k in SIDES if look((x + i, arm, z + k)) == "air" and look((x + i, arm - 1, z + k)) == "air"]
        if len(free) < len(p["says"]):  # lanterns all round: the boards stay
            part = [f"{side}:{{TextHolder:{{message:[{words(RENAMED.get(n, n))}]}}}}" for side, n in zip(("SignUp", "SignDown"), p["says"])]
            merge.append(f"data merge block {x} {y} {z} {{{','.join(part)}}}")
            boards.add((x, y, z))
            continue
        put[x, y, z] = "minecraft:oak_fence"
        if not p["lamp"]:
            put[x, arm, z] = "minecraft:oak_fence"
        for name in p["says"]:
            name = RENAMED.get(name, name)
            from addresses import STREETS, nearest
            flat = nearest(STREETS[name], x, z)[3]
            free = [(i, k) for i, k in SIDES if look((x + i, arm, z + k)) == "air" and look((x + i, arm - 1, z + k)) == "air"]
            i, k = min(free, key=lambda s: (s[0] != 0) != flat)
            put[x + i, arm, z + k] = "minecraft:oak_fence"
            first, last = name.rsplit(" ", 1)
            put[x + i, arm - 1, z + k] = canvas("hanging_canvas_sign", "", {"attached": "true", "rotation": 0 if flat else 4}, [first, last])

    # the arrows to the landmarks keep their boards
    for at, e in entities.items():
        if e["id"].endswith("sign_post") and at not in put and at not in boards and FONT not in json.dumps([e.get(t) for t in ("SignUp", "SignDown")], default=str):
            part = []
            for side in ("SignUp", "SignDown"):
                if e.get(side, {}).get("Active"):
                    said = json.loads(e[side]["TextHolder"]["message"][0])
                    part.append(f"{side}:{{TextHolder:{{message:[{words(said['text'] if isinstance(said, dict) else said)}]}}}}")
            merge.append(f"data merge block {at[0]} {at[1]} {at[2]} {{{','.join(part)}}}")

    # the number posts of the first try make way for what was there before
    if len(sys.argv) > 4:
        posts = {at for at, e in entities.items() if short(world.name(*at)) == "sign_post" and lines_of({"t": {"messages": e.get("SignUp", {}).get("TextHolder", {}).get("message", [])}}, "t")[:1]
                 and "".join(lines_of({"t": {"messages": e["SignUp"]["TextHolder"]["message"]}}, "t")).isdigit()}
        for old in json.loads(Path(sys.argv[4]).read_text()):
            if "was" not in old:
                continue
            x, y, z = map(int, old["at"])
            under = short(world.name(x, y, z)) == "oak_fence" and any((x, y + up, z) in posts for up in (1, 2))
            if (x, y, z) in posts or under:
                name, props = old["was"] if "sign" not in old["was"][0] else ("minecraft:air", {})
                put[x, y, z] = name + ("[" + ",".join(f"{k}={v}" for k, v in props.items()) + "]" if props else "")
                cleared.add((x, y, z))
        print(len(posts - cleared), "number posts without a record")

    # house numbers, on the wall by the door
    for p in (p for p in plan if p.get("door")):
        x, y, z = p["door"]
        facing = p["put"].split("facing=")[1][:-1]
        i, k = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[facing]
        spots = [(x + i + s * abs(k), y + up, z + k + s * abs(i)) for up in (1, 2) for s in (1, -1, 2, -2)] + [(x + i, y + 2, z + k)]
        spot = next((c for c in spots if look(c) == "air" and FLAT(short(world.name(c[0] - i, c[1], c[2] - k)))), None)
        if not spot:
            print("no wall for", p["says"], p["door"], [(look(c), short(world.name(c[0] - i, c[1], c[2] - k))) for c in spots])
            continue
        a, b, c = spot
        # the arrow points away from the door (Dylan asked). Left is the reader's left, who looks against the facing
        left = (a - x) * -k + (c - z) * i > 0
        yaw = 90 - {"south": 0, "west": 90, "north": 180, "east": 270}[facing]
        if tuple(p["at"]) != spot and "canvas" in look(tuple(p["at"])):
            put[tuple(p["at"])] = "minecraft:air"
        put[spot] = (f"supplementaries:sign_post_wall[facing={facing}]{{Waxed:1b,SignUp:{{Active:1b,Left:{int(left)}b,Yaw:{yaw}.0f,WoodType:\"minecraft:spruce\","
                     f"TextHolder:{{color:\"black\",message:[{words(str(p['says'][0]))}]}}}}}}")

    undo = [{"at": at, "was": world.block(*at), "entity": entities.get(at)} for at in put] + [{"at": m.split()[3:6], "entity": entities[tuple(map(int, m.split()[3:6]))]} for m in merge]
    (target / "undo.json").write_text(json.dumps(undo, indent=1, default=lambda v: list(v) if not isinstance(v, bytes) else v.hex()))
    order = sorted(put, key=lambda at: ("sign" in put[at], at[1]))  # posts and arms first
    (target / "setblocks.txt").write_text("\n".join([f"setblock {x} {y} {z} {put[x, y, z]}" for x, y, z in order] + merge), encoding="utf-8")
    print(len(put), "blocks,", sum("canvas" in v for v in put.values()), "canvas signs,", sum("supplementaries" in v for v in put.values()), "numbers,", len(merge), "arrow posts")


if __name__ == "__main__":
    main()
