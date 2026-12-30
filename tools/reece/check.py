"""Checks for the Reece workforce, run against the throwaway test server (never live).

    python -I tools/reece/check.py <subcommand>

Exit code 0 means every check passed. See README.md for how to start the test server.
"""
import gzip
import json
import math
import re
import subprocess
import sys
import time
import tomllib
import uuid
from collections import Counter
from contextlib import contextmanager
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


# Homes are the village's own houses and the new buildings stand among them, so those only keep this many blocks
# clear of a character; work areas and stores stay out of the whole box.
NPC_ROOM = 2


def npc_room(positions: dict) -> list[dict]:
    return [{"id": name, "min": [x - NPC_ROOM, y - 1, z - NPC_ROOM], "max": [x + NPC_ROOM, y + 3, z + NPC_ROOM]}
            for name, (x, y, z) in positions.items()]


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
    containers = data["containers"]
    bad = {str(c): hits for c in containers if (hits := boxes_hit((c, c), protected))}
    report.check("no town container is inside a protected box", bool(containers) and not bad,
                 str(bad or f"{len(containers)} containers"))

    # npc_positions.json (behind the generated boxes) can be out of date, so also check where they really stand.
    real = npc_boxes(data["fq_npc_positions"])
    report.check("surveyed quest character positions loaded", bool(real), f"{len(real)} characters")
    def near(volumes: dict, boxes: list[dict]) -> str:
        bad = {}
        for name, box in volumes.items():
            if hits := boxes_hit(box, boxes):
                bad.setdefault(name.split(" #")[0], set()).update(hits)
        return "; ".join(f"{name}: {','.join(sorted(hits))}" for name, hits in bad.items())

    volumes = {name: box for name, (kind, box) in areas.items() if kind != "workers:croparea"}
    volumes |= {f"container {c}": (c, c) for c in containers}
    bad = near(volumes, real)
    report.check("no work area or store but crop farms is near a quest character's real position", not bad, bad)
    volumes = {name: box for name, (_, box) in homes.items()}
    volumes |= {f"build '{s['name']}' #{n}": command_box(command)
                for s in data["build"] for n, command in enumerate(s["commands"])}
    bad = near(volumes, npc_room(data["fq_npc_positions"]))
    report.check(f"homes and buildings leave quest characters {NPC_ROOM} blocks of room", not bad, bad)

    # The mod refuses overlapping areas when a player places them, so the roster must not overlap either.
    # The storekeeper's area is the town storage itself, so it appears once.
    boxes = [(name, box) for name, (_, box) in {**areas, **homes}.items()]
    overlaps = [f"{a} / {b}" for i, (a, first) in enumerate(boxes) for b, second in boxes[i + 1:]
                if boxes_hit(first, [{"id": b, "min": second[0], "max": second[1]}])]
    report.check("areas and homes don't overlap", not overlaps, ", ".join(overlaps))


def uuid_ints(text: str) -> str:
    """A UUID as `data get` prints it: [I; a, b, c, d] (signed 32-bit)."""
    raw = uuid.UUID(text).bytes
    return "[I; " + ", ".join(str(int.from_bytes(raw[i:i + 4], "big", signed=True)) for i in range(0, 16, 4)) + "]"


def data_get(target: str, path: str) -> str:
    out = rcon(f"data get {target} {path}")
    return out.split(": ", 1)[1] if ": " in out else out


def run_reece(sub: str) -> str:
    """Run /reece <sub> and, for setup and teardown, wait for its log line saying it finished."""
    marker = mark()
    out = rcon(f"reece {sub}")
    if "Unknown or incomplete command" in out or "Incorrect argument" in out:
        raise CheckError(f"/reece {sub}: {out}")
    if sub != "status":
        deadline = time.monotonic() + 90
        while not any(f"[reece] {sub} done" in line for line in log_since(marker)):
            failed = [line for line in log_since(marker) if "reece" in line and "ERROR" in line]
            if failed or time.monotonic() > deadline:
                raise CheckError(f"/reece {sub} never finished: {failed[:2] or out}")
            time.sleep(2)
    return out


def area_entities(data: dict) -> list[tuple[str, str, list[int]]]:
    """(label, entity type, summon position) of every work area and home."""
    areas = [(w["id"], a["type"], a["pos"]) for w in data["workers"] for a in worker_areas(w)]
    return areas + [("home of " + w["id"], "workers:homearea", w["home"]) for w in data["workers"]]


def at(pos: list[int], distance: float) -> str:
    return f"x={pos[0] + 0.5},y={pos[1]},z={pos[2] + 0.5},distance=..{distance}"


def census(data: dict) -> dict:
    counts = {"workers": count("@e[tag=reece_worker]"),
              "nobles": count(f"@e[type=recruits:villager_noble,{at(data['noble']['pos'], 2)}]"),
              "villagers": count("@e[type=minecraft:villager,tag=!reece_hireling]")}
    for label, kind, pos in area_entities(data):
        counts[f"{label} {kind} {pos}"] = count(f"@e[type={kind},{at(pos, 0.6)}]")
    return counts


def supply_count() -> int:
    """Entries in reece_setup.js's REECE_SUPPLIES; setup logs one `seed` line for each."""
    text = (PACK / "kubejs" / "server_scripts" / "reece_setup.js").read_text(encoding="utf-8")
    start = text.index("global.REECE_SUPPLIES = [")
    return text[start:text.index("global.REECE_ROSTER =", start)].count("['minecraft:")


def seed_lines(marker: str) -> int:
    return sum(bool(re.search(r"\[reece\] seed \d+ ", line)) for line in log_since(marker))


