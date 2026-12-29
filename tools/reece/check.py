"""Checks for the Reece workforce, run against the throwaway test server (never live).

    python -I tools/reece/check.py <subcommand>

Exit code 0 means every check passed. See README.md for how to start the test server.
"""
import json
import math
import re
import subprocess
import sys
import time
import tomllib
import uuid
from collections import Counter
from pathlib import Path

CONTAINER = "fotf-updtest"
DATA = Path(__file__).resolve().parents[3] / "server-updtest" / "data"
LOG = DATA / "logs" / "latest.log"
SERVERCONFIG = DATA / "world" / "serverconfig"
PACK = Path(__file__).resolve().parents[2]
ROSTER = PACK / "kubejs" / "data" / "fotf" / "reece" / "roster.json"
QUEST_GIVERS = PACK / "kubejs" / "server_scripts" / "quest_givers.generated.js"

# How many of each worker the town has. A lumberjack is optional (at most one).
CREW = {"farmer": 2, "fisherman": 1, "animal_farmer": 1, "cook": 1, "merchant": 1, "storekeeper": 1}

ANSI = re.compile(r"\x1b\[[0-9;]*m")

RECRUITS_CONFIG = {
    # Recruits has no siege switch: a siege needs a claim, so turning claiming off is what turns sieges off.
    "AllowClaiming": False,
    "ShouldRecruitPatrolsSpawn": False,
    "ShouldPillagerPatrolsSpawn": False,
    "ShouldPillagersRaidNaturally": False,
    "PillagerSpawn": False,
    "OverrideIronGolemSpawn": False,
    "NobleVillagerSpawns": True,
    "NobleVillagerNeedsVillagers": True,
    "RecruitsPayment": True,
    "RecruitCurrency": "minecraft:emerald",
    # Soldier hire costs stay at the mod defaults.
    "RecruitCost": 4,
    "BowmanCost": 6,
    "CrossbowmanCost": 8,
    "ShieldmanCost": 10,
    "NomadCost": 19,
    "HorsemanCost": 20,
}

# Workers hire costs stay at the mod defaults (the values the mod actually writes; see WorkersServerConfig).
# Allay replacement is off: it changes vanilla mobs, which the design never asked for.
WORKERS_CONFIG = {
    "WorkersReplaceAllay": False,
    "FarmerCost": 10,
    "LumberjackCost": 12,
    "MinerCost": 16,
    "BuilderCost": 20,
    "MerchantCost": 30,
    "CourierCost": 20,
    "CookCost": 25,
    "CraftsmanCost": 30,
    "StorekeeperCost": 20,
    "FishermanCost": 10,
    "AnimalFarmerCost": 20,
}


HOME_SIZE = [3, 4, 3]


class CheckError(Exception):
    pass


def rcon(cmd: str) -> str:
    """Run a command on the test server and return its output without color codes."""
    result = subprocess.run(
        ["docker", "exec", CONTAINER, "rcon-cli", cmd],
        capture_output=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if result.returncode != 0:
        raise CheckError(f"rcon {cmd!r} failed: {result.stderr.strip() or result.stdout.strip()}")
    return ANSI.sub("", result.stdout).strip()


def count(selector: str) -> int:
    """Number of entities matching a selector, from `execute if entity`."""
    out = rcon(f"execute if entity {selector}")
    match = re.search(r"Test passed, count: (\d+)", out)
    if match:
        return int(match.group(1))
    if "Test failed" in out:
        return 0
    raise CheckError(f"unexpected result for selector {selector!r}: {out}")


def log_lines(path: Path = LOG) -> list[str]:
    if not path.is_file():
        raise CheckError(f"no log at {path}")
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def mark() -> str:
    """Print a unique marker into the server log, for log_since()."""
    marker = f"reece-check-{uuid.uuid4().hex}"
    rcon(f"say {marker}")
    return marker


def log_since(marker: str) -> list[str]:
    """latest.log lines after the last line containing marker."""
    for _ in range(20):
        lines = log_lines()
        for i in range(len(lines) - 1, -1, -1):
            if marker in lines[i]:
                return lines[i + 1:]
        time.sleep(0.5)
    raise CheckError(f"marker {marker} never reached the log")


class Report:
    def __init__(self):
        self.failed = 0

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else ""))


