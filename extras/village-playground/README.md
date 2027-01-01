# Village Playground

Playground blocks in vanilla's style for Minecraft 1.20.1 (Forge 47), in every vanilla wood, and slides in metal too. It needs no other mod, and
both the server and every player need it.

| Piece | What it does |
|---|---|
| Slide | One block down over one block's length. Stack them like stairs; whoever steps on slides down. Sneak to stay put |
| | Side by side and going the same way, slides and slide ends join into one wide slide |
| | Slides also come in iron, gold, copper (each age) and netherite. All materials join. Copper ages as vanilla's does: honeycomb stops it, an axe takes off the wax or one age |
| Slide Curve | Takes a slide round a corner. It turns itself to the slides beside it; a right click with an empty hand turns it by hand |
| Slide End | The level run-out, also good as a straight piece between curves |
| Swing | Hangs from a beam, fence or any block above it; one block of ground. Right click to sit, jump to get off |
| Seesaw | One seat at each end. Alone you sit low; with two it goes up and down |
| Spring Horse | Rocks while someone sits on it |
| Monkey Bars | They stand or lie. Upright ones climb like a ladder |
| | On the ground they stand: at the side of the block you aim at, or in its middle, facing you |
| | On a wall, aim at its middle third to stand them against it, above or below that to lay them at the top or the bottom of the block |
| | Sneak for the other way: lying on the ground or on upright bars, for one. On other bars they go on as those do |
| | With ParCool you can hang from lying ones |
| Climbing Net | Climbs like a ladder |

**Keys on a swing:** hold forward while it goes forward and back while it goes back, and each time it goes higher and faster, until the
chains are almost level. A key against the swing slows it down. Jump leaves it with all the speed it has (so does sneak while it goes
fast); the landing is soft.

**Other keys:** forward rocks the spring horse more, back less, and without a key it slowly runs out. On a seesaw forward or jump pushes off
when your end is down. Villagers and animals go by themselves.

**Longer swings:** put the swing right under what it hangs from, then right click it with chains: each lets the seat down one block,
five at most. The longer it is, the slower it swings. Break any part, or what it hangs from, and the swing and all its chains come
back (not in creative).

Players, villagers and other creatures can sit. From another mod or a script:
`entity.startRiding(PlaySeat.take(level, pos, 0), true)`; `take` gives null if the seat is taken. A seesaw has the ends 1 and -1.

## Building

- `python tools/make_resources.py` writes the models, recipes, names and tags (needs Pillow).
- `./build.sh` makes `build/village_playground-1.7.0.jar` without Gradle; its head says what it needs.
  `tools-cache/client-mappings.txt` is Mojang's own name list for the 1.20.1 client; it isn't in the repository.
- `./test.sh` runs `src/test` on an empty server of its own and prints what went wrong.

Licence: MIT.