def setup(report: Report) -> None:
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    workers = data["workers"]
    start = mark()
    villagers = count("@e[type=minecraft:villager,tag=!reece_hireling]")
    run_reece("setup")
    time.sleep(3)
    first = census(data)

    report.check("one worker per roster entry", first["workers"] == len(workers), f"{first['workers']}/{len(workers)}")
    owner = uuid_ints(data["owner"])
    for worker in workers:
        target = f"entity @e[tag=reece.{worker['id']},limit=1]"
        got = data_get(target, "OwnerUUID")
        report.check(f"{worker['id']} is owned by the Reece owner", got == owner, got)
        for key in ("homeAreaUUID", "UpkeepUUID"):
            got = data_get(target, key)
            report.check(f"{worker['id']} has {key}", got.startswith("[I;"), got)
    for worker in workers:
        # A hold position saved before the worker was placed is 0,0,0, and they set off walking to it.
        target = f"entity @e[tag=reece.{worker['id']},limit=1]"
        hold, x = data_get(target, "ShouldHoldPos"), data_get(target, "HoldPosX")
        report.check(f"{worker['id']} is not ordered to hold the world origin",
                     hold != "1b" and x != "0.0d", f"ShouldHoldPos={hold} HoldPosX={x}")
    report.check("exactly one noble", first["nobles"] == 1, str(first["nobles"]))
    wrong = {k: n for k, n in first.items() if k not in ("workers", "nobles", "villagers") and n != 1}
    report.check("every work area and home exists at its pos", not wrong, str(wrong or len(area_entities(data))))
    unnamed = count("@e[tag=reece_area]") - count("@e[tag=reece_area,nbt={CustomName:'{\"text\":\"\"}'}]")
    report.check("every area has a name (its menu crashes the client otherwise)", unnamed == 0, f"{unnamed} without")
    report.check("setup did not add or remove villagers", first["villagers"] == villagers,
                 f"{villagers} -> {first['villagers']}")

    trades = data_get("entity @e[tag=reece.merchant,limit=1]", "Trades")
    report.check("merchant has the roster trades", trades.count("tradeItem:") == len(data["trades"]),
                 f"{trades.count('tradeItem:')}/{len(data['trades'])}")

    first_seeds = seed_lines(start)
    again = mark()
    run_reece("setup")
    time.sleep(3)
    second = census(data)
    second_seeds = seed_lines(again)
    report.check("running setup again changes no counts", first == second,
                 str({k: (first[k], second[k]) for k in first if first[k] != second[k]}))
    supplies = supply_count()
    report.check("the first run seeds every supply, or none if the world was seeded before",
                 first_seeds in (0, supplies), f"{first_seeds} seed lines, {supplies} supplies")
    report.check("the second run seeds nothing", second_seeds == 0, f"{second_seeds} seed lines")
    status = run_reece("status")
    # Empty buckets stay in storage until a milk sale; the tools may already be in the workers' hands.
    report.check("supplies were seeded", bool(re.search(r"storage: .*bucket", status)))
    present = [w["id"] for w in workers if re.search(rf"{w['id']}: present", status)]
    report.check("status lists every worker as present", len(present) == len(workers), status)
    errors = [line for line in log_since(start) if "reece_setup" in line and ("ERROR" in line or "Error" in line)]
    report.check("no script errors", not errors, "; ".join(errors[:3]))


GUARD = "guardvillagers:guard"
DAY_SECONDS = 1200


def guards(report: Report) -> None:
    """One in-game day (20 minutes) with Guard Villagers among the workers."""
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    ids = [w["id"] for w in data["workers"]]
    spots = [data["centre"], data["noble"]["pos"], data["workers"][-1]["home"]]
    for x, y, z in spots:
        rcon(f"summon {GUARD} {x} {y} {z + 4} {{Tags:[\"reece_testguard\"],PersistenceRequired:1b}}")
    start = mark()
    try:
        report.check("guards are near", count("@e[tag=reece_testguard]") == len(spots))
        deadline = time.monotonic() + DAY_SECONDS
        while time.monotonic() < deadline:
            time.sleep(60)
        hurt = [line.split("[reece] ", 1)[1] for line in log_since(start) if "[reece] hurt " in line]
        report.check("no guard attacked a worker", not [h for h in hurt if "guardvillagers" in h], str(hurt[:5]))
        for wid in ids:
            target = f"@e[tag=reece.{wid},limit=1]"
            if not count(target):
                report.check(f"{wid} is at full health", False, "not found")
                continue
            health = float(data_get(f"entity {target}", "Health").rstrip("f"))
            out = rcon(f"attribute {target} minecraft:generic.max_health get")
            top = float(out.rsplit(" ", 1)[1])
            report.check(f"{wid} is at full health", health >= top - 0.01, f"{health}/{top}" + (f" hurt: {hurt}" if health < top else ""))
    finally:
        rcon("kill @e[tag=reece_testguard]")


def teardown(report: Report) -> None:
    """Teardown removes what setup added and keeps builds and chest contents; setup afterwards restores it."""
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    run_reece("setup")
    chests = {tuple(c): data_get("block {} {} {}".format(*c), "Items") for c in data["containers"]}
    wait_checks(1)
    report.check("there are hirelings to remove", count("@e[tag=reece_hireling]") > 0)
    run_reece("teardown")
    time.sleep(3)
    after = census(data)
    left = {k: n for k, n in after.items() if k != "villagers" and n}
    left.update({"hirelings": n} if (n := count("@e[tag=reece_hireling]")) else {})
    report.check("teardown removes workers, areas and noble", not left and not count("@e[tag=reece_worker]"), str(left))
    out = rcon("forceload query")
    report.check("teardown removes the force-load", "No force loaded chunks" in out, out)
    missing = [s["name"] for s in data["build"]
               if "Test passed" not in rcon("execute if block {} {} {} {}".format(*s["check"]))]
    # Unloaded blocks can't be tested, so load the town for the look and let go again.
    if missing:
        low, high = data["forceload"]
        rcon(f"forceload add {low[0]} {low[1]} {high[0]} {high[1]}")
        time.sleep(3)
        missing = [s["name"] for s in data["build"]
                   if "Test passed" not in rcon("execute if block {} {} {} {}".format(*s["check"]))]
    report.check("builds are still there", not missing, ", ".join(missing))
    stacks = lambda text: len(re.findall(r"\bCount: ", text))
    lost = []
    for c, before in chests.items():
        now = data_get("block {} {} {}".format(*c), "Items")
        if stacks(now) < stacks(before):
            lost.append(f"{c}: {stacks(before)} -> {stacks(now)}")
    report.check("chests keep their contents", not lost, "; ".join(lost))
    run_reece("setup")
    time.sleep(3)
    report.check("setup restores the crew", count("@e[tag=reece_worker]") == len(data["workers"]))


LOCK_MESSAGE = "Reece's stores. Buy from the merchant."


def block_is(pos: list[int], block: str) -> bool:
    return "Test passed" in rcon("execute if block {} {} {} {}".format(*pos, block))


def lockcheck(pos: list[int], dimension: str = "minecraft:overworld") -> str:
    """global.REECE_LOCKED for a block, asked through /reece lockcheck."""
    out = rcon("execute in {} run reece lockcheck {} {} {}".format(dimension, *pos))
    match = re.search(r"lockcheck: (locked|open)", out)
    if not match:
        raise CheckError(f"lockcheck {pos}: {out}")
    return match.group(1)


