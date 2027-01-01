"""python tools/statues/preview.py OUT.png [figure,figure] [pose,pose] [degrees]: a picture of the statues, drawn from the models as the game reads them"""
import sys
from PIL import Image, ImageDraw
from make_statues import FIGURES, POSES, build
from rig import corners, spin

LIT = {"north": .95, "south": .95, "east": .75, "west": .75, "up": 1.1, "down": .5}


def draw(model, pictures, yaw, k=7, size=(240, 290)):
    im = Image.new("RGB", size, (120, 160, 110)); d = ImageDraw.Draw(im); todo = []
    for e in model["elements"]:
        r = e.get("rotation")
        for side, f in e["faces"].items():
            pic = pictures[model["textures"]["skin"].split("/")[-1] if f["texture"] == "#skin" else "things"]
            u0, v0, u1, v1 = f["uv"]; c = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]; t = [c[(i + f.get("rotation", 0) // 90) % 4] for i in range(4)]
            at = corners(side, e["from"], e["to"])
            if r: at = [tuple(a + b for a, b in zip(spin([p[i] - r["origin"][i] for i in range(3)], r["axis"], r["angle"]), r["origin"])) for p in at]
            at = [spin(spin((p[0] - 8, p[1] - 12, p[2] - 8), "y", yaw), "x", -12) for p in at]
            s = pic.width / 16; mix = lambda q, a, b: [(q[0][i] * (1 - a) + q[3][i] * a) * (1 - b) + (q[1][i] * (1 - a) + q[2][i] * a) * b for i in range(len(q[0]))]
            n = max(1, round(max(abs(t[3][0] - t[0][0]), abs(t[3][1] - t[0][1])) * s)); m = max(1, round(max(abs(t[1][0] - t[0][0]), abs(t[1][1] - t[0][1])) * s))
            for i in range(n):
                for j in range(m):
                    u, v = mix(t, (i + .5) / n, (j + .5) / m); col = pic.getpixel((min(int(u * s), pic.width - 1), min(int(v * s), pic.height - 1)))
                    if col[3] < 128: continue
                    q = [mix(at, a / n, b / m) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                    if (q[1][0] - q[0][0]) * (q[3][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[3][0] - q[0][0]) <= 0: continue
                    todo.append((sum(p[2] for p in q) / 4, [(size[0] / 2 - p[0] * k, size[1] * .55 - p[1] * k) for p in q], tuple(min(255, int(x * LIT[side])) for x in col[:3])))
    for _, p, c in sorted(todo, key=lambda t: -t[0]): d.polygon(p, fill=c)
    return im


if __name__ == "__main__":
    models, pictures = build()
    who = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else [f[0] for f in FIGURES]
    how = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else [p[0] for p in POSES]
    wide = 9 if len(who) == 1 or len(how) == 1 else len(how); every = [(w, h) for w in who for h in how]
    sheet = Image.new("RGB", (240 * min(wide, len(every)), 290 * -(-len(every) // wide)))
    for i, (w, h) in enumerate(every):
        im = draw(models[w, h], pictures, float(sys.argv[4]) if len(sys.argv) > 4 else -28); ImageDraw.Draw(im).text((6, 4), f"{w} {h}", fill=(20, 30, 20)); sheet.paste(im, (i % wide * 240, i // wide * 290))
    sheet.save(sys.argv[1])
