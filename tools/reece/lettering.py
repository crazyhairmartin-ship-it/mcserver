"""Letters the signs of Reece: each as large as its board allows, in one of four pixel fonts.

    python tools/reece/lettering.py <world> <plan.json of addresses.py> <out folder>

Run it after signs.py. Reads the words off the saved world and writes merges.txt (commands), undo.json, and the fonts that are used
(kubejs/assets/fotf/font/s/<face>_<height>_<shift>.json; both players have to restart the game for new ones). Changes no world itself.
Street names are in VT323, everything else keeps to one of the others: a family to one, the town to Jacquard. A sign's rows are
fixed in the game (9 or 10 apart), so a font of its own size also moves its row to where the line belongs.
All four fonts are under the SIL Open Font Licence, next to them.
Dylan, 2026-12-31: "can we increase font size on signs?", "i want to add 4, 7, and 8 [...] with 7 for street names and the others
mixed in", "i also want to add back street names on [house] signs".
"""
import itertools, json, shutil, sys
from pathlib import Path
from PIL import ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import survey
from addresses import STREETS
from signs import FAMILY, RENAMED, SIGNS, lines_of, short

FOLDER = Path(__file__).resolve().parents[2] / "kubejs/assets/fotf/font"
FACES = {  # file, units: ascent, descent, height of a capital, one pixel
    "jacquard": ("jacquard12.ttf", 960, 300, 720, 60), "pixelify": ("pixelify.ttf", 920, 280, 643, 71.43), "vt323": ("vt323.ttf", 800, 200, 560, 80), "silkscreen": ("silkscreen.ttf", 1030, 250, 625, 125)}
UPM = {"jacquard": 1260, "pixelify": 1000, "vt323": 1000, "silkscreen": 1000}
STREET = "vt323"
FAMILY_FACE = {"Town": "jacquard", "Barrow": "jacquard", "Greenwood": "jacquard", "Alder": "jacquard", "Thatcher": "jacquard", "Flint": "silkscreen", "Moss": "silkscreen", "Fenn": "silkscreen", "Appleby": "silkscreen",
               "Barley": "pixelify", "Lindley": "pixelify", "Wickham": "pixelify", "Reed": "pixelify", "Marsh": "pixelify", "Harrow": "silkscreen"}
MIXED = ["pixelify", "silkscreen", "jacquard"]
BOARDS = {  # width and height for the words, rows: how many, how far apart, the first one; tallest capitals (measured in a test client)
    "wall": (85, 37, 4, 10, -20, 13), "hanging": (58, 37, 4, 9, -18, 13), "post": (84, 24, 1, 0, -4, 17)}
used = {}


def wide(face, text):
    return ImageFont.truetype(str(FOLDER / FACES[face][0]), UPM[face]).getlength(text)


def lay(text, kind, face):
    """[(row, words, font id)] for these words"""
    width, height, rows, apart, first, tallest = BOARDS[kind]
    name, ascent, descent, capital, pixel = FACES[face]
    phrases, best = [part.split() for part in text.split(" / ")], None
    breaks = [[[" ".join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (len(words),))] for n in range(len(words)) for cuts in itertools.combinations(range(1, len(words)), n)] for words in phrases]
    for lines in sorted((sum(way, []) for way in itertools.product(*breaks)), key=len):
        n = len(lines)
        if n > rows or any(l in ("&", "The") or l.endswith(" &") for l in lines):
            continue
        tall = min(tallest, width / max(wide(face, l) for l in lines) * capital, height / (1 + 1.45 * (n - 1) + 0.25))
        tall = int(tall) if tall >= 7 else int(tall * 2) / 2
        if best is None or tall > best[0] + 0.4 * (n - len(best[1])):  # fewer lines if it hardly matters
            best = (tall, lines)
    tall, lines = best
    n, out = len(lines), []
    size = tall * (ascent + descent) / capital
    pitch = min(tall * 1.55, (height - tall * 1.25) / max(1, n - 1))
    for i, line in enumerate(lines):
        row = (rows - n) // 2 + i
        middle = (i - (n - 1) / 2) * pitch
        shift = round(middle + tall / 2 - (first + row * apart) + 3 - ascent * size / (ascent + descent)) / 2  # the game moves it by twice as much
        font = f"s/{face}_{tall:g}_{shift:g}".replace(".", "h").replace("-", "m")
        used[font] = {"providers": [{"type": "ttf", "file": f"fotf:{name}", "size": round(size, 3), "oversample": round(3 / (pixel * size / (ascent + descent)), 4), "shift": [0.0, shift], "skip": ""},
                                    {"type": "reference", "id": "minecraft:default"}]}
        out.append((row, line, "fotf:" + font))
    return out