def lockprobe(pos: list[int], player: str, mode: str = "survival") -> str:
    """Fire the real right-click and break events at a block as a stand-in player with that UUID.

    Nothing is broken and no menu stays open. open=menu means the lock opened the container itself.
    """
    out = rcon("reece lockprobe {} {} {} {} {}".format(*pos, player, mode))
    match = re.search(r"lockprobe: (open=\w+ break=\w+)", out)
    if not match:
        raise CheckError(f"lockprobe {pos}: {out}")
    return match.group(1)


BLOCKED, ALLOWED = "open=blocked break=blocked", "open=allowed break=allowed"
# Workers stops a survival op's click, so the lock opens the menu for them instead.
OP_SURVIVAL = "open=menu break=allowed"


FACES = {"below": (0, -1, 0), "above": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
         "west": (-1, 0, 0), "east": (1, 0, 0)}


def step(pos: list[int], face: str, distance: int = 1) -> list[int]:
    return [p + distance * d for p, d in zip(pos, FACES[face])]


def has_block_entity(pos: list[int]) -> bool:
    return not rcon("data get block {} {} {}".format(*pos)).startswith("The target block is not")


@contextmanager
def cleared(report: Report, pos: list[int]):
    """Empty a block for the length of the test: saved 40 blocks up with `clone`, then put back."""
    if block_is(pos, "air"):
        yield
        return
    spare = [pos[0], pos[1] + 40, pos[2]]
    if has_block_entity(pos) or not block_is(spare, "air"):
        raise CheckError(f"can't borrow the block at {pos}")
    saved = rcon("clone {0} {1} {2} {0} {1} {2} {3} {4} {5}".format(*pos, *spare))
    if "Successfully cloned" not in saved:
        raise CheckError(f"could not save the block at {pos}: {saved}")
    rcon("setblock {} {} {} air".format(*pos))
    try:
        yield
    finally:
        rcon("clone {0} {1} {2} {0} {1} {2} {3} {4} {5}".format(*spare, *pos))
        same = "execute if blocks {0} {1} {2} {0} {1} {2} {3} {4} {5} all".format(*spare, *pos)
        if "Test passed" in rcon(same):
            rcon("setblock {} {} {} air".format(*spare))  # otherwise the saved copy stays to be put back by hand
        else:
            report.check("the borrowed block is back", False, str(pos))


def lockplace(pos: list[int], player: str, mode: str = "survival", item: str = "string",
              facing: str = "north") -> str:
    """Whether a stand-in player can really place an item into the empty block at pos (it is removed again).

    String is the default: it has no collision, so a worker standing there can't be mistaken for a refusal.
    """
    out = rcon("reece lockplace {} {} {} {} {} {} {}".format(*pos, player, mode, facing, item))
    match = re.search(r"lockplace: (placed|refused|occupied)", out)
    if not match:
        raise CheckError(f"lockplace {pos}: {out}")
    return match.group(1)


def chest_join(report: Report, containers: list, op: str, guest: str) -> None:
    """A non-op can't put a chest where it would join a single town chest.

    A chest can't be placed into a worker, so the spot used is one where the op's chest goes in.
    """
    for chest in containers:
        if not block_is(chest, "chest[type=single]"):
            continue
        facing = next(f for f in ("north", "south", "east", "west") if block_is(chest, f"chest[facing={f}]"))
        for side in ("west", "east") if facing in ("north", "south") else ("north", "south"):
            other = step(chest, side)
            if other in containers or has_block_entity(other):
                continue
            before = data_get("block {} {} {}".format(*chest), "Items")
            with cleared(report, other):
                if lockplace(other, op, item="chest", facing=facing) != "placed":
                    continue
                got = lockplace(other, guest, item="chest", facing=facing)
                report.check("a non-op can't join a chest to a town chest (an op can)", got == "refused",
                             f"{other} to {chest}: {got}")
                single = block_is(chest, "chest[type=single]")
            after = data_get("block {} {} {}".format(*chest), "Items")
            report.check("the town chest stays single with the same contents", single and before == after)
            return
    report.check("a non-op can't join a chest to a town chest (an op can)", False, "no spot an op could use")


def placing(report: Report, containers: list, op: str, guest: str) -> None:
    """Non-ops can't put anything against a town container; ops can, and further off anyone can."""
    start = mark()
    beside = {tuple(spot): spot for c in containers for face in FACES
              if (spot := step(c, face)) not in containers}
    free = [spot for spot in beside.values() if block_is(spot, "air")]
    wrong = [str(spot) for spot in free if lockplace(spot, guest) != "refused"]
    report.check("a non-op can't place against any town container", bool(free) and not wrong,
                 ", ".join(wrong) or f"{len(free)} empty spots")

    # One single chest, tried from all six sides; blocks in the way (floor included) are borrowed.
    chest = next((c for c in containers if block_is(c, "chest[type=single]")
                  and not any(step(c, f) in containers or has_block_entity(step(c, f)) for f in FACES)), None)
    if chest is None:
        report.check("a town chest with six open sides", False, "none")
        return
    before = data_get("block {} {} {}".format(*chest), "Items")
    for face in FACES:
        spot = step(chest, face)
        with cleared(report, spot):
            got = {who: lockplace(spot, player, mode) for who, player, mode in
                   (("non-op", guest, "survival"), ("creative non-op", guest, "creative"), ("op", op, "survival"))}
        report.check(f"placing {face} of a town chest: refused unless op",
                     got == {"non-op": "refused", "creative non-op": "refused", "op": "placed"}, f"{spot} {got}")

    chest_join(report, containers, op, guest)

    adjacent = [step(c, face) for c in containers for face in FACES]
    two_off = [spot for c in containers for face in FACES if (spot := step(c, face, 2)) not in adjacent
               and spot not in containers and block_is(spot, "air")]
    wrong = [str(spot) for spot in two_off[:6] if lockplace(spot, guest) != "placed"]
    report.check("a non-op can place two blocks from a town container", bool(two_off) and not wrong,
                 ", ".join(wrong) or f"{len(two_off[:6])} spots")
    refused = [line for line in log_since(start) if "[reece] refused place " in line]
    report.check("placing refusals carry the message", bool(refused) and all(LOCK_MESSAGE in line for line in refused),
                 f"{len(refused)} refusals logged")


