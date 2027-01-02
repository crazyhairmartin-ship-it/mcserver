"""Draws a face and a dyed robe for everybody in Reece, and writes the rules that give each their own by name.

    python tools/skins/villagers.py <minecraft client jar> <recruits jar> <guard villagers jar> [preview.png]

Entity Texture Features (already in the pack) picks a texture by the villager's name: assets/<mod>/optifine/random/entity/...
Everything is painted over the game's own villager texture: skin tone, eyes, hair or a head cloth, a beard, and the plains robe
in a natural dye. Whoever isn't listed looks as before. Names come from the roster, reece_families.js, reece_beggars.js and CAST.
Dylan, 2026-12-31: "i also want to add more variety to the skins of the villagers of reece".
Kin look alike: children, brothers and sisters get skin, hair and eyes from their family in reece_families.js (family()).
The guards and the lookouts have the same kind of faces ("can we add the new skins to guards") over one and the same uniform.
"""
import io, json, random, re, shutil, sys, zipfile
from pathlib import Path
from PIL import Image

PACK = Path(__file__).resolve().parents[2]
ASSETS = PACK / "kubejs/assets"
# The Villager Variety pack has files of the same names and is loaded above KubeJS, so what it would hide is a pack of its own,
# last in config/paxi/resourcepack_load_order.json.
OURS = PACK / "config/paxi/resourcepacks/reece-villagers"
FIRST = 101  # its textures have the low numbers
OTHERS = """# everybody else: the faces of Villager Variety, by where they live
textures.{0}=2 3
biomes.{0}=taiga snowy_taiga snowy_plains ice_spikes frozen_river snowy_beach grove snowy_slopes jagged_peaks frozen_peaks frozen_ocean deep_frozen_ocean cold_ocean deep_cold_ocean
textures.{1}=4-7
biomes.{1}=desert savanna savanna_plateau windswept_savanna badlands wooded_badlands eroded_badlands jungle sparse_jungle bamboo_jungle
textures.{2}=1 3 4
"""
SKIN = {(190, 136, 108), (179, 123, 98), (183, 130, 114), (144, 94, 67), (117, 71, 47), (119, 66, 53)}
TONES = {"fair": (228, 182, 154), "light": (212, 162, 132), "ruddy": (206, 146, 120), "warm": (188, 136, 106), "tan": (166, 114, 82), "brown": (130, 86, 60), "dark": (98, 64, 46)}
HAIR = {"black": (38, 32, 32), "dark": (62, 42, 30), "brown": (96, 64, 40), "chestnut": (122, 70, 40), "red": (160, 78, 36), "straw": (190, 150, 84), "fair": (214, 184, 122), "grey": (142, 138, 134), "white": (216, 212, 204)}
NEAR = {"black": ["black", "dark"], "dark": ["dark", "black", "brown"], "brown": ["brown", "dark", "chestnut"], "chestnut": ["chestnut", "brown", "red"], "red": ["red", "chestnut", "straw"],
        "straw": ["straw", "fair", "brown"], "fair": ["fair", "straw"]}
EYES = [(74, 48, 28), (62, 104, 150), (96, 114, 124), (56, 112, 58), (112, 84, 36), (52, 40, 34)]
CLOTH = [(214, 204, 184), (150, 66, 52), (88, 106, 74), (78, 96, 122), (176, 138, 70), (120, 84, 100)]
DYES = {"russet": (132, 74, 48), "moss": (86, 98, 56), "slate": (82, 96, 112), "ochre": (164, 122, 56), "wine": (108, 46, 52), "linen": (176, 160, 130), "woad": (62, 82, 122), "walnut": (84, 62, 46), "heather": (112, 88, 112), "pine": (52, 80, 68), "ash": (112, 110, 106)}
RAGS = {"rags1": (112, 98, 78), "rags2": (94, 92, 84)}