def snbt(text, font=None):
    return "'" + json.dumps({"text": text, "font": font} if font else {"text": ""}).replace("\\", "\\\\").replace("'", "\\'") + "'"


def messages(text, kind, face):
    rows = {row: snbt(line, font) for row, line, font in lay(text, kind, face)} if text else {}
    return "[" + ",".join(rows.get(i, snbt("")) for i in range(BOARDS[kind][2])) + "]"


def face_of(text, at):
    if text in STREETS:
        return STREET
    if at in SIGNS:
        return FAMILY_FACE.get(SIGNS[at][0]) or MIXED[sum(map(ord, text)) % 3]
    return MIXED[sum(map(ord, text)) % 3]


def main():
    survey.WORLD = Path(sys.argv[1])
    world, plan, target = survey.World(), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    target.mkdir(parents=True, exist_ok=True)
    doors = [(p["door"], p["says"]) for p in plan if p.get("door")]
    merges, undo, count = [], [], {}
    for cx in range(3230 >> 4, (3670 >> 4) + 1):
        for cz in range(-4250 >> 4, (-4030 >> 4) + 1):
            for e in (world.chunk("region", cx, cz) or {}).get("block_entities", []):
                at = (e["x"], e["y"], e["z"])
                name = short(world.name(*at))
                part = []
                if "canvas_" in name and "sign" in name:
                    kind = "hanging" if "hanging" in name else "wall"
                    for side in ("front_text", "back_text"):
                        text = " ".join(lines_of(e, side))
                        if kind == "wall" and at in SIGNS and SIGNS[at][1]:
                            text = " / ".join(SIGNS[at][1])  # stalls: the name, then the wares
                        part.append(f"{side}:{{messages:{messages(text, kind, face_of(text, at))}}}")
                elif name == "sign_post_wall":
                    kind = "house"
                    door, (number, street) = min(doors, key=lambda d: sum(abs(a - b) for a, b in zip(d[0], at)))
                    street, up = RENAMED.get(street, street), e["SignUp"]
                    i, k = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[world.block(*at)[1]["facing"]]
                    left = int((at[0] - door[0]) * -k + (at[2] - door[2]) * i > 0)  # away from the door, as in signs.py
                    face = MIXED[sorted(STREETS).index(street) % 2]  # Jacquard's numbers are hard to read
                    part = [f"SignUp:{{Left:{left}b,TextHolder:{{color:\"white\",message:{messages(str(number), 'post', face)}}}}}",
                            f"SignDown:{{Active:1b,Left:{left}b,Yaw:{float(up['Yaw'])}f,WoodType:\"{up['WoodType']}\",TextHolder:{{color:\"white\",message:{messages(street, 'post', STREET)}}}}}"]
                elif name == "sign_post":
                    kind = "arrow"
                    for side in ("SignUp", "SignDown"):
                        if e.get(side, {}).get("Active"):
                            text = " ".join(lines_of({"t": {"messages": e[side]["TextHolder"]["message"]}}, "t"))
                            part.append(f"{side}:{{TextHolder:{{color:\"white\",message:{messages(text, 'post', STREET if text in STREETS else MIXED[sum(map(ord, text)) % 2])}}}}}")
                if part:
                    count[kind] = count.get(kind, 0) + 1
                    merges.append(f"data merge block {at[0]} {at[1]} {at[2]} {{{','.join(part)}}}")
                    undo.append({"at": at, "entity": e})
    shutil.rmtree(FOLDER / "s", ignore_errors=True)
    (FOLDER / "s").mkdir()
    for font, what in used.items():
        (FOLDER / f"{font}.json").write_text(json.dumps(what, indent=1) + "\n", newline="\n")
    (target / "merges.txt").write_text("\n".join(merges) + "\n", encoding="utf-8")
    (target / "undo.json").write_text(json.dumps(undo, default=lambda v: list(v) if not isinstance(v, bytes) else v.hex()))
    print(count, len(used), "fonts, longest command", max(map(len, merges)))


if __name__ == "__main__":
    main()