def home_chests(home: list[int]) -> list[list[int]]:
    """Loot chests, chests and furnaces on the floor or first shelf of a home area."""
    (x1, y1, z1), (x2, _, z2) = area_box("workers:homearea", home, HOME_SIZE)
    spots = [[x, y, z] for x in range(x1, x2 + 1) for y in (y1, y1 + 1) for z in range(z1, z2 + 1)]
    return [spot for spot in spots if any(block_is(spot, b) for b in ("lootr:lootr_chest", "chest", "furnace"))]


def lock(report: Report) -> None:
    """Town containers open and break for ops only. Needs /reece setup to have run."""
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    containers = data["containers"]
    op = json.loads((DATA / "ops.json").read_text(encoding="utf-8"))[0]["uuid"]
    guest = str(uuid.uuid4())
    start = mark()

    wrong = [str(c) for c in containers if lockcheck(c) != "locked"]
    report.check("every roster container is locked", not wrong, ", ".join(wrong) or f"{len(containers)} containers")
    wrong = [str(c) for c in containers if lockcheck(c, "minecraft:the_nether") != "open"]
    report.check("the same positions in another dimension are not", not wrong, ", ".join(wrong))
    for mode, expected in (("survival", OP_SURVIVAL), ("creative", ALLOWED)):
        wrong = {str(c): got for c in containers if (got := lockprobe(c, guest, mode)) != BLOCKED}
        report.check(f"a non-op in {mode} can't open or break any town container", not wrong, str(wrong or ""))
        wrong = {str(c): got for c in containers if (got := lockprobe(c, op, mode)) != expected}
        shows = ("gets the menu and the break event isn't cancelled" if mode == "survival"
                 else "has neither the click nor the break event cancelled")
        report.check(f"an op in {mode} {shows}", not wrong, str(wrong or ""))
    refused = [line for line in log_since(start) if "[reece] refused " in line]
    report.check("refusals carry the message", bool(refused) and all(LOCK_MESSAGE in line for line in refused),
                 f"{len(refused)} refusals logged")

    # The workers live in the village's houses: Workers blocks every container there, but only the stores are theirs.
    house = [spot for w in data["workers"] for spot in home_chests(w["home"]) if spot not in containers]
    wrong = {str(c): got for c in house if not (got := lockprobe(c, guest)).startswith("open=menu ")}
    report.check("a non-op can use the chests in the workers' houses", bool(house) and not wrong,
                 str(wrong or f"{len(house)} chests"))

    # A chest of one's own nearby: two blocks above a town chest, out of double-chest reach.
    x, y, z = containers[0]
    own = next(([x, y + up, z] for up in range(2, 12) if block_is([x, y + up, z], "air")), None)
    if own is None:
        raise CheckError(f"no free block above {containers[0]}")
    rcon("setblock {} {} {} chest".format(*own))
    try:
        report.check("a chest outside the roster is not locked", lockcheck(own) == "open", str(own))
        got = lockprobe(own, guest)
        report.check("a non-op can open and break it", got == ALLOWED, got)
    finally:
        rcon("setblock {} {} {} air".format(*own))

    # A chest put against a single town chest joins it, so the new half shows the town's goods: it locks too.
    # Every single town chest has something beside it, so borrow a plain block and put it back with `clone`.
    paired = None
    clockwise = {"north": (1, 0), "east": (0, 1), "south": (-1, 0), "west": (0, -1)}
    for pos in containers:
        if not block_is(pos, "chest[type=single]"):
            continue
        facing = next(f for f in clockwise if block_is(pos, f"chest[facing={f}]"))
        dx, dz = clockwise[facing]
        for kind, sign in (("right", 1), ("left", -1)):
            # a right half connects counter-clockwise, so it goes clockwise of the chest it joins
            other = [pos[0] + sign * dx, pos[1], pos[2] + sign * dz]
            if not rcon("data get block {} {} {}".format(*other)).startswith("The target block is not"):
                continue  # a container or other block entity: leave it alone
            if other not in containers:
                paired = (pos, other, facing, kind)
                break
        if paired:
            break
    if not paired:
        report.check("double chest half", False, "no single town chest with room beside it")
        return
    pos, other, facing, kind = paired
    before = data_get("block {} {} {}".format(*pos), "Items")
    spare = [other[0], other[1] + 40, other[2]]
    if not block_is(spare, "air"):
        raise CheckError(f"no free block at {spare}")
    saved = rcon("clone {0} {1} {2} {0} {1} {2} {3} {4} {5}".format(*other, *spare))
    if "Successfully cloned" not in saved:
        raise CheckError(f"could not save the block at {other}: {saved}")
    rcon("setblock {} {} {} chest[facing={},type={}]".format(*other, facing, kind))
    try:
        report.check("the added chest joined the town chest", not block_is(pos, "chest[type=single]"), f"{other} to {pos}")
        report.check("the other half of a double chest is locked", lockcheck(other) == "locked", str(other))
        got = lockprobe(other, guest)
        report.check("a non-op can't open or break the other half", got == BLOCKED, got)
    finally:
        rcon("clone {0} {1} {2} {0} {1} {2} {3} {4} {5}".format(*spare, *other))
        restored = "Test passed" in rcon(
            "execute if blocks {0} {1} {2} {0} {1} {2} {3} {4} {5} all".format(*spare, *other))
        report.check("the borrowed block is back", restored, str(other))
        if restored:  # otherwise the saved copy stays up there to be put back by hand
            rcon("setblock {} {} {} air".format(*spare))
    after = data_get("block {} {} {}".format(*pos), "Items")
    report.check("the town chest is single again with the same contents",
                 block_is(pos, "chest[type=single]") and before == after)

    placing(report, containers, op, guest)


# ---- the safety net (reece_safety.js) ----

CHECK_SECONDS = 60
FOOD = {"minecraft:bread": 5, "minecraft:carrot": 3, "minecraft:apple": 4, "minecraft:potato": 1,
        "minecraft:baked_potato": 5, "minecraft:beetroot": 1, "minecraft:cod": 2, "minecraft:cooked_cod": 5,
        "minecraft:salmon": 2, "minecraft:cooked_salmon": 6, "minecraft:mutton": 2, "minecraft:cooked_mutton": 6,
        "minecraft:beef": 3, "minecraft:cooked_beef": 8, "minecraft:chicken": 2, "minecraft:cooked_chicken": 6}


def area_containers(data: dict, area: dict) -> list[list[int]]:
    low, high = area_box(area.get("type", "workers:storagearea"), area["pos"], area["size"])
    return [c for c in data["containers"] if low[0] <= c[0] <= high[0] and low[2] <= c[2] <= high[2]]