WOMEN = set("""Agnes Cecily Eloise Gytha Ivy Aldith Mabel Ottilie Quenna Sunniva Una Winifred Ysolt Tansy Wren Hazel Posy Edlin Tilda Brunna Helga Birgit Marjory Clover Wynn
Berta Dagmar Freya Hilda Johanna Lisbeth Norna Petronel Rosamund Theda Verena Walburga Brunhild Elke Gerda Imke
Linnet Poppy Isemay Hawise Pernel Elswyth Isolde Nesta Sorrel Maud Maren Rue Edda Odile Vesna Juniper Dagna Nell Bess Ilse Marta Fern Orla""".split())
CHILDREN = set("Tansy Wren Hazel Robin Tam Bryn Edlin Posy Colm".split())
OLD = set("Harding Maren Edda Tobiah Orrin Osric Wilf Rue Ottilie Corby".split())
CAST = {"Elder Maren": "librarian", "Bounty Master Corvin Ash": "weaponsmith", "Mother Rue": "cleric", "Sister Wren": "cleric", "Old Edda": "nitwit", "Bram the Baker": "farmer",
        "Master Joiner Odile Brask": "mason", "Olsen the Carpenter": "mason", "Vesna Ashwalker": "armorer", "Postmistress Juniper Quill": "cartographer", "Guildmaster Dagna Holt": "toolsmith",
        "Pip": "librarian", "Archmage Orrin Vael": "librarian", "Miller Hesk": "farmer", "Gil the Ferryman": "fisherman", "Commodore Marlow Halloway": "fisherman", "Nell the Weaver": "shepherd",
        "Bess Copperpot": "butcher", "Ilse Varr": "cartographer", "Marta Furrow": "farmer", "Keeper Fern Thistlewood": "shepherd", "Huntmistress Orla Vance": "fletcher", "Old Tobiah": "fletcher"}
TITLES = {"Elder", "Bounty", "Master", "Mother", "Sister", "Old", "Joiner", "Postmistress", "Guildmaster", "Archmage", "Miller", "Commodore", "Keeper", "Huntmistress"}
MEN_HAIR = ["short", "short", "tousled", "tousled", "swept", "long", "parted", "bald"]
WOMEN_HAIR = ["long", "parted", "braid", "bun", "kerchief", "kerchief", "coif", "braid"]
BEARDS = ["full", "full", "short", "moustache", "stubble", None, None]
FRINGE = {"short": [2, 1, 1, 1, 1, 1, 1, 2], "tousled": [5, 3, 2, 3, 2, 2, 3, 4], "swept": [4, 3, 3, 2, 2, 1, 1, 3], "long": [9, 3, 2, 1, 1, 2, 3, 9], "parted": [6, 4, 2, 1, 1, 2, 4, 6],
          "braid": [10, 2, 2, 1, 1, 2, 2, 10], "bun": [3, 2, 1, 1, 1, 1, 2, 3], "bald": [0] * 8}
SIDES = {"short": 5, "tousled": 6, "swept": 5, "long": 10, "parted": 8, "braid": 10, "bun": 6, "bald": 7}


def shade(colour, by):
    return tuple(max(0, min(255, round(c * by))) for c in colour) + (255,)


def born(full, first, rng, guard=False):
    """what this person looks like with no kin to take after; the hair is the one of their youth"""
    woman, child, old = first in WOMEN, first in CHILDREN, first in OLD
    tone = TONES[rng.choice(["fair", "light", "light", "ruddy", "warm", "warm", "tan", "brown", "dark"])]
    young = ["black", "dark"] if sum(tone) < 300 else ["black", "dark", "brown", "brown", "chestnut", "red", "straw", "fair"]
    grey = rng.choice(["grey", "white"]) if old else None
    hair = random.Random("youth " + full).choice(young) if old else rng.choice(young)
    style = rng.choice(["long", "braid", "parted"] if child and woman else ["tousled", "short", "swept"] if child else ["braid", "bun", "parted", "long"] if woman and guard else WOMEN_HAIR if woman else MEN_HAIR)
    beard = None if woman or child else rng.choice(["full", "full", "short"] if old or style == "bald" else BEARDS)
    return {"tone": tone, "hair": hair, "grey": grey, "style": style, "beard": beard, "eye": rng.choice(EYES)}


