# The scripts that run Reece

All in `kubejs/server_scripts/`. Every file starts with what it does, its globals and its debug commands; this is the map.
20 ticks are a second, and the server has 50 ms for each.

## Shared

| File | What it does |
|---|---|
| `creature_rounds.js` | Finds creatures cheaply (`CREATURES_OF`, `REECE_FOLK`) and spreads big jobs over ticks (`IN_TURN`). **Use these, never `level.getEntities()`, in anything that runs regularly** |
| `reece_setup.js` | The roster, work areas, stores and crew; `/reece setup`, `status`, `teardown` |

## The town at work

| File | What it does | How often |
|---|---|---|
| `reece_safety.js` | The minute check: missing or stray workers, meals, stores, hirelings | every 1200 ticks, spread over the next ones |
| `reece_town.js` | Building; pens, guards, names (in the minute check); gates, wells, stuck workers; no nobles, creepers or lightning | 1200; 20; 100 |
| `reece_mines.js` | Rooms, lifts, goods brought up | 1200 (in the minute check); 20; rides 4 |
| `reece_hiring.js` | What the noble offers | on setup |
| `reece_lock.js` | Players can't take from or break the crew's containers | on a click |
| `reece_lookouts.js` | Bowmen on the towers | 20 |
| `reece_cats.js` | Cats stay near their spot | when one loads |

## The people

| File | What it does | How often |
|---|---|---|
| `reece_days.js` | Where residents and children go, and the ways there | 40; school 20; reminders 5; ladders 1 |
| `reece_families.js` | Who belongs together, and whose bed is whose | 600 |
| `reece_keepers.js` | The seven shops and their keepers | with `reece_days.js` |
| `reece_vintner.js` | The grape harvest | with `reece_days.js` |
| `reece_seats.js` | Finds chairs and sits people on them | 20; one chunk looked over every 20 |
| `reece_beggars.js` | The two beggars | 20 |
| `reece_characters.js` | Quest characters near their posts | 20 |
| `reece_cast_kin.js` | The quest characters' families (data) | |
| `reece_talk.js` | Conversations, speech boxes, voices | 20 |
| `reece_talk_lines.js`, `reece_voices.js` | What they say, and in which manner (data) | |

## The animals

| File | What it does | How often |
|---|---|---|
| `reece_pets.js` | The families' dogs, cats and hamsters | 40 |
| `reece_wildlife.js` | Wild hamsters and raccoons above ground | 200 |

## What it costs

Measured 2026-12-31 on a copy of the world without players, about 1100 creatures loaded, a stopwatch on every handler:

| | Before | After |
|---|---|---|
| All scripts together, per tick | 1.8 to 2.1 ms | 0.64 to 0.78 ms |
| The minute check, longest single tick | 275 to 660 ms | 11 ms |

What made the difference: one head count for everybody instead of one per script, asking the game for one kind of creature
instead of going through all of them, the minute check a job at a time, Forge's own inserting for the stores, chairs only looked
for where their number changed, and at most 6 ms of planning ways in one tick.