def check_config(report: Report, filename: str, expected: dict) -> None:
    path = SERVERCONFIG / filename
    if not path.is_file():
        report.check(filename, False, f"missing from {SERVERCONFIG}")
        return
    values = {}

    def flatten(table):
        for key, value in table.items():
            if isinstance(value, dict):
                flatten(value)
            else:
                values[key] = value

    flatten(tomllib.loads(path.read_text(encoding="utf-8")))
    wrong = [f"{k}={values.get(k, '<unset>')!r} (want {v!r})" for k, v in expected.items()
             if values.get(k) != v or type(values.get(k)) is not type(v)]
    report.check(filename, not wrong, ", ".join(wrong) or f"{len(expected)} values as required")


def mean_tps() -> float:
    out = rcon("forge tps")
    match = re.search(r"Overall\s*:.*?Mean TPS:\s*([\d.]+)", out)
    if not match:
        raise CheckError(f"no overall TPS in: {out}")
    return float(match.group(1))


def boot(report: Report) -> None:
    lines = log_lines()
    report.check("server finished starting", any("Done (" in line for line in lines))

    mixins = [line for line in lines if "Mixin apply failed" in line]
    report.check("no 'Mixin apply failed' lines", not mixins, "; ".join(mixins[:3]))

    slots = [m.group(1) for line in lines if (m := re.search(r"Loaded (\d+) curio slots", line))]
    report.check("curio slots loaded", bool(slots), f"{slots[-1]} slots" if slots else "no line in log")

    # Read from debug.log: `forge mods` is too long for RCON and comes back cut off.
    debug = log_lines(LOG.with_name("debug.log"))
    for mod in ("recruits", "workers"):
        found = [m.group(1) for line in debug
                 if (m := re.search(rf"Found valid mod file .* with \{{{mod}\}} mods - versions \{{([^}}]*)\}}", line))]
        report.check(f"mod '{mod}' is in the mod list", bool(found), found[-1] if found else "not in debug.log")

    # TPS can dip for a while right after startup, so give it two minutes to settle.
    deadline = time.monotonic() + 120
    while (tps := mean_tps()) < 19.95 and time.monotonic() < deadline:
        time.sleep(10)
    report.check("overall mean TPS is 20", tps >= 19.95, f"{tps}")

    check_config(report, "recruits-server.toml", RECRUITS_CONFIG)
    check_config(report, "workers-server.toml", WORKERS_CONFIG)


def quest_boxes() -> list[dict]:
    """The protected boxes the game enforces (global.QUEST_AREAS in the generated quest script), overworld only."""
    text = QUEST_GIVERS.read_text(encoding="utf-8")
    start = text.index("[", text.index("global.QUEST_AREAS ="))
    boxes, _ = json.JSONDecoder().raw_decode(text, start)
    return [box for box in boxes if box["dimension"] == "minecraft:overworld"]


def area_box(kind: str, pos: list[int], size: list[int]) -> tuple[tuple, tuple]:
    """Inclusive (min, max) blocks of a work area summoned at feet position pos, facing south.

    Mirrors Workers' AbstractWorkAreaEntity.createArea: the box starts at the block under the entity (a home area
    starts at the entity's own block) and reaches `size` = [width west, height up, depth south].
    """
    (x, y, z), (width, height, depth) = pos, size
    if kind != "workers:homearea":
        y -= 1
    return (x - width + 1, y, z), (x, y + height, z + depth - 1)


def boxes_hit(box: tuple[tuple, tuple], protected: list[dict]) -> list[str]:
    low, high = box
    return [p["id"] for p in protected if all(low[i] <= p["max"][i] and high[i] >= p["min"][i] for i in range(3))]


# The box the quest generator puts around each character (tools/quests/make_quests.py: AREA_SIDE, BELOW, ABOVE).
NPC_SIDE, NPC_BELOW, NPC_ABOVE = 12, 6, 16


def npc_boxes(positions: dict) -> list[dict]:
    """Boxes around the quest characters where they really stood at survey time (roster "fq_npc_positions")."""
    return [{"id": name, "min": [x - NPC_SIDE, y - NPC_BELOW, z - NPC_SIDE],
             "max": [x + NPC_SIDE, y + NPC_ABOVE, z + NPC_SIDE]} for name, (x, y, z) in positions.items()]


def command_box(command: str) -> tuple[tuple, tuple]:
    """Inclusive (min, max) blocks a build command touches: fill, setblock or summon."""
    words = command.split()
    if words[0] == "fill":
        a, b = words[1:4], words[4:7]
    elif words[0] == "setblock":
        a = b = words[1:4]
    elif words[0] == "summon":
        a = b = words[2:5]
    else:
        raise CheckError(f"unknown build command: {command}")
    a, b = [math.floor(float(v)) for v in a], [math.floor(float(v)) for v in b]
    return tuple(map(min, a, b)), tuple(map(max, a, b))