def family(source, looks):
    """gives everybody who has parents, or an elder brother or sister, their looks; the first of a family keep their own"""
    names = lambda line, key: re.findall(r"'(\w+)'", (re.search(key + r": (\[[^\]]*\]|'\w+')", line) or ["", ""])[1])
    parents, eldest = {}, {}
    for line in re.search(r"const REECE_HOUSEHOLDS = \[(.*?)\n\]", source, re.S)[1].splitlines():
        for child in names(line, "children") + names(line, "grown"):
            parents[child] = names(line, "couple") + names(line, "parent")
        brood = names(line, "siblings")
        eldest.update({one: brood[0] for one in brood[1:]})
    for one, other, kin in re.findall(r"\['(\w+)', '(\w+)', '(\w+)'\]", re.search(r"const REECE_TIES = \[(.*?)\n\]", source, re.S)[1]):
        if kin == "elder":
            parents.setdefault(other, [one])
        elif kin == "siblings":
            eldest.setdefault(other, one)
    done = set()

    def settle(name):
        if name in done:
            return
        done.add(name)
        me, rng = looks[name], random.Random("kin " + name)
        near = lambda tone: tuple(round(c * rng.uniform(0.97, 1.03)) for c in tone)
        if name in parents:
            old = parents[name]
            for one in old:
                settle(one)
            share = random.Random("brood " + " ".join(old)).uniform(0.35, 0.65)  # the same for all their children
            first, last = looks[old[0]], looks[old[-1]]
            me["tone"] = near([a * share + b * (1 - share) for a, b in zip(first["tone"], last["tone"])])
            me["eye"] = rng.choice([first["eye"], last["eye"]])
            hairs = sorted((first["hair"], last["hair"]), key=lambda h: sum(HAIR[h]))
            me["hair"] = hairs[0] if sum(me["tone"]) < 330 else rng.choice(hairs)
        elif name in eldest:
            settle(eldest[name])
            like = looks[eldest[name]]
            me["tone"], me["eye"] = near(like["tone"]), like["eye"]
            me["hair"] = like["hair"] if sum(me["tone"]) < 330 else rng.choice([like["hair"]] + NEAR[like["hair"]])

    for name in list(parents) + list(eldest):
        settle(name)
    return parents, eldest


