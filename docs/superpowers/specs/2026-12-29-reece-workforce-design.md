# Reece runs itself: Villager Workers design

Date: 2026-12-29. Status: draft, waiting for Dylan's approval.

## Intent

Reece (3354, 69, -4124, radius ~64), the pack's main village and quest hub, should become a working town that runs
itself. Dylan wants all three of these, equally:

1. **Alive.** Reece's own workers farm, fish, keep animals, cook and trade there, whether or not anyone is watching.
2. **A place to buy things.** A real market sells what the town actually produces. When the fish are sold out, that's
   because the fisherman hasn't caught more yet.
3. **A hiring source.** Players go to Reece to hire workers for their own bases.

Dylan picked approach A (fully real workers) plus a safety net.

## Goals

- Add Villager Workers (`workers` 2.1.0) and its required Villager Recruits (`recruits` 1.15.2) for Forge 1.20.1.
- Reece workforce: a small crew owned by a stand-in "Reece" owner, each with a real Work Area in or around Reece:
  2 farmers, 1 fisherman, 1 animal farmer, 1 cook, 1 merchant and 1 storekeeper. Optionally 1 lumberjack, placed only
  outside the protected quest areas.
- A town Storage Area (chests) that all Reece workers deposit into and draw upkeep from. A Kitchen. A Market, where the
  merchant's player trades sell town produce for emeralds.
- Worker homes: Reece houses (or new small ones) that meet the mod's home rule (enclosed ~3x3, bed + chest, door,
  roof), one per worker.
- A hiring hall in Reece where players hire workers of each profession at the configured cost.
- Reece keeps running with nobody nearby: its core chunks stay force-loaded.
- Safety net (KubeJS server script):
  - replace a Reece worker that died or vanished, at its home;
  - free a worker stuck away from its area for too long;
  - keep the town's pay/food floor in storage so upkeep never stalls;
  - log every action it takes.
- One small quest in Reece, "hire your first worker", that finishes on the spot (see the quest-design memory).

## Non-goals

- No MineColonies-style town growth. Reece doesn't build new buildings on its own; builder and miner workers aren't part
  of the town crew.
- No change to the quest characters or their homes. Recruits' claims and siege gameplay stays off. Soldiers can be
  hired, but there's no army or faction-war content built around them.
- No quest chain beyond the single hiring quest.

## Anti-goals (a failure even if it technically works)

- A quest character (Maren and the others) gets hired, converted, moved or killed. Quests would break.
- Reece's economy stalls (workers quit, starve, or the market is permanently empty) and nobody notices.
- Combat becomes non-optional: bandit or patrol spawns, sieges, or raids on Reece.
- Recruits claims conflict with Open Parties and Claims.
- Noticeable server lag from the always-loaded town (target: MSPT stays comfortably under 50 with players online).
- Breaking the Android (RP6) client.

## Constraints and facts found

- **Workers only work while owned** (`AbstractWorkerEntity`: works only if `isOwned()` and follow state is 0 or 6).
  Work Areas use the owner UUID or faction access (`IPermissionArea`). Reece's workers and areas therefore all belong to
  one stand-in owner UUID that never logs in. Owner chat messages to it go nowhere, which is fine.
- **Homes:** workers need a home (bed + chest, enclosed) or their morale drifts down. Low morale makes them slower and,
  inside claims, can make them resign.
- **Upkeep:** a Storage Area can be a worker's upkeep source (food, payment currency, tools).
- **Merchants:** player trades are a currency item plus a trade item, set in the merchant's GUI. A Market holds stock
  and earnings, and the merchant can also trade with nearby villagers.
- **Protected quest areas** (fotfskills QuestAreas, boxes from `tools/quests/src/npc_positions.json`):
  - blocks break/place by non-ops, except crop harvest/replant;
  - workers act through a fake player profile, so lumber, mining and building inside those boxes would be blocked.
  Crop farming should work. Verify.
- **Hiring (corrected after review):** in Recruits 1.15.2, players hire from a **Noble Villager**.
  - Nobles appear on their own: any unemployed adult villager with 7+ villagers within 100 blocks can become one
    (`VillagerBecomeNobleGoal`, on by default via `NobleVillagerSpawns`).
  - With `NobleVillagerNeedsVillagers=true` (the default), each hire converts a nearby villager into the hire and
    removes it.
  - The noble's hire screen lists Recruits' soldiers (recruit, bowman, crossbowman, shieldman, horseman, nomad) next to
    the Workers professions.
  - Quest characters have a profession, so they shouldn't become nobles or be converted. Verify. If needed, block any
    `fq_npc.*` entity from this.
- **Recruits global changes:** `OverrideIronGolemSpawn` swaps iron golems for recruits worldwide, so it goes off.
- **Containers:** QuestAreas doesn't stop players opening chests. Town chests are open to players unless something
  else guards them.
- **Config to set (server configs, shipped in the pack or written to `world/serverconfig` while the server is stopped):**
  - Recruits: claims off, sieges off, patrol/bandit spawns off.
  - Hire costs (`FarmerCost`, etc.) in emeralds, which is the currency villagers already use.
