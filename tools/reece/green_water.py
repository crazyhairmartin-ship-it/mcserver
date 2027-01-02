"""Green water under Reece and nowhere else (Dylan, 2027-01-01: "is there any way to make the water green down here without effecting the whole town").
The colour of water belongs to the biome, and a biome can lie at one depth only: from y 44 to 55, where a tunnel is, and not above.

    python tools/reece/green_water.py PLAN.pkl BIOME [container]
"""
import pickle
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import build_sewer as B

put = pickle.load(open(sys.argv[1], "rb"))["put"]; biome = sys.argv[2]; box = (sys.argv + ["server-mc-1"])[3]
left = {(x >> 4, z >> 4) for (x, y, z), b in put.items() if y in (52, 53) and b.split("[")[0] in ("air", "water")}
lines = []
for cx, cz in sorted(left, key=lambda c: (c[1], c[0])):
    if (cx, cz) not in left: continue
    n = 0
    while (cx + n, cz) in left and n < 10: left.discard((cx + n, cz)); n += 1
    lines.append(f"fillbiome {cx * 16} 44 {cz * 16} {(cx + n) * 16 - 1} 55 {cz * 16 + 15} {biome}")
out = B.rcon(box, lines); print(len(lines), "commands"); print("\n".join(sorted({l for l in out.splitlines() if l.strip()})[:6]))
