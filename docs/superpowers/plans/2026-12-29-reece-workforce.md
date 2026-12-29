# Reece Workforce Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reece runs itself with Villager Workers: an always-on crew owned by a stand-in "Reece" owner, a locked town
storage and market, a permanent hiring noble, a safety net, and one hiring quest. Built on a test server only.

**Architecture:**
- Add `workers` 2.1.0 and `recruits` 1.15.2 through packwiz, and ship their server config.
- Everything Reece-specific is data in one roster file, `kubejs/data/fotf/reece/roster.json`, read by three KubeJS
  server scripts:
  - `reece_setup.js`: the `/reece` op command (setup, status, teardown);
  - `reece_lock.js`: the chest lock;
  - `reece_safety.js`: the 60-second safety net.
- All logic lives in `global.REECE_*` functions, so `kubejs reload server_scripts` takes effect (commands keep their
  start-up code).
- The checks are a Python harness, `tools/reece/check.py`, that drives the test server through `docker exec fotf-updtest
  rcon-cli`.

**Tech Stack:** Forge 1.20.1 (47.4.23), KubeJS 6 (Rhino), packwiz, itzg/minecraft-server:java17 test container,
Python 3 (`python -I`), Villager Recruits 1.15.2, Villager Workers 2.1.0.

**Spec:** `docs/superpowers/specs/2026-12-29-reece-workforce-design.md`. Read it first; it holds the why and every
decision.

## Global Constraints

- **Branch** `reece-workforce`. Test only on `server-updtest/`, a fresh copy of the live world. Copy it with
  save-off, then `save-all flush`, `cp`, and save-on, as in pack-gotchas.
  - Port 25567.
  - Serve the pack with `packwiz serve --port 8088` and `PACKWIZ_URL=http://host.docker.internal:8088/pack.toml`,
    because GitHub returns 429 on a fresh install.
- **Docker:** before any `docker compose up`, run `docker exec server-mc-1 rcon-cli list`. If anyone is online, ask
  Dylan first.
- **Live server:** nothing in this plan touches it. Never `/reload` or `kubejs export`. New commands need a server
  restart.
- **Reece:** centre (3354, 69, -4124), radius 64.
- **Stand-in owner:** the UUID is the offline UUID of the name `Reece`. Compute it once (Java
  `UUID.nameUUIDFromBytes("OfflinePlayer:Reece")`), store it in the roster as `owner`, and never change it.
- **Crew:**
  - 2 farmers (Crop Farm), 1 fisherman (Fishing Area), 1 animal farmer (Animal Farm), 1 cook (Kitchen), 1 merchant
    (Market) and 1 storekeeper (Storage Area);
  - a lumberjack only if a Lumber Area fits fully outside every protected box;
  - one home per worker: enclosed about 3x3, with a bed, a chest and a door.
- **Quest characters:** every entity tagged `fq_npc.*` must never become a noble, be hired, be converted, be moved or
  be killed by this feature.
- **Recruits config:**
  - claims off (`AllowClaiming=false`);
  - sieges off;
  - `ShouldRecruitPatrolsSpawn=false`, `ShouldPillagerPatrolsSpawn=false`, `ShouldPillagersRaidNaturally=false`,
    `PillagerSpawn=false`;
  - `OverrideIronGolemSpawn=false`;
  - `NobleVillagerSpawns=true`, `NobleVillagerNeedsVillagers=true`;
  - `RecruitsPayment=true`, with `RecruitCurrency` set to emeralds.
  - Soldier hire costs stay at the mod defaults.
- **Workers config:** keep the mod's default hire costs (`FarmerCost`, etc.) unless testing shows they're out of line.
- **Safety net:**
  - runs every 60 s;
  - replaces a worker after it's been missing for 2 checks in a row;
  - sends a worker home after 10 minutes away from its area;
  - keeps an upkeep floor of 16 bread-equivalent food and 8 emeralds, topping up only when below it;
  - logs every action as `[reece] <action> <details>` through `console.info`.