- **Pack rules:**
  - test on a branch with a copy of the live world (`server-updtest/`, port 25567, serve the pack locally to avoid
    GitHub 429s);
  - check `rcon-cli list` before starting Docker;
  - `node --check` scripts;
  - packwiz refresh last;
  - never `/reload` or `kubejs export` on live;
  - restart the server for new commands.

## Approaches considered

- **A. Fully real workers + safety net (chosen).** Everything in Reece is produced by real workers and areas, and a
  script guards against deaths, stuck workers and empty upkeep. This is the most honest version of all three goals; the
  cost is the most setup and tuning.
- **B. Real workers, scripted shop.** The market is restocked on a timer. It's reliable, but what's for sale isn't tied
  to what the town makes, which weakens "alive" and "sells what it makes".
- **C. Hiring hall only.** The lightest option, but Reece doesn't run itself.

## Decided by Dylan

- Approach A with the safety net, covering all three goals.
- Work on a test branch with a copy of the live world, and include the Reece hub.
- **Hiring at Reece:** the setup places a permanent noble in Reece's hiring hall, and hiring there doesn't shrink
  Reece's population.
- **Other villages offer nobles too,** the way the mod normally works (`NobleVillagerSpawns` stays on, and hires there
  use up a local villager as the mod intends).
- **Soldiers stay on offer** next to the workers. Hiring a soldier is a player's choice, so combat stays opt-in. Bandit
  and patrol spawns, sieges and raids still go off.
- **Reece's town chests are locked:** only Reece's workers and ops can open the town storage, kitchen and market
  containers. Players buy from the merchant.

## My calls (Dylan can override)

- **Crew:** 2 farmers, fisherman, animal farmer, cook, merchant, storekeeper. A lumberjack only if a spot outside the
  protected boxes suits it.
- **Stand-in owner:** a fixed UUID named "Reece" (an offline-style UUID), recorded in one place (a JSON config that the
  safety-net script and setup command read).
- **Market stock:** crops, fish, cooked dishes, wool, eggs and milk products. Cheap emerald prices, so it's a
  convenience, not an exploit. The merchant also trades surplus with Reece's villagers.
- **Force-load:** only Reece's core (about the town radius, roughly 9x9 chunks). MSPT is measured on the test server
  with and without it.
- **Safety net:** runs every ~60 seconds and keeps a roster (profession, home, area) in a JSON config.
  - It replaces a worker if missing for 2 checks.
  - It moves a worker home if it's been away from its area for 10 minutes.
  - It tops the upkeep storage up to a floor (e.g. 16 bread-equivalent food and 8 emeralds) only when the town hasn't
    made enough itself, and logs each top-up so we can see whether the economy works on its own.
- **Setup:** done in-game on the test world through an op setup command (spawn the crew, place areas, configure
  trades), so the same command can recreate Reece on live. No hand-placing on live.
- **Keeping Reece's population when hiring there:** `NobleVillagerNeedsVillagers` is a single global setting, so it
  stays on for the other villages. For Reece, the safety net keeps a target count of ordinary villagers and adds one
  back (at the hiring hall) when a Reece hire takes one. If the mod offers a per-noble way to hire without using up a
  villager, the builder uses that instead.
- **Chest lock:** a guard on container opening for the listed Reece town container positions (kept in the same roster
  config). It refuses non-op players and allows Reece's workers, which act as the stand-in owner. It's not an OPAC
  claim, because a claim would also lock Reece's doors, beds and quest interactions for players.
- **Pay loop:** worker payment stays on (emeralds). The merchant's Market earnings go back into town storage, moved by
  the storekeeper or courier, or by the safety net if the mod can't. That way the town pays its own workers, and a
  safety-net top-up means the economy really did fall short.
- **Rollout:** this plan stops at the test server and Dylan's check. Going live (backup, run the setup command on live,
  restart) is a separate step after approval, done the same way as the earlier updates.
- **Hiring quest:** one quest from a Reece character, "hire your first worker", which completes when the player owns
  any worker. It rewards a small item (a work-area item or emeralds).

## Left to the builder

- Exact positions of the areas, homes, hiring hall and market in Reece, from a survey of the test-world copy. Avoid the
  quest characters' homes and stay out of protected boxes except for crops.
- How to set the owner, profession and home on spawned workers (Recruits/Workers NBT or API, from the decompiled
  sources).
- The merchant trade list and prices, and the hire costs.
- The Recruits/Workers config values and where each lives.
- How the hiring quest detects ownership.
- Measuring performance, and testing on the RP6 client.

## Test plan (summary)

1. Boot the branch on a live-world copy. Check for clean logs, Curios slots and the add-ons loading.
2. Run setup at Reece. Let it run an in-game day or two with nobody nearby (force-loaded), then check storage, the
   market stock, the safety-net log, morale and MSPT.
3. Try to hire a quest character (must fail), and hire a farmhand (must work).
4. Check that guards don't attack workers, OPAC claims are untouched, and there are no patrols or sieges.
5. Have Dylan join from fotf-2 (and the RP6, if possible).
