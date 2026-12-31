"""Is every door, gate, lift, post and character of the planned town within walking distance of the market?

    python tools/reece/reach.py WORLD_FOLDER

WORLD_FOLDER: as for crew.py, whose rules for where one can stand this uses.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "seams")]
import crew  # noqa: E402
import survey  # noqa: E402


def main():
    survey.WORLD = Path(sys.argv[1])
    sites = json.loads((HERE / "town_sites.json").read_text(encoding="utf-8"))["sites"]
    roster = json.loads(crew.ROSTER.read_text(encoding="utf-8"))
    walk = crew.Walk(crew.Built())
    start = next(tuple(s["door"]) for s in roster["stores"] if s["id"] == "market")
    seen, queue = {start}, [start]
    for x, y, z in queue:
        for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for j in (0, 1, -1):
                n = (x + i, y + j, z + k)
                if n not in seen and 3210 < n[0] < 3700 and -4320 < n[2] < -4020 and walk.stand(*n):
                    seen.add(n)
                    queue.append(n)
    columns = {(x, z) for x, _, z in seen}
    print(len(seen), "places to stand")
    wanted = []
    for s in sites:
        name = f"{s['name']} {s['box'][:2]}" if "box" in s else s["name"]
        if s.get("door") and s["kind"] != "stall":
            wanted.append((name + " door", s["door"][0], s["door"][1], 1))
        if "gate" in s:
            wanted.append((name + " gate", s["gate"][0], s["gate"][2], 2))
        if "lift" in s:
            wanted.append((name + " lift", s["lift"]["top"][0], s["lift"]["top"][2], 1))
        if "guard" in s:
            wanted.append((name + " guard", s["guard"][0], s["guard"][2], 0))
        for who, p in (s.get("npcs") or {}).items():
            wanted.append((f"{who} at {name}", int(p["pos"][0] // 1), int(p["pos"][2] // 1), 3))
        for x, y, z in s.get("spots", []) if s["kind"] == "field" else []:
            wanted.append((name + " field", x, z, 2))
    bad = [w for w in wanted if not any((w[1] + i, w[2] + k) in columns for i in range(-w[3], w[3] + 1) for k in range(-w[3], w[3] + 1))]
    print(len(wanted) - len(bad), "of", len(wanted), "within reach")
    for w in bad:
        print("  not:", *w[:3])


if __name__ == "__main__":
    main()