- **Force-load** only Reece's core chunks. The town must not push MSPT past 50 with players online.
- **Code conventions:**
  - `node --check FILE` before copying or committing any script, using an `if node --check …; then …; fi` form, never
    `&&` with `;`.
  - KubeJS has no `Math.PI`, no `let`/`const` redeclared in `try`, and `entity.getType()` returns a string.
  - `PlayerEvents.chat` runs off the main thread.
  - Lowercase file names under `kubejs/data` and `kubejs/assets`.
- **Commits:** run `packwiz refresh` last, then commit. Each commit message ends with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Stop point:** Dylan's in-game check on the test server (Task 9). Going live is a separate request.

## Review Focus

1. **A worker dies while its chunk is unloaded, or the server restarts mid-check.** It must not be counted missing
   (entities aren't loaded yet), and it must not be duplicated when it reloads. Test in Task 5.
2. **A player hires from the Reece noble twice quickly.** Reece's villager count must recover to the target, and must
   not overshoot. Test in Task 6.
3. **An op opens a locked chest; a hopper, storekeeper or courier moves items in and out.** Ops and the mod's own
   transfers work; only non-op players' container GUIs are refused. Test in Task 4.
4. **Market earnings pile up.** Emeralds in the Market move back to town storage, so the upkeep top-up stays at zero
   on a healthy day. Test in Task 5.
5. **A quest character standing next to the hiring noble.** It's never picked as the converted villager. Test in
   Task 6.

---

### Task 1: Add the mods and config, and boot clean on a live-world copy

**Files:**
- Create: `mods/villager-workers.pw.toml`, `mods/villager-recruits.pw.toml` (from `packwiz cf add`, falling back to
  `packwiz mr add`)
- Create: `defaultconfigs/recruits-server.toml`, `defaultconfigs/workers-server.toml`, with the Global Constraints
  values. Copy the generated defaults from the test server after its first boot, then edit them.
- Create: `tools/reece/check.py` (the harness), `tools/reece/README.md` (how to run it)

**Interfaces:**
- Produces `tools/reece/check.py`:
  - `rcon(cmd: str) -> str` runs `docker exec fotf-updtest rcon-cli <cmd>`;
  - `count(selector: str) -> int` uses `execute if entity <selector>` result text;
  - `log_since(marker: str) -> list[str]` returns latest.log lines after a marker it printed with `say`;
  - subcommands `boot`, `setup`, `lock`, `safety`, `hiring`, `perf`, each exits 0 on pass.

- [ ] **Step 1:** Write `check.py boot`:
  - the log has `Done (`;
  - there are no `Mixin apply failed` lines;
  - `Loaded 16 curio slots` (or the new count, printed);
  - `workers` and `recruits` are in the mod list;
  - `/forge tps` overall mean TPS is 20;
  - the live world's `world/serverconfig/recruits-server.toml` on the test copy holds every Global Constraints value.
- [ ] **Step 2:** Run it before adding the mods. Expected: FAIL (`workers` missing).
- [ ] **Step 3:** Add both mods. Let packwiz resolve dependencies and report any conflict. Write `defaultconfigs/*`.
  Because `defaultconfigs` only seeds new worlds, also copy them into `server-updtest/data/world/serverconfig/` while
  the test server is stopped.
- [ ] **Step 4:** Boot the test server on a fresh live-world copy, then run `check.py boot`. Expected: PASS.
- [ ] **Step 5:** Commit: `Add Villager Workers + Recruits (claims, sieges, patrols, golem override off)`.

### Task 2: Survey Reece and write the roster

**Files:**
- Create: `kubejs/data/fotf/reece/roster.json`
- Create: `tools/reece/survey.py`. It force-loads Reece on the test server, lists beds, chests, water, farmland,
  animals, `fq_npc.*` positions and the protected boxes (from `tools/quests/src/npc_positions.json` and the generated
  areas), and writes a map to `tools/reece/survey.txt`.

**Interfaces:**
- Produces `roster.json`:

```json
{
  "owner": "<offline UUID of Reece>",
  "centre": [3354, 69, -4124],
  "radius": 64,
  "forceload": [[x1, z1], [x2, z2]],
  "villager_target": 0,
  "noble": {"pos": [x, y, z]},
  "storage": {"pos": [x, y, z], "size": [w, h, d]},
  "containers": [[x, y, z]],
  "workers": [
    {"id": "farmer_1", "entity": "workers:<id>", "home": [x, y, z],
     "area": {"type": "workers:<area entity id>", "pos": [x, y, z], "size": [w, h, d]}}
  ],
  "trades": [{"give": {"item": "...", "count": 1}, "cost": {"item": "minecraft:emerald", "count": 1}, "limit": 0}]
}
```

  - `villager_target` is the ordinary (non-`fq_npc`) villager count at survey time.
  - `containers` lists every locked town container: storage, kitchen and market chests.
- [ ] **Step 1:** Add a `check.py roster` test. The roster parses. Every worker's area box intersects no protected box,
  except Crop Farm areas. No home or container is inside a quest character's home box. There's exactly one of each
  required profession.
- [ ] **Step 2:** Run it. Expected: FAIL (no roster).
- [ ] **Step 3:** Run `survey.py`, choose the positions, and write `roster.json`.
  - Take the entity ids and area types from the decompiled sources (`%TEMP%/claude/vw/dw`,
    `workers/init/ModEntityTypes.java`).
  - Use cheap prices from the spec's market-stock list.
  - Build homes or extend existing houses on the test world only if needed. Record any building done, so Task 3's
    setup can place it.
- [ ] **Step 4:** Run `check.py roster`. Expected: PASS.
- [ ] **Step 5:** Commit: `Reece roster: crew, areas, homes, containers, noble`.

### Task 3: The `/reece setup` command

**Files:**
- Create: `kubejs/server_scripts/reece_setup.js`

**Interfaces:**
- Consumes `roster.json` (Task 2).
- Produces:
  - `global.REECE_ROSTER()` returns the parsed roster;
  - `global.REECE_SPAWN_WORKER(server, entry)` returns the UUID string. It summons `entry.entity` at `entry.home` with
    `OwnerUUID`=roster.owner, `isOwned`=1b and tags `reece_worker` and `reece.<entry.id>`, and assigns its home.
  - `global.REECE_FIND(server, id)` returns the loaded entity tagged `reece.<id>`, or null.
  - Op command `/reece setup | status | teardown`. `status` prints each worker as present, missing or unloaded, its
    distance from its area, and the storage and market totals.
- [ ] **Step 1:** Add a `check.py setup` test. After `/reece setup`:
  - `count("@e[tag=reece_worker]")` equals the roster crew size;
  - each worker's `OwnerUUID` equals roster.owner (via `data get entity`);
  - exactly one `recruits:villager_noble` is within 2 blocks of `noble.pos`;
  - each work area entity exists at its pos;
  - running `/reece setup` a second time leaves those counts the same;
  - after one in-game day with Guard Villagers nearby, every `reece_worker` is at full health and the log has no
    guard-vs-worker attacks. If guards do attack workers, add the workers' entity types to Guard Villagers' ignore list
    in its config.
- [ ] **Step 2:** Run it. Expected: FAIL (unknown command).
- [ ] **Step 3:** Implement `reece_setup.js`.
  - Setup is idempotent: it spawns only the crew `REECE_FIND` reports missing, and places areas only where absent.
  - It force-loads the `forceload` chunks.
  - It places the Market and merchant trades from `roster.trades`. Set them through the merchant's NBT, using
    `MerchantEntity` in the decompiled sources for the keys.
  - The work-area NBT (owner, bounds, settings) comes from `workers/entities/workarea/*.java`.
- [ ] **Step 4:** Restart the test server (a new command), run `/reece setup`, then `check.py setup`. Expected: PASS.
- [ ] **Step 5:** Commit: `/reece setup: spawn Reece crew, areas, market and noble from the roster`.

### Task 4: The town chest lock

**Files:**
- Create: `kubejs/server_scripts/reece_lock.js`

**Interfaces:**
- Consumes `global.REECE_ROSTER()`.
- Produces `global.REECE_LOCKED(dimension: string, x: int, y: int, z: int) -> boolean`, true for any roster container,
  including the other half of a double chest.
- [ ] **Step 1:** Add a `check.py lock` test (it uses a temporary non-op test account or `execute as` a fake player if
  available; otherwise it's a manual step, with Dylan de-opped on the test server only).
  - A non-op right-click on a roster container is cancelled, with the message `Reece's stores. Buy from the merchant.`
  - An op opens it.
  - After one in-game day, the storage holds the crew's output, which shows the workers' own transfers still work.
  - A chest outside the roster opens normally.
- [ ] **Step 2:** Run it. Expected: FAIL (the chest opens for a non-op).
- [ ] **Step 3:** Implement the guard with `BlockEvents.rightClicked`: cancel it when the player isn't an op and
  `REECE_LOCKED(...)` is true. Don't touch explosions, pistons or other non-player access; QuestAreas and the mod
  already handle those.
- [ ] **Step 4:** Run `check.py lock`. Expected: PASS.
- [ ] **Step 5:** Commit: `Lock Reece's town containers to Reece's workers and ops`.

### Task 5: The safety net

**Files:**
- Create: `kubejs/server_scripts/reece_safety.js`

**Interfaces:**
- Consumes `REECE_ROSTER`, `REECE_FIND` and `REECE_SPAWN_WORKER` (Task 3).
- Produces `global.REECE_TICK(server)`, called every 1200 ticks (60 s) from a `ServerEvents.tick` counter. State is
  kept in `server.persistentData.reece`:
  - `missing: {id: n}`;
  - `away: {id: ticks}`;
  - `topups: int`.
- [ ] **Step 1:** Add a `check.py safety` test:
  - (a) Kill `@e[tag=reece.farmer_1]`. Within 2 checks plus 10 s, exactly one `reece.farmer_1` exists, and the log
    has `[reece] replaced farmer_1`.
  - (b) Unload Reece by removing the force-load, wait 2 checks, then reload. There's no replacement and no duplicate
    (Review Focus 1). A worker is only counted missing while its home chunk is loaded.
  - (c) Teleport the fisherman 200 blocks away. After 10 minutes (set the timer to 1 minute with
    `/reece debug fast`), it's back home and the log has `[reece] sent home fisherman`.
  - (d) Empty the storage of food and emeralds. On the next check it's topped up to the floor, and the log has
    `[reece] topup food=… emeralds=…`.
  - (e) Put 20 emeralds in the Market. On the next check they're in storage (Review Focus 4) and the log has
    `[reece] market→storage 20`. Skip moving them when the storekeeper or courier already does it, and say so in the
    test output.
- [ ] **Step 2:** Run it. Expected: FAIL.
- [ ] **Step 3:** Implement `REECE_TICK`.
  - Count a worker missing only if `level.isLoaded(home)` and `REECE_FIND` returns null.
  - Replace it at 2 consecutive misses.
  - Measure "away" as distance from the area's centre greater than the area's size plus 16.
  - Count bread-equivalent food by summing food item nutrition divided by 5.
  - Write every action as a `[reece]` line.
- [ ] **Step 4:** Run `check.py safety`. Expected: PASS.
- [ ] **Step 5:** Commit: `Reece safety net: replace, send home, upkeep floor, market earnings back to storage`.

### Task 6: The hiring hall and quest-character protection

**Files:**
- Modify: `kubejs/server_scripts/reece_safety.js` (the villager count)
- Create: `kubejs/server_scripts/reece_guard.js` (block `fq_npc.*` from becoming nobles or being converted)

**Interfaces:**
- Produces:
  - `global.REECE_VILLAGERS(server) -> int`, the ordinary villagers within the Reece radius (excluding `fq_npc.*`,
    `reece_worker` and nobles);
  - the safety net spawns villagers until the count reaches `villager_target`, at `noble.pos`, never above the target,
    and logs `[reece] villager +1`.
- [ ] **Step 1:** Add a `check.py hiring` test:
  - With a quest character tagged `fq_npc.*` standing 2 blocks from the noble, hire through the noble twice in a row
    (simulated with the hire packet if possible, otherwise manually by Dylan). Both hires succeed, and every `fq_npc.*`
    still exists with its original UUID (Review Focus 5).
  - After 2 checks, `REECE_VILLAGERS` equals `villager_target`, not more (Review Focus 2).
  - Across 3 in-game days, no `fq_npc.*` gains the `villager_noble` type.
  - Recruits' soldiers appear in the noble's hire list.
- [ ] **Step 2:** Run it. Expected: FAIL (no refill, or a quest character is picked).
- [ ] **Step 3:** Implement the refill in `REECE_TICK`.
  - For the guard, first read `createHiredRecruitFromVillager` and `VillagerBecomeNobleGoal` in the decompiled
    Recruits sources to find where the villager is chosen.
  - If an event or tag lets KubeJS exclude `fq_npc.*`, use it in `reece_guard.js`.
  - If not, add a mixin to the fotfskills add-on (`extras/fotfskills`, built with `build.sh`; the jar pin rules are in
    pack-gotchas) that skips entities with any `fq_npc.` tag. Then delete `reece_guard.js` from the plan.
- [ ] **Step 4:** Run `check.py hiring`. Expected: PASS.
- [ ] **Step 5:** Commit: `Reece hiring hall refill; quest characters can't become nobles or be hired`.

### Task 7: Performance with Reece always loaded

**Files:**
- Modify: `tools/reece/check.py` (add `perf`)

- [ ] **Step 1:** Write `check.py perf`:
  - It takes `/forge tps` overall mean tick time over 5 samples, 1 minute apart, with nobody online and Reece
    force-loaded.
  - Then the same with the force-load removed.
  - It prints both and the difference.
  - Pass when the force-loaded mean is under 25 ms. That leaves headroom under 50 ms for players.
- [ ] **Step 2:** Run it. Expected: PASS. If it fails, shrink `forceload` to the chunks holding areas and homes, then
  re-run.
- [ ] **Step 3:** Commit: `Reece: measure and trim always-loaded chunks`.

### Task 8: The hiring quest

**Files:**
- Modify: one authoring file in `tools/quests/src/authoring/` for a Reece character's chapter (pick from `pack.json`
  characters that live in Reece; an early chapter such as `start.py` or `small_favours.py`).
- Modify: `kubejs/server_scripts/reece_safety.js`. Each check adds the stage `fotf_hired_worker` to any online player
  who owns at least one worker (`OwnerUUID` = player).

**Interfaces:**
- Uses the generator task `{"stage": "fotf_hired_worker"}` (tools/quests/README.md, line 121). The stage only counts
  while the quest is open.
- [ ] **Step 1:** Write the quest, following `tools/quests/tasks/README.md`'s brief:
  - one task, the stage;
  - finishes on the spot;
  - dialogue in the character's voice, one line under 15 words;
  - the reward is a small amount of craft or farm XP plus a few emeralds;
  - spoiler-free: don't show Dylan its text.
- [ ] **Step 2:** Run the generator and checks the README names (`make_quests.py` and the quest lint). Expected: 0
  errors, and `git status` shows only the intended chapter and the generated files.
- [ ] **Step 3:** On the test server, after `kubejs reload server_scripts` plus the quest book refresh the README
  describes, hire a worker with the quest open. The stage is added and the quest completes.
- [ ] **Step 4:** Run `packwiz refresh`, then commit: `Quest: hire your first worker (Reece)`.

### Task 9: Dylan's check

- [ ] **Step 1:** Push `reece-workforce`. Point fotf-2's pre-launch at the branch's latest commit
  (`.../mcserver/<sha>/pack.toml`), using the full `"$INST_JAVA" -jar packwiz-installer-bootstrap.jar <url>` command.
- [ ] **Step 2:** Re-copy the live world into `server-updtest`, boot it, run `/reece setup`, then run
  `check.py boot setup lock safety hiring perf`. Expected: all PASS.
- [ ] **Step 3:** Hand Dylan a short checklist:
  - walk Reece;
  - buy from the merchant;
  - try a locked chest;
  - hire a farmhand and a soldier;
  - leave Reece and come back;
  - check the RP6 if possible.
- [ ] **Step 4:** Record what Dylan reports. Fix anything he finds through the owning task's test, and re-run the
  checks. Stop here; going live is a separate request.
