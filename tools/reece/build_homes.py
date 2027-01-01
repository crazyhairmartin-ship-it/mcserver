"""Builds homes on the running server, from what settle.py works out. Only with nobody on, or with those
who said they don't mind (--with=Name,Name), and never while a player stands in the house.

    python tools/reece/build_homes.py <server folder> name [name ..]          shows what it would do
    python tools/reece/build_homes.py <server folder> name [name ..] --go     does it, reads the world again and compares
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import settle  # noqa: E402
import survey  # noqa: E402


def rcon(lines):
    """one answer a command"""
    out = subprocess.run(["docker", "exec", "-i", "server-mc-1", "rcon-cli"], input="\n".join(lines) + "\n", capture_output=True, text=True, encoding="utf-8").stdout
    return out


def saved(server):
    rcon(["save-all flush"])
    time.sleep(3)
    survey.WORLD = server / "data" / "world"
    return survey.World()


def main():
    server, names, go = Path(sys.argv[1]), [a for a in sys.argv[2:] if not a.startswith("--")], "--go" in sys.argv
    fine = [n for a in sys.argv if a.startswith("--with=") for n in a[7:].split(",")]
    for name in names:
        plan = settle.Plan(saved(server), name)
        steps = plan.steps()
        print(name, len(steps), "changes", plan.warn, "trees that go:", plan.felled)
        if plan.warn or not go:
            continue
        on = set(rcon(["list"]).replace("\x1b[0m", "").split("online:")[1].replace(",", " ").split()) - {">"}
        if on - set(fine):
            raise SystemExit(f"someone is on: {on}")
        undo = server.parent / "backups" / f"home-{name}-before.json"
        if not undo.exists():
            undo.write_text(json.dumps([[*p, plan.was(*p)] for p in plan.put]), encoding="utf-8")
        x1, z1 = min(x for x, _ in plan.new | plan.old), min(z for _, z in plan.new | plan.old)
        x2, z2 = max(x for x, _ in plan.new | plan.old), max(z for _, z in plan.new | plan.old)
        box = f"x={x1},y={plan.y},z={z1},dx={x2 - x1},dy={plan.h + 4},dz={z2 - z1}"
        if "passed" in rcon([f"execute if entity @a[x={x1 - 3},y={plan.y - 3},z={z1 - 3},dx={x2 - x1 + 6},dy={plan.h + 8},dz={z2 - z1 + 6}]"]):
            raise SystemExit("a player stands in it")
        a, c = plan.cell(*(settle.PLOTS[name].get("start") or [(4, 12)])[0])
        sx, sz = plan.x + a, plan.z + c
        if abs(plan.surface(sx, sz) - plan.y) > 2:  # a roof: the nearest spot outside that is level with the house
            sx, sz = min(((x, z) for x in range(x1 - 8, x2 + 9) for z in range(z1 - 8, z2 + 9) if (x, z) not in plan.new | plan.old and abs(plan.surface(x, z) - plan.y) <= 1), key=lambda q: abs(q[0] - sx) + abs(q[1] - sz))
        for cx in range(x1 >> 4, (x2 >> 4) + 1):
            for cz in range(z1 >> 4, (z2 >> 4) + 1):
                if "passed" not in rcon([f"execute if loaded {cx * 16 + 8} 70 {cz * 16 + 8}"]):
                    raise SystemExit(f"chunk {cx} {cz} isn't loaded")
        print("  in the way, moved to the street:", rcon([f"execute as @e[type=!item,type=!item_frame,type=!painting,type=!glow_item_frame,type=!workers:homearea,{box}] run tp @s {sx} {plan.surface(sx, sz) + 1} {sz}"]).strip()[:300])
        rcon(["gamerule doTileDrops false"])
        lines = [f"setblock {x} {y} {z} {s}" for (x, y, z), s in steps]
        out = rcon(lines)
        rcon(["gamerule doTileDrops true"])
        bad = [t for t in out.replace("\x1b[0m", "").splitlines() if t.strip() and "Changed the block" not in t]
        print("  answers that aren't 'changed':", len(bad), sorted(set(t[:140] for t in bad))[:6])
        world = saved(server)
        wrong = []
        for (x, y, z), s in plan.put.items():
            want, have = s.split("{")[0].split("[")[0], world.name(x, y, z)
            if want != have:
                wrong.append(((x, y, z), want, have))
        print("  not as drawn:", len(wrong), wrong[:12])
        print("  things left lying about:", rcon([f"kill @e[type=item,{box}]"]).strip()[:120])


if __name__ == "__main__":
    main()