def face(base, first, look, rng):
    """the villager texture with this person's head painted on"""
    im = base.copy()
    px = im.load()
    woman, child = first in WOMEN, first in CHILDREN
    tone, colour, style, beard, eye = look["tone"], HAIR[look["grey"] or look["hair"]], look["style"], look["beard"], look["eye"]
    for y in range(64):
        for x in range(64):
            c = px[x, y]
            if c[3] and c[:3] in SKIN:
                px[x, y] = tuple(min(255, round(c[i] * tone[i] / (190, 136, 108)[i])) for i in range(3)) + (255,)
    front = lambda x, y: (8 + x, 8 + y)
    hair = lambda: shade(colour, rng.choice([0.86, 0.94, 1, 1, 1.08]))
    px[front(2, 6)] = px[front(5, 6)] = eye + (255,)
    for x in range(1, 7):
        px[front(x, 5)] = shade(tone, 0.97) if x in (3, 4) or woman and x in (2, 5) and rng.random() < 0.35 else shade(colour, 0.8)
    if woman or child:  # a softer mouth
        for x in (2, 5):
            px[front(x, 8)] = shade(tone, 0.93)
    cloth = rng.choice(CLOTH) if style == "kerchief" else CLOTH[0]
    if style in ("kerchief", "coif"):
        weave = lambda: shade(cloth, rng.choice([0.9, 0.96, 1, 1.03]))
        for y in range(8):
            for x in range(8):
                px[8 + x, y] = weave()
        for x in range(8):
            for y in range(10):
                px[24 + x, 8 + y] = weave()
                edge = 10 if style == "coif" else 9
                px[x, 8 + y] = weave() if y < edge - max(0, x - 4) else px[x, 8 + y]
                px[16 + x, 8 + y] = weave() if y < edge - max(0, 3 - x) else px[16 + x, 8 + y]
            px[front(x, 0)], px[front(x, 1)] = weave(), shade(cloth, 0.8)
        px[front(0, 2)] = px[front(7, 2)] = shade(cloth, 0.86)
        for x in range(1, 7):  # what shows of the hair
            px[front(x, 2)] = hair()
        px[front(1, 3)] = px[front(6, 3)] = hair()
    else:
        for x in range(8):
            for y in range(FRINGE[style][x]):
                px[front(x, y)] = hair()
            low = SIDES[style]
            for y in range(3 if style == "bald" else 0, 10):
                if y < low + (1 if x > 5 else 0) and not (style in ("long", "braid") and x == 7 and y > 8):
                    px[x, 8 + y] = hair()
                if y < low + (1 if x < 2 else 0):
                    px[16 + x, 8 + y] = hair()
                if y < min(10, low + 2):
                    px[24 + x, 8 + y] = hair()
            if style != "bald":
                for y in range(8):
                    px[8 + x, y] = shade(colour, 0.82) if style in ("parted", "long", "braid") and x in (3, 4) and rng.random() < 0.7 else hair()
        if style == "braid":  # a plait round the head
            for x in range(8):
                for face_x in (x, 8 + x, 16 + x, 24 + x):
                    px[face_x, 9] = shade(colour, 1.22 if x % 2 else 0.78)
    if beard:
        thin = beard == "stubble"
        spots = [(x, 7) for x in range(1, 7)] if beard == "moustache" else [(x, y) for x in range(8) for y in ((9,) if beard == "short" else (7, 8, 9)) if not (y == 8 and 2 <= x <= 5)]
        if beard == "short":
            spots += [(0, 8), (7, 8), (2, 7), (3, 7), (4, 7), (5, 7)]
        if beard == "full":
            spots += [(0, 6), (7, 6)]
        for spot in spots:
            c = hair()
            here = px[front(*spot)]
            px[front(*spot)] = tuple(round(here[i] * 0.68 + c[i] * 0.32) for i in range(3)) + (255,) if thin else c
        if beard in ("full", "short"):
            for x in range(4 if beard == "full" else 2):
                for y in range(5 + x if beard == "full" else 7 + x, 10):
                    px[7 - x, 8 + y] = hair()
                    px[16 + x, 8 + y] = hair()
    return im


def guard_face(ground, villager):
    """a guard's texture with the head and nose of a painted villager: both heads are 8 by 10 by 8"""
    im, head = ground.copy(), villager.crop((0, 0, 32, 18))
    px, skin = im.load(), villager.getpixel((10, 13))
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and r >= 150 and r - b > 50:  # neck and hands
                px[x, y] = tuple(min(255, round(c * t / o)) for c, t, o in zip((r, g, b), skin, (190, 136, 108))) + (a,)
    im.paste(head.crop((24, 0, 32, 6)), (54, 0))
    head.paste((0, 0, 0, 0), (24, 0, 32, 8))
    im.paste(head, (49, 99))
    return im