def chest_items(pos: list[int]) -> list[tuple[int, str, int]]:
    """(slot, item id, count) of every stack in a container."""
    text = data_get("block {} {} {}".format(*pos), "Items")
    stacks, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch == "{":
            start = i if depth == 0 else start
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                stacks.append(text[start:i + 1])
    return [(int(re.search(r"Slot: (\d+)b", s)[1]), re.search(r'\bid: "([^"]+)"', s)[1],
             int(re.search(r"Count: (\d+)b", s)[1])) for s in stacks]


def totals(containers: list) -> Counter:
    total = Counter()
    for pos in containers:
        for _, item, n in chest_items(pos):
            total[item] += n
    return total


def bread_equivalent(items: Counter) -> float:
    return sum(FOOD.get(item, 0) * n for item, n in items.items()) / 5


def remove_items(containers: list, wanted) -> None:
    for pos in containers:
        for slot, item, _ in chest_items(pos):
            if wanted(item):
                rcon("item replace block {} {} {} container.{} with air".format(*pos, slot))


def add_item(containers: list, item: str, n: int) -> None:
    for pos in containers:
        used = {slot for slot, _, _ in chest_items(pos)}
        for slot in range(27):
            if slot not in used:
                rcon("item replace block {} {} {} container.{} with {} {}".format(*pos, slot, item, n))
                return
    raise CheckError("no empty slot")


def safety_state() -> str | None:
    """`/reece debug`, or None when there is no safety net to ask."""
    out = rcon("reece debug")
    return out if "safety:" in out else None


def checks_done() -> int | None:
    state = safety_state()
    return int(re.search(r"checks=(\d+)", state)[1]) if state else None


def wait_checks(n: int = 1) -> bool:
    """Wait for n more safety checks. Without a safety net, waits as long as they would take and returns False."""
    start = checks_done()
    if start is None:
        time.sleep(n * CHECK_SECONDS + 5)
        return False
    deadline = time.monotonic() + n * CHECK_SECONDS + 30
    while checks_done() < start + n:
        if time.monotonic() > deadline:
            return False
        time.sleep(2)
    return True


def logged(marker: str, pattern: str) -> list[str]:
    return [line for line in log_since(marker) if re.search(pattern, line)]


def position(selector: str) -> list[float]:
    return [float(v) for v in re.findall(r"(-?[\d.]+)d", data_get(f"entity {selector}", "Pos"))]


def worker_uuid(wid: str) -> str:
    return data_get(f"entity @e[tag=reece.{wid},tag=reece_worker,limit=1]", "UUID")


def safety_replace(report: Report, data: dict) -> None:
    start = mark()
    wait_checks(1)  # start just after a check, so the miss below is counted by exactly the next two
    rcon("kill @e[tag=reece.farmer_1]")
    time.sleep(2)
    wait_checks(1)
    report.check("(a) no replacement after only one miss", count("@e[tag=reece.farmer_1]") == 0
                 and "farmer_1:1" in (safety_state() or ""), safety_state() or "no safety net")
    wait_checks(1)
    time.sleep(10)
    n = count("@e[tag=reece.farmer_1]")
    report.check("(a) exactly one farmer_1 after 2 checks plus 10 s", n == 1, str(n))
    lines = logged(start, r"\[reece\] replaced farmer_1")
    report.check("(a) log has '[reece] replaced farmer_1', once", len(lines) == 1, str(len(lines)))


def safety_unloaded(report: Report, data: dict) -> None:
    """Living workers force-load their own chunks, so the town stays loaded here; the status line shows which."""
    low, high = data["forceload"]
    start = mark()
    rcon(f"forceload remove {low[0]} {low[1]} {high[0]} {high[1]}")
    try:
        ran = wait_checks(2)
        seen = rcon("reece status").split("noble:")[0]
        print(f"      (b) status with the force-load removed: {' | '.join(seen.split(chr(10)))}")
    finally:
        rcon(f"forceload add {low[0]} {low[1]} {high[0]} {high[1]}")
    time.sleep(5)
    ran = wait_checks(1) and ran
    report.check("(b) the safety net kept running", ran)
    report.check("(b) nobody was replaced or deduped", not logged(start, r"\[reece\] (replaced|dedupe)"))
    counts = {w["id"]: count(f"@e[tag=reece.{w['id']}]") for w in data["workers"]}
    report.check("(b) exactly one of each worker after reloading", set(counts.values()) == {1}, str(counts))


def safety_send_home(report: Report, data: dict) -> None:
    home = next(w["home"] for w in data["workers"] if w["id"] == "fisherman")
    x, z = home[0] + 200, home[2]
    rcon(f"forceload add {x} {z}")
    start = mark()
    try:
        time.sleep(3)
        away = (f"execute positioned {x} 0 {z} positioned over motion_blocking_no_leaves run "
                "tp @e[tag=reece.fisherman,limit=1] ~ ~ ~")
        rcon(away)
        there = position("@e[tag=reece.fisherman,limit=1]")
        report.check("(c) the fisherman starts 200 blocks away", bool(there) and there[0] > x - 5, str(there))
        out = rcon("reece debug fast")
        report.check("(c) /reece debug fast is accepted", "fast=on" in out, out)
        deadline = time.monotonic() + 2 * CHECK_SECONDS + 15
        while not logged(start, r"\[reece\] sent home fisherman") and time.monotonic() < deadline:
            rcon(away)
            time.sleep(3)
        at_home = position("@e[tag=reece.fisherman,limit=1]")
        report.check("(c) log has '[reece] sent home fisherman'", bool(logged(start, r"\[reece\] sent home fisherman")))
        distance = math.dist((at_home[0], at_home[2]), (home[0], home[2])) if at_home else -1
        report.check("(c) the fisherman is back home", 0 <= distance <= 8, f"{distance:.1f} blocks from home")
    finally:
        rcon("reece debug off")
        rcon(f"forceload remove {x} {z}")
    report.check("(c) fast mode is off again", "fast=off" in (safety_state() or ""), safety_state() or "no safety net")