def worker_areas(worker: dict) -> list[dict]:
    return [worker["area"], *worker.get("extra_areas", [])]


def roster(report: Report) -> None:
    if not ROSTER.is_file():
        report.check("roster exists", False, f"no {ROSTER}")
        return
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    report.check("roster parses", True)
    protected = quest_boxes()
    report.check("protected boxes loaded", bool(protected), f"{len(protected)} boxes")

    professions = Counter(w["entity"].removeprefix("workers:") for w in data["workers"])
    wrong = [f"{p}={professions[p]} (want {n})" for p, n in CREW.items() if professions[p] != n]
    extra = sorted(set(professions) - set(CREW) - {"lumberjack"})
    wrong += [f"unexpected {p}" for p in extra]
    if professions["lumberjack"] > 1:
        wrong.append("more than one lumberjack")
    report.check("crew has the required professions", not wrong, ", ".join(wrong) or f"{sum(professions.values())} workers")
    ids = [w["id"] for w in data["workers"]]
    report.check("worker ids are unique", len(ids) == len(set(ids)))

    areas = {w["id"] + (f" extra {n}" if n else ""): (a["type"], area_box(a["type"], a["pos"], a["size"]))
             for w in data["workers"] for n, a in enumerate(worker_areas(w))}
    homes = {f"home of {w['id']}": ("workers:homearea", area_box("workers:homearea", w["home"], HOME_SIZE))
             for w in data["workers"]}
    bad = {name: hits for name, (kind, box) in areas.items()
           if kind != "workers:croparea" and (hits := boxes_hit(box, protected))}
    report.check("work areas stay out of protected boxes (crop farms may overlap)", not bad, str(bad or ""))
    bad = {name: hits for name, (_, box) in homes.items() if (hits := boxes_hit(box, protected))}
    report.check("no home is inside a protected box", not bad, str(bad or ""))
    containers = data["containers"]
    bad = {str(c): hits for c in containers if (hits := boxes_hit((c, c), protected))}
    report.check("no town container is inside a protected box", bool(containers) and not bad,
                 str(bad or f"{len(containers)} containers"))

    # npc_positions.json (behind the generated boxes) can be out of date, so also check where they really stand.
    real = npc_boxes(data["fq_npc_positions"])
    report.check("surveyed quest character positions loaded", bool(real), f"{len(real)} characters")
    volumes = {name: box for name, (kind, box) in {**areas, **homes}.items() if kind != "workers:croparea"}
    volumes |= {f"container {c}": (c, c) for c in containers}
    volumes |= {f"build '{s['name']}' #{n}": command_box(command)
                for s in data["build"] for n, command in enumerate(s["commands"])}
    bad = {}
    for name, box in volumes.items():
        if hits := boxes_hit(box, real):
            bad.setdefault(name.split(" #")[0], set()).update(hits)
    report.check("nothing but crop farms is near a quest character's real position", not bad,
                 "; ".join(f"{name}: {','.join(sorted(hits))}" for name, hits in bad.items()))

    # The mod refuses overlapping areas when a player places them, so the roster must not overlap either.
    # The storekeeper's area is the town storage itself, so it appears once.
    boxes = [(name, box) for name, (_, box) in {**areas, **homes}.items()]
    overlaps = [f"{a} / {b}" for i, (a, first) in enumerate(boxes) for b, second in boxes[i + 1:]
                if boxes_hit(first, [{"id": b, "min": second[0], "max": second[1]}])]
    report.check("areas and homes don't overlap", not overlaps, ", ".join(overlaps))


# Later tasks add their subcommands here: name -> function(report).
COMMANDS = {
    "boot": boot,
    "roster": roster,
}


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) != 1 or argv[0] not in COMMANDS:
        print(f"usage: check.py {{{'|'.join(COMMANDS)}}}")
        return 2
    report = Report()
    try:
        COMMANDS[argv[0]](report)
    except (CheckError, subprocess.TimeoutExpired, tomllib.TOMLDecodeError, json.JSONDecodeError) as error:
        report.check(argv[0], False, str(error))
    except KeyError as error:
        report.check(argv[0], False, f"missing key {error}")
    print(f"{argv[0]}: " + (f"{report.failed} check(s) FAILED" if report.failed else "all checks passed"))
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
