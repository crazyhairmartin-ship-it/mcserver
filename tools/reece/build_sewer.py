"""Digs what sewer.py worked out into the running server. Only with nobody on.

    python tools/reece/build_sewer.py PLAN.pkl GRID.pkl UNDO.json.gz [container]   writes down what was there (from the grid), and builds
    python tools/reece/build_sewer.py --undo UNDO.json.gz [container]        puts everything back

Solid parts first, then room, then water, then what hangs or stands on something."""
import gzip
import json
import pickle
import re
import subprocess
import sys

LATE = re.compile(r"torch|lantern|ladder|vine|lichen|carpet|mushroom|sign|sconce|trapdoor|candle|potted|skull|rope|chain|cobweb|egg|mug|goblet|jar|awning|fern|sleeping_bag|trophy|flower|comforts|barrel|rack|spawner|redstone_wire")


def rcon(box, lines):
    """without a line in the operators' chat for each command (kubejs/server_scripts/quiet_building.js)"""
    lines = ["gamerule sendCommandFeedback false", *lines, "kubejs custom_command feedback_on"]
    return subprocess.run(["docker", "exec", "-i", box, "rcon-cli"], input="\n".join(lines) + "\n", capture_output=True, text=True, encoding="utf-8").stdout


def runs(cells):
    """{(x, y, z): state} -> fill commands, each a row along x"""
    out, left = [], dict(cells)
    for x, y, z in sorted(cells, key=lambda p: (p[1], p[2], p[0])):
        if (x, y, z) not in left: continue
        b, e = left.pop((x, y, z)), x
        while left.get((e + 1, y, z)) == b: e += 1; left.pop((e, y, z))
        out.append(f"fill {x} {y} {z} {e} {y} {z} {b}" if e > x else f"setblock {x} {y} {z} {b}")
    return out


def lay(box, put, nbt):
    kind = lambda b: 2 if b.startswith("water") or "water" == b.split("[")[0] else 1 if b.split("[")[0] in ("air", "minecraft:air", "minecraft:cave_air") else 3 if LATE.search(b) else 0
    for step in range(4):
        cells = {p: b for p, b in put.items() if kind(b) == step and p not in nbt}
        lines = runs(cells)
        if step == 3: lines += [f"setblock {x} {y} {z} {put[x, y, z]}{n}" for (x, y, z), n in nbt.items()]
        print("step", step, len(lines), "commands", flush=True)
        for i in range(0, len(lines), 400):
            bad = [l for l in rcon(box, lines[i:i + 400]).splitlines() if re.search(r"Unknown|Invalid|Incorrect|Expected|not loaded|error|does not", l)]
            if bad: print("   ", bad[:4])


def main():
    if sys.argv[1] == "--undo":
        was = json.load(gzip.open(sys.argv[2], "rt")); box = (sys.argv + ["server-mc-1"])[3]
        return lay(box, {(x, y, z): b for x, y, z, b in was}, {})
    plan = pickle.load(open(sys.argv[1], "rb")); box = (sys.argv + ["server-mc-1"])[4] if len(sys.argv) > 4 else "server-mc-1"
    who = rcon(box, ["list"])
    if " 0 of" not in who: raise SystemExit("somebody is on: " + who)
    X0, Y0, Z0, G, N = pickle.load(open(sys.argv[2], "rb"))
    try:
        with gzip.open(sys.argv[3], "xt") as f: json.dump([[x, y, z, N[G[y - Y0, z - Z0, x - X0]]] for x, y, z in plan["put"]], f)
    except FileExistsError: print("the undo file is there already: left as it is")
    lay(box, plan["put"], plan["nbt"])


if __name__ == "__main__": main()