def safety_topup(report: Report, data: dict) -> None:
    storage = area_containers(data, data["storage"])
    market = area_containers(data, next(w["area"] for w in data["workers"] if w["id"] == "merchant"))
    wait_checks(1)
    start = mark()
    remove_items(market, lambda item: item == "minecraft:emerald")
    # modded catches (fish, clams) are food too, and this test only knows vanilla nutrition: clear them out
    remove_items(storage, lambda item: item in FOOD or item in ("minecraft:emerald", "minecraft:bucket")
                 or not item.startswith("minecraft:"))
    wait_checks(1)
    now = totals(storage)
    food, emeralds, buckets = bread_equivalent(now), now["minecraft:emerald"], now["minecraft:bucket"]
    report.check("(d) storage is back at the floor", food >= 16 and emeralds >= 8 and buckets >= 4,
                 f"food={food} emeralds={emeralds} buckets={buckets}")
    lines = logged(start, r"\[reece\] topup food=\d+ emeralds=\d+ buckets=\d+")
    report.check("(d) log has '[reece] topup food=… emeralds=… buckets=…'", len(lines) == 1,
                 lines[0].split("[reece] ")[1] if lines else "no line")
    # or the merchant would carry the town's emergency food off to the market and sell it
    sold = {trade["give"]["item"] for trade in data["trades"]}
    report.check("(d) the food added is something the merchant doesn't sell",
                 now["minecraft:baked_potato"] >= 12 and "minecraft:baked_potato" not in sold,
                 f"{now['minecraft:baked_potato']} baked potatoes")
    again = mark()
    ran = wait_checks(1)
    report.check("(d) no top-up while at or above the floor", ran and not logged(again, r"\[reece\] topup"))


def safety_blacklist(report: Report, data: dict) -> None:
    """Food the workers refuse to eat (FoodBlackList) doesn't count towards the floor."""
    storage = area_containers(data, data["storage"])
    wait_checks(1)
    remove_items(storage, lambda item: item in FOOD or not item.startswith("minecraft:"))
    start = mark()
    for _ in range(2):  # 128 pufferfish: more than 16 bread by nutrition
        add_item(storage, "minecraft:pufferfish", 64)
    try:
        wait_checks(1)
        now = totals(storage)["minecraft:baked_potato"]
        report.check("(h) a store of pufferfish is still topped up", now >= 14, f"{now} baked potatoes")
        report.check("(h) log has a food top-up", bool(logged(start, r"\[reece\] topup food=1[456] ")))
    finally:
        remove_items(storage, lambda item: item == "minecraft:pufferfish")


def holds_chunks(owner: str) -> bool:
    """Whether an entity still has a force-loaded chunk ticket, from the saved chunks.dat (not in `forceload query`)."""
    rcon("save-all flush")
    time.sleep(2)
    saved = gzip.decompress((DATA / "world" / "data" / "chunks.dat").read_bytes())
    return uuid.UUID(owner).bytes in saved


def entity_uuid(selector: str) -> str:
    ints = re.findall(r"-?\d+", data_get(f"entity {selector}", "UUID").split(";", 1)[1])
    return str(uuid.UUID(bytes=b"".join(int(i).to_bytes(4, "big", signed=True) for i in ints)))


def safety_market(report: Report, data: dict) -> None:
    storage = area_containers(data, data["storage"])
    market = area_containers(data, next(w["area"] for w in data["workers"] if w["id"] == "merchant"))
    print("      (e) note: there is no courier in town and the storekeeper's goals never touch a market, "
          "so the safety net moves the earnings itself")
    wait_checks(1)
    before = totals(storage)["minecraft:emerald"]
    start = mark()
    add_item(market, "minecraft:emerald", 20)
    wait_checks(1)
    left, after = totals(market)["minecraft:emerald"], totals(storage)["minecraft:emerald"]
    report.check("(e) the market emeralds are in storage", left == 0 and after >= before + 20,
                 f"market {left}, storage {before} -> {after}")
    report.check("(e) log has '[reece] market→storage 20'", bool(logged(start, r"\[reece\] market→storage 20\b")))


def safety_dedupe(report: Report, data: dict) -> None:
    storage = area_containers(data, data["storage"])
    wait_checks(1)
    original = worker_uuid("farmer_1")
    diamonds = totals(storage)["minecraft:diamond"]
    start = mark()
    x, z = data["forceload"][0][0] + 4, data["forceload"][1][1] - 4
    far = f"execute positioned {x} 0 {z} positioned over motion_blocking_no_leaves run summon "
    extra = str(uuid.uuid4())
    rcon(far + 'workers:farmer ~ ~ ~ {UUID:' + uuid_ints(extra).replace(" ", "") +
         ',Tags:["reece_worker","reece.farmer_1"],PersistenceRequired:1b,'
         'Items:[{Slot:8b,id:"minecraft:diamond",Count:3b}]}')
    # a quest character must be left alone even if it somehow carried a worker's tags
    rcon(far + 'minecraft:armor_stand ~ ~ ~ {Tags:["reece_worker","reece.farmer_1","fq_npc.reece_check"]}')
    try:
        time.sleep(2)
        report.check("(f) the duplicate force-loads its chunks while it exists", holds_chunks(extra))
        wait_checks(1)
        time.sleep(2)
        report.check("(f) its chunk tickets are released with it", not holds_chunks(extra))
        n = count("@e[tag=reece.farmer_1,type=workers:farmer]")
        report.check("(f) the duplicate is removed", n == 1, str(n))
        report.check("(f) the one nearest home is kept", n == 1 and worker_uuid("farmer_1") == original)
        report.check("(f) log has '[reece] dedupe farmer_1 1'", bool(logged(start, r"\[reece\] dedupe farmer_1 1\b")))
        got = totals(storage)["minecraft:diamond"] - diamonds
        report.check("(f) the duplicate's inventory is in storage", got == 3, f"{got} diamonds")
        report.check("(f) an fq_npc.* entity is left alone", count("@e[tag=fq_npc.reece_check]") == 1)
    finally:
        rcon("kill @e[tag=fq_npc.reece_check]")
        remove_items(storage, lambda item: item == "minecraft:diamond")


def safety_after_teardown(report: Report, data: dict) -> None:
    owners = [entity_uuid(f"@e[tag=reece.{w['id']},limit=1]") for w in data["workers"]]
    held = sum(holds_chunks(owner) for owner in owners)
    run_reece("teardown")
    try:
        time.sleep(2)
        left = sum(holds_chunks(owner) for owner in owners)
        report.check("(g) teardown releases the workers' chunk tickets", held > 0 and left == 0,
                     f"{held} workers held tickets before, {left} after")
        # force-loaded again by hand, so only the missing setup keeps the safety net quiet
        low, high = data["forceload"]
        rcon(f"forceload add {low[0]} {low[1]} {high[0]} {high[1]}")
        start = mark()
        ran = wait_checks(3)
        n = count("@e[tag=reece_worker]")
        report.check("(g) after teardown nothing is replaced or topped up",
                     ran and n == 0 and not logged(start, r"\[reece\] (replaced|topup|spawn|villager)"), f"{n} workers")
    finally:
        run_reece("setup")