def blackguard(im, ground, left):
    """the guards of the sewer: the uniform gone black, and a patch over one eye, its string round the head (the head's sheet begins at 49, 99)"""
    px, plain = im.load(), ground.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and not (49 <= x < 81 and 99 <= y < 117) and not (54 <= x < 62 and y < 6) and not (plain[x, y][0] >= 150 and plain[x, y][0] - plain[x, y][2] > 50):
                by = (r + g + b) / 3
                px[x, y] = (round(14 + by * .16), round(13 + by * .15), round(16 + by * .17), a)
    front = lambda x, y: (57 + x, 107 + y)
    black, edge = (18, 15, 17, 255), (38, 32, 34, 255)
    near, far = (5, 6) if left else (2, 1)  # beside the nose, and out towards the ear; the eyes are in the seventh row
    for x in (near, far):
        for y in (5, 6, 7):
            px[front(x, y)] = edge if y == 5 else black
    px[front(7 if left else 0, 6)] = edge
    for x, y in ((4, 4), (3, 3), (2, 3), (1, 2), (0, 2)) if left else ((3, 4), (4, 3), (5, 3), (6, 2), (7, 2)): px[front(x, y)] = black
    px[front(7 if left else 0, 5)] = black
    for x in range(8):  # the string round the head: one side, the other, the back
        px[49 + x, 107 + (2 if left else 3 + x // 4)] = black
        px[65 + x, 107 + (4 - x // 4 if left else 2)] = black
        px[73 + x, 107 + (3 if left and x < 4 or not left and x > 3 else 2)] = black
    return im


def dyed(robe, colour):
    im = robe.copy()
    px = im.load()
    lights = sorted(sum(px[x, y][:3]) / 3 for y in range(im.height) for x in range(im.width) if px[x, y][3])
    middle = lights[len(lights) // 2]
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                by = (r + g + b) / 3 / middle
                px[x, y] = tuple(max(0, min(255, round(c * by))) for c in colour) + (a,)
    return im


def rules(path, texture, chosen):
    """texture: file name without .png; chosen: [(number, [names])]"""
    path.mkdir(parents=True, exist_ok=True)
    lines = ["# written by tools/skins/villagers.py"]
    for n, (number, names) in enumerate(chosen, 1):
        lines += [f"textures.{n}={number}", f"names.{n}=regex:({'|'.join(names)})"]
    end = OTHERS.format(n + 1, n + 2, n + 3) if texture == "villager" else ""
    (path / f"{texture}.properties").write_text("\n".join(lines) + "\n" + end, encoding="utf8", newline="\n")


def main():
    client, recruits, guards = (zipfile.ZipFile(jar) for jar in sys.argv[1:4])
    load = lambda z, name: Image.open(io.BytesIO(z.read(name))).convert("RGBA")
    entity = "assets/minecraft/textures/entity/villager/"
    base, robe = load(client, entity + "villager.png"), load(client, entity + "type/plains.png")
    worker, tunic = load(recruits, "assets/recruits/textures/entity/villager/villager_1.png"), load(recruits, "assets/recruits/textures/entity/villager/biome/villager_plains.png")

    roster = json.loads((PACK / "kubejs/data/fotf/reece/roster.json").read_text(encoding="utf8"))
    source = lambda f: (PACK / "kubejs/server_scripts" / f).read_text(encoding="utf8")
    children = re.findall(r"name: '(\w+)', home:", source("reece_days.js"))
    beggars = re.findall(r"'(\w+)'", re.search(r"const REECE_BEGGARS = (.*)", source("reece_beggars.js"))[1])
    town = [(f, f + "( .*)?", f, "nitwit") for f in roster["resident_names"] + children[:5] + beggars] + [(n, n, next(w for w in n.split() if w not in TITLES), job) for n, job in CAST.items()]
    town += [(f, f + "( .*)?", f, "nitwit") for f in children[5:]]  # last, or everybody after them would change clothes
    crew = [(w["name"], w["name"], w["name"].split()[-1], "") for w in roster["workers"]]

    watch = [g["name"] for g in roster["guards"]] + re.findall(r"name: '(Guard \w+)'", source("reece_lookouts.js"))
    below = ["Blackguard " + p[0] for p in json.loads((PACK / "kubejs/data/fotf/reece/sewer.json").read_text(encoding="utf8"))["patrols"]]
    watch += below

    dice = {full: random.Random("reece " + full) for full in [p[0] for p in town + crew] + watch}
    looks = {full: born(full, first, dice[full]) for full, _, first, _ in town + crew}
    parents, eldest = family(source("reece_families.js"), {first: looks[full] for full, _, first, _ in town + crew if full not in CAST})

    sheet = []
    for mod, folder, name, robe_folder, robe_name, ground, cloth, people in (
            ("minecraft", "optifine/random/entity/villager", "villager", "optifine/random/entity/villager/type", "plains", base, robe, town),
            ("recruits", "optifine/random/entity/villager", "villager_1", "optifine/random/entity/villager/biome", "villager_plains", worker, tunic, crew)):
        shutil.rmtree(ASSETS / mod / folder, ignore_errors=True)
        out, robes = (OURS / "assets" if mod == "minecraft" else ASSETS) / mod / folder, ASSETS / mod / robe_folder
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        robes.mkdir(parents=True)
        dot = "." if name[-1].isdigit() else ""  # villager_1.2.png, not villager_12.png
        colours = {**DYES, **(RAGS if mod == "minecraft" else {})}
        wears = {c: [] for c in colours}
        for c, number in zip(colours, range(2, 99)):
            dyed(cloth, colours[c]).save(robes / f"{robe_name}{number}.png", optimize=True)
        faces, bag = [], []
        for number, (full, pattern, first, job) in enumerate(people, FIRST if mod == "minecraft" else 2):
            rng = dice[full]
            im = face(ground, first, looks[full], rng)
            im.save(out / f"{name}{dot}{number}.png", optimize=True)
            faces.append((number, [pattern]))
            if not bag:
                bag = rng.sample(list(DYES), len(DYES))
            wear = f"rags{beggars.index(first) + 1}" if first in beggars else bag.pop()
            wears[wear].append(pattern)
            sheet.append((full, im, dyed(cloth, colours[wear]), job))
        rules(out, name, faces)
        rules(robes, robe_name, [(n, wears[c]) for n, c in enumerate(colours, 2) if wears[c]])
        if mod == "minecraft":  # their model bends its legs on a chair (villager3.jem); 2 is the one-eyed smith of Villager Variety
            (OURS / "assets/minecraft/optifine/cem/villager.properties").write_text(
                f"# written by tools/skins/villagers.py\nmodels.1=3\nnames.1=regex:({'|'.join(p[1] for p in people)})\nmodels.2=2\nprofessions.2=weaponsmith\n", encoding="utf8", newline="\n")
        print(mod, len(people), "people")

    ground = load(guards, "assets/guardvillagers/textures/entity/guard/guard.png")
    out = ASSETS / "guardvillagers/optifine/random/entity/guard"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for number, full in enumerate(watch, 2):
        first = full.split()[-1]
        head = face(base, first, born(full, first, dice[full], True), dice[full])
        im = guard_face(ground, head)
        if full in below: im = blackguard(im, ground, below.index(full) % 2 == 0)
        im.save(out / f"guard{number}.png", optimize=True)
        sheet.append((full, head, None, ""))
    rules(out, "guard", [(n, [full]) for n, full in enumerate(watch, 2)])
    print("guards", len(watch))

    if len(sys.argv) > 4:
        from PIL import ImageDraw
        wide, cell = 14, 92
        page = Image.new("RGBA", (wide * cell, (len(sheet) + wide - 1) // wide * 190), (96, 128, 96, 255))
        draw = ImageDraw.Draw(page)
        house = lambda n: eldest.get(n) or (parents[n][0] if n in parents else n)
        root = lambda n: n if house(n) == n else root(house(n))
        spouse = {p[1]: p[0] for p in parents.values() if len(p) > 1}
        clan = lambda n: root(spouse.get(root(n), root(n)))
        named = [(full if full in CAST or full in watch else full.split()[-1]) for full, *_ in sheet]
        kin = set(parents) | set(eldest) | set(eldest.values()) | {p for two in parents.values() for p in two}
        sheet = [row for _, row in sorted(zip(named, sheet), key=lambda t: (t[0] not in kin, clan(t[0]) if t[0] in kin else ""))]
        for i, (full, im, cloth, job) in enumerate(sheet):
            whole = Image.alpha_composite(im, cloth) if cloth else im
            if job:
                whole = Image.alpha_composite(whole, load(client, entity + f"profession/{job}.png"))
            view = Image.new("RGBA", (16, 32))
            view.paste(whole.crop((8, 8, 16, 18)), (4, 0))
            if job:
                view.alpha_composite(whole.crop((40, 8, 48, 18)), (4, 0))
                view.alpha_composite(whole.crop((22, 26, 30, 38)), (4, 10)), view.alpha_composite(whole.crop((6, 44, 14, 64)), (4, 10))
            else:
                view.alpha_composite(whole.crop((20, 20, 28, 32)), (4, 10))
            view.paste(whole.crop((26, 2, 28, 6)), (7, 7))
            view = view.resize((80, 160), 0)
            page.paste(view, (i % wide * cell + 4, i // wide * 190 + 4), view)
            draw.text((i % wide * cell + 2, i // wide * 190 + 166), full[-14:], fill="white")
        page.save(sys.argv[4])


main()
