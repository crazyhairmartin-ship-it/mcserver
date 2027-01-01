# Village Playground

Playground blocks in vanilla's style for Minecraft 1.20.1 (Forge 47), in all eight overworld woods. It needs no other mod, and
both the server and every player need it.

| Piece | What it does |
|---|---|
| Slide | One block down over one block's length. Stack them like stairs; whoever steps on slides down. Sneak to stay put |
| Slide Curve | Takes a slide round a corner. It turns itself to the slides beside it; a right click with an empty hand turns it by hand |
| Slide End | The level run-out, also good as a straight piece between curves |
| Swing | One block of ground, two blocks tall. Right click to sit, sneak to get off |
| Seesaw | One seat at each end. Alone you sit low; with two it goes up and down |
| Spring Horse | Rocks while someone sits on it |
| Monkey Bars | Laid along either way, or upright. With ParCool you can hang from them |
| Climbing Net | Climbs like a ladder |
| Sandbox Edge, Corner, Middle | Put together to any size |

**Taller swings:** right click a swing with a chain to make it one block taller, up to four times. It swings slower the longer it
is. Break the swing, or a chain, and the chains above come back (not in creative).

Players, villagers and other creatures can sit. From another mod or a script:
`entity.startRiding(PlaySeat.take(level, pos, 0), true)`; `take` gives null if the seat is taken. A seesaw has the ends 1 and -1.

## Building

- `python tools/make_resources.py` writes the models, recipes, names and tags (needs Pillow).
- `./build.sh` makes `build/village_playground-1.0.0.jar` without Gradle; its head says what it needs.
  `tools-cache/client-mappings.txt` is Mojang's own name list for the 1.20.1 client; it isn't in the repository.
- `./test.sh` runs `src/test` on an empty server of its own and prints what went wrong.

Licence: MIT.