SAFETY_CASES = [safety_replace, safety_unloaded, safety_send_home, safety_topup, safety_blacklist,
                safety_market, safety_dedupe,
                safety_after_teardown]


def safety(report: Report) -> None:
    """The 60-second safety net. Takes about 15 minutes. `safety <case>...` runs only those cases."""
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    run_reece("setup")
    time.sleep(3)
    start = mark()
    for case in SAFETY_CASES:
        name = case.__name__.removeprefix("safety_")
        if sys.argv[2:] and name not in sys.argv[2:]:
            continue
        try:
            case(report, data)
        except (CheckError, KeyError) as e:
            report.check(name, False, repr(e))
    errors = logged(start, r"reece_safety.*(ERROR|Error)|\[reece\] safety.*failed")
    report.check("no script errors", not errors, "; ".join(errors[:3]))


# the noble must offer every Villager Workers profession and the Recruits soldiers
NOBLE_OFFERS = {f"workers:{t}" for t in ("farmer", "lumberjack", "miner", "builder", "merchant", "fisherman",
                                         "animal_farmer", "courier", "cook", "craftsman", "storekeeper")} | {
    f"recruits:{t}" for t in ("recruit", "recruit_shieldman", "bowman", "crossbowman", "nomad", "horseman")}
# the hire screen's button needs more than 2 unemployed villagers nearby (NobleTradeScreen.updateHireButtonState)
HIRE_BUTTON_NEEDS = 3


def offers() -> list[str]:
    return re.findall(r'recruitType: "([^"]+)"', data_get("entity @e[tag=reece_noble,limit=1]", "Trades"))


def villager_counts() -> tuple[int, int]:
    """(villagers a hire could use, target) as the safety net sees them; (-1, -1) if it doesn't count them."""
    match = re.search(r"villagers=(\d+)/(\d+)", safety_state() or "")
    return (int(match[1]), int(match[2])) if match else (-1, -1)


def summon_villager(pos: list[float], tags: list[str], profession: str = "minecraft:none") -> str:
    """A villager that stays put; returns its UUID."""
    vid = str(uuid.uuid4())
    rcon("summon minecraft:villager {} {} {} {{UUID:{},NoAI:1b,PersistenceRequired:1b,Tags:[{}],"
         "VillagerData:{{profession:\"{}\",level:2,type:\"minecraft:plains\"}}}}".format(
             *pos, uuid_ints(vid).replace(" ", ""), ",".join(f'"{t}"' for t in tags), profession))
    time.sleep(1)
    return vid


def entity_type(vid: str) -> str:
    for kind in ("minecraft:villager", "recruits:villager_noble"):
        if count(f"@e[type={kind},nbt={{UUID:{uuid_ints(vid).replace(' ', '')}}}]"):
            return kind
    return ""


HIRELINGS = "@e[type=minecraft:villager,tag=reece_hireling]"


def hireling_ids() -> list[str]:
    """UUIDs of the loaded hirelings."""
    ids = []
    for _ in range(count(HIRELINGS)):
        ids.append(entity_uuid(f"@e[type=minecraft:villager,tag=reece_hireling,tag=!reece_seen,limit=1]"))
        rcon(f"tag {ids[-1]} add reece_seen")
    rcon("tag @e[tag=reece_seen] remove reece_seen")
    return ids


def one_hireling() -> str:
    """Any hireling's UUID; a made-up one (which no probe will find) when there are none."""
    return (hireling_ids() or [str(uuid.uuid4())])[0]


