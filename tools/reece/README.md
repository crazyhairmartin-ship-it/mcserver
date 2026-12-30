# Reece workforce checks

`check.py` checks the Reece workforce on the throwaway test server (`../server-updtest`, container `fotf-updtest`,
port 25567). It never talks to the live server. Needs Python 3.11 or newer.

## Start the test server

The test world is a copy of the live world, at `server-updtest/data/world`. To copy it, run `save-off`,
`save-all flush`, copy, then `save-on` on the live server (run `save-on` even if the copy fails).

Serve the pack locally, because raw GitHub returns HTTP 429 on a full install:

```sh
# in pack/
packwiz serve --port 8088

# in server-updtest/
PACKWIZ_URL=http://host.docker.internal:8088/pack.toml docker compose up -d
```

Pass `PACKWIZ_URL` on **every** `up`. Without it, compose recreates the container against the GitHub branch in its
compose file, and that install leaves other mod versions behind in `data/mods`. If that happens, delete
`server-updtest/data` and start again.

A first boot takes 10 to 15 minutes. Wait for `Done (` in `docker logs fotf-updtest`.

## Run a check

```sh
python -I tools/reece/check.py boot
```

Exit code 0 means every check passed.

| Subcommand | What it checks |
|---|---|
| `boot` | Server started, no mixin failures, Curios slots (count printed), both mods loaded, TPS 20, server configs |
| `roster` | `kubejs/data/fotf/reece/roster.json`: the crew, and nothing but crop farms inside a protected box or near where a quest character really stands (`fq_npc_positions`). Needs no server |
| `setup` | Runs `/reece setup` twice: one owned worker per roster entry, the noble, every area and home, the trades, and no change the second time |
| `teardown` | Runs `/reece teardown`, checks builds and chest contents survive, then runs setup again |
| `guards` | Takes 20 minutes, which is less than a full in-game day here (`golden_hours.js` slows the clock). Guard Villagers among the workers: no guard attacks, everyone at full health |
| `safety` | About 20 minutes. The safety net: replacing a killed worker, no replacement when the force-load is removed, sending one home (`/reece debug fast`), the food, emerald and bucket floor, market earnings to storage, removing a duplicate, and silence after teardown. `safety <case>...` runs some: `replace`, `unloaded`, `send_home`, `topup`, `blacklist`, `market`, `dedupe`, `after_teardown` |
| `hiring` | About 5 minutes. The noble offers every worker and soldier, the villager refill, the hirelings, and no quest character (a stand-in `fq_npc.testdummy`) hired, converted or made a noble, while other villagers still can be |
| `lock` | Town containers (both halves of a double chest) open and break for ops only; a chest outside the roster is untouched. Uses a stand-in player, so no login is needed |

In game, ops have `/reece setup`, `/reece status` and `/reece teardown` (`kubejs/server_scripts/reece_setup.js`). Setup
and teardown load the town first and log `[reece] setup done` / `[reece] teardown done` when finished.

**Warning:** setup rebuilds any structure whose `build` check block is missing. Break a check block and run setup
again, and it builds over that structure's chests, wiping what's in them.

Every 60 s, while the town is set up, the safety net (`kubejs/server_scripts/reece_safety.js`) removes duplicate
workers, replaces a worker missing for two checks, sends home one that has been away from both its work and its home for
10 minutes, moves market emeralds into storage, and tops storage up to 16 bread's worth of food (in baked potatoes, which the merchant doesn't sell), 8 emeralds and 4
empty buckets.
Every action is a `[reece]` log line. Ops can see its counters with `/reece debug`; `/reece debug fast` shortens the
10 minutes to 1 for testing and switches itself off after 10 checks.

The hiring noble (`kubejs/server_scripts/reece_hiring.js`) offers every Recruits soldier and Workers profession. Each
hire uses up an unemployed villager nearby, and the hire button needs at least 3, so the safety net keeps
`villager_target` hirelings (tagged `reece_hireling`, no AI) on the roster's `noble.spots`; teardown removes them. Quest characters are excluded by fotfskills mixins, everywhere in the world.
Ops' `/reece hiretest <villager uuid> <type>` and `/reece nobletest <villager uuid>` are for this check; they really do
use up the villager, and only accept one tagged `reece_hiretest` (`hiretest` also takes a hireling).

The town's containers are locked (`kubejs/server_scripts/reece_lock.js`): only ops get in, and a survival op can open
them but must switch to creative to break one (Villager Workers' own rule). Ops can ask `/reece lockcheck x y z`, or
`/reece lockprobe x y z <player uuid> <survival|creative>` for what that player's click and break would do.
Non-ops also can't place anything against a town container.
Known limits: long-range devices, and hoppers, connectors or entities already in place, can still move goods.

## Survey

`python -I tools/reece/survey.py` force-loads Reece on the test server and writes `survey.txt` (beds, containers, water,
farmland, entities, rooms that already count as homes, quest character positions and a top-down map), then removes the force-load. `slice Y X1 Z1 X2 Z2` prints one layer of the
last save, and `home X Y Z` says whether a home area there passes the mod's home rule.

## Server configs

`defaultconfigs/recruits-server.toml` and `workers-server.toml` hold the settings. Forge copies them into
`world/serverconfig/` when a world has no such file yet. They don't overwrite an existing file, so after changing one,
stop the server and copy it into `world/serverconfig/` yourself. Forge rewrites those files on shutdown.

Recruits has no on/off switch for sieges. A siege needs a claim and claiming is off, so none can start.

Workers' allay replacement (`WorkersReplaceAllay`) is off, so allays stay vanilla.

## Changing the buildings

`python -I tools/reece/buildings.py` writes the buildings into the roster; then
`python -I tools/reece/groundwork.py WORLD_FOLDER` adds the trees to cut and the paths, measured from a world that doesn't
have Reece's new buildings yet (the live one, only read). `/reece setup` never rebuilds what stands, so test a change on
fresh land. Workers live in the village's own houses: `reece_lock.js` keeps those houses' chests usable by players.