def hiring(report: Report) -> None:
    """The noble's offers, the hirelings, and that no quest character is ever hired or made a noble."""
    data = json.loads(ROSTER.read_text(encoding="utf-8"))
    npcs = sorted(data["fq_npc_positions"])
    noble = data["noble"]["pos"]
    cx, cy, cz = data["centre"]
    want = data["villager_target"]
    ordinary = (f"@e[type=minecraft:villager,tag=!fq_npc,tag=!reece_hireling,x={cx},y={cy},z={cz},distance=..96]")
    near = "x={},y={},z={}".format(noble[0] + 0.5, noble[1], noble[2] + 0.5)
    hired_kinds = ("workers:farmer", "recruits:bowman")
    run_reece("setup")
    time.sleep(3)
    before = {n: entity_uuid(f"@e[tag=fq_npc.{n},limit=1]") for n in npcs}
    start = mark()
    try:
        first = offers()
        report.check("the noble offers every profession and the soldiers", NOBLE_OFFERS <= set(first),
                     f"missing {sorted(NOBLE_OFFERS - set(first))}")
        run_reece("setup")
        time.sleep(3)
        second = offers()
        report.check("setup again leaves the same offers, no duplicates",
                     sorted(second) == sorted(set(first)) and len(first) == len(set(first)),
                     f"{len(first)} then {len(second)}")
        kitchen = next(w["area"] for w in data["workers"] if w["id"] == "cook")
        feed = data_get(f"entity @e[type=workers:kitchenarea,{at(kitchen['pos'], 0.6)},limit=1]", "feedVillagers")
        report.check("the cook doesn't feed villagers", feed == "0b", feed)

        # a town full of villagers with jobs must not stop the refill
        for n in range(10):
            summon_villager([noble[0] - 6.5, noble[1] + 8, noble[2] + n - 4.5], ["reece_testcrowd"],
                            "minecraft:farmer")
        rcon(f"kill {HIRELINGS}")
        wait_checks(2)
        time.sleep(2)
        have, target = villager_counts()
        report.check("hirelings refill to the target with 10 employed villagers in town",
                     have == target == want and count(HIRELINGS) == want and target >= 6,
                     f"{have}/{target}, {count(HIRELINGS)} hirelings")
        report.check("log has '[reece] villager +1'", bool(logged(start, r"\[reece\] villager \+1")))
        rcon("kill @e[tag=reece_testcrowd]")

        ids = hireling_ids()
        spots = [position(v) for v in ids]
        time.sleep(60)
        moved = sum(position(v) != p for v, p in zip(ids, spots))
        report.check("hirelings stroll about", moved >= want // 2, f"{moved}/{want} moved in a minute")
        report.check("hirelings stay around the lodge", count(f"@e[tag=reece_hireling,{near},distance=..14]") == want)
        n = count("@e[type=minecraft:villager,tag=reece_hireling,nbt={PersistenceRequired:1b}]")
        report.check("every hireling has PersistenceRequired", n == want, f"{n}/{want}")
        n = count('@e[type=minecraft:villager,tag=reece_hireling,nbt={VillagerData:{profession:"minecraft:none"}}]')
        report.check("no hireling took a job", n == want, f"{n}/{want}")

        over = []
        for _ in range(3):
            wait_checks(1)
            time.sleep(2)
            over.append(count(HIRELINGS))
        report.check("over 3 checks the hirelings never exceed the target", over == [want] * 3, str(over))

        # one that was carried off comes back instead of being replaced
        stray = one_hireling()
        rcon(f"tp {stray} {noble[0] - 20} {noble[1] + 8} {noble[2]}")
        wait_checks(1)
        time.sleep(2)
        report.check("a moved hireling is put back, not replaced",
                     count(HIRELINGS) == want and count(f"@e[tag=reece_hireling,{near},distance=..14]") == want)

        plain = summon_villager([noble[0] + 0.5, noble[1], noble[2] + 4.5], ["reece_testcrowd"])
        outs = [rcon(f"reece hiretest {plain} workers:farmer"), rcon(f"reece nobletest {plain}"),
                rcon(f"reece nobletest {one_hireling()}")]
        time.sleep(1)
        report.check("the probes refuse villagers without a test tag",
                     all("refused" in o for o in outs) and entity_type(plain) == "minecraft:villager", str(outs))
        rcon("kill @e[tag=reece_testcrowd]")

        # a quest character with no job, 2 blocks from the noble
        dummy = summon_villager([noble[0] + 0.5, noble[1], noble[2] + 2.5],
                                ["fq_npc", "fq_npc.testdummy", "reece_hiretest"])
        wait_checks(1)
        for n, (kind, picked) in enumerate(zip(hired_kinds, (dummy, None)), 1):
            hired = f"@e[type={kind},tag=!reece_worker]"
            was, hirelings = count(hired), count(HIRELINGS)
            out = rcon(f"reece hiretest {picked or one_hireling()} {kind}")
            time.sleep(2)
            report.check(f"hire {n} ({kind}) succeeds",
                         count(hired) == was + 1 and count(HIRELINGS) == hirelings - 1 and "paid=0" not in out,
                         f"{out}; hired {count(hired) - was}, hirelings {hirelings} -> {count(HIRELINGS)}")
            report.check(f"hire {n} left the quest character alone", entity_type(dummy) == "minecraft:villager")
            left = count(f"@e[type=minecraft:villager,tag=reece_hireling,{near},distance=..32]")
            report.check(f"after hire {n}, before any refill, the hire button stays lit",
                         left >= HIRE_BUTTON_NEEDS, f"{left} within 32 blocks")
            tagged = count(f"@e[type={kind},tag=reece_hireling]")
            frozen = count(f"@e[type={kind},tag=!reece_worker,nbt={{NoAI:1b}}]")
            report.check(f"hire {n}'s recruit has no reece_hireling tag and no NoAI",
                         not tagged and not frozen, f"tagged {tagged}, NoAI {frozen}")
        wait_checks(1)
        time.sleep(2)
        report.check("the hired hirelings are replaced", count(HIRELINGS) == want, f"{count(HIRELINGS)}/{want}")

        rcon(f"kill {HIRELINGS}")
        rcon(f"kill {ordinary}")
        was = count("@e[type=workers:farmer,tag=!reece_worker]")
        out = rcon(f"reece hiretest {dummy} workers:farmer")
        time.sleep(2)
        report.check("with only a quest character near, the hire fails and costs nothing",
                     "paid=0" in out and count("@e[type=workers:farmer,tag=!reece_worker]") == was, out)
        report.check("that quest character is still a villager", entity_type(dummy) == "minecraft:villager")

        rcon(f"reece nobletest {dummy}")
        time.sleep(1)
        report.check("a quest character can't become a noble", entity_type(dummy) == "minecraft:villager")
        # the mod turns an unemployed villager with a soldier's job into that soldier on its own
        soldier = summon_villager([noble[0] - 1.5, noble[1], noble[2] + 0.5],
                                  ["fq_npc", "fq_npc.testdummy"], "recruits:recruit")
        time.sleep(3)
        report.check("a quest character can't be converted by its profession",
                     entity_type(soldier) == "minecraft:villager")

        # other villagers keep the mod's behaviour
        nobles = count("@e[type=recruits:villager_noble,tag=!reece_noble]")
        plain = summon_villager([noble[0] + 0.5, noble[1], noble[2] + 4.5], ["reece_hiretest"])
        out = rcon(f"reece nobletest {plain}")
        time.sleep(1)
        report.check("an ordinary villager can still become a noble",
                     count("@e[type=recruits:villager_noble,tag=!reece_noble]") == nobles + 1, out)
    finally:
        rcon("kill @e[tag=fq_npc.testdummy]")
        rcon("kill @e[tag=reece_hiretest]")
        rcon("kill @e[tag=reece_testcrowd]")
        wide = "{},distance=..64".format(near)  # hires walk off
        rcon(f"kill @e[type=workers:farmer,tag=!reece_worker,{wide}]")
        rcon(f"kill @e[type=recruits:bowman,{wide}]")
        rcon(f"kill @e[type=recruits:recruit,{wide}]")
        rcon(f"kill @e[type=recruits:villager_noble,tag=!reece_noble,{wide}]")
    after = {n: entity_uuid(f"@e[tag=fq_npc.{n},limit=1]") for n in npcs}
    counts = {n: count(f"@e[tag=fq_npc.{n}]") for n in npcs}
    report.check("every quest character is still there with its own UUID",
                 after == before and set(counts.values()) == {1}, f"{len(npcs)} checked")
    errors = logged(start, r"reece_hiring.*(ERROR|Error)|\[reece\] (probe|safety).*failed|[Mm]ixin.*(fail|rror)")
    report.check("no script errors", not errors, "; ".join(errors[:3]))


# Later tasks add their subcommands here: name -> function(report).
COMMANDS = {
    "boot": boot,
    "roster": roster,
    "setup": setup,
    "guards": guards,
    "teardown": teardown,
    "lock": lock,
    "safety": safety,
    "hiring": hiring,
}


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    # only safety takes arguments: the names of the cases to run
    if not argv or argv[0] not in COMMANDS or (len(argv) > 1 and argv[0] != "safety"):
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
