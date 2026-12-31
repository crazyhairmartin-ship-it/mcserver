"""What was shaped by hand in the game (hand.json, block by block), so that a rebuild keeps it, and what finishes it."""
import json
from pathlib import Path

import survey
from draft import noise, short

HERE = Path(__file__).parent
BARE = {"stone", "cobblestone", "andesite", "gravel", "coal_ore", "dirt"}


def apply(town):
    land, done = town.land, 0
    land.force = True
    for cells in json.loads((HERE / "hand.json").read_text(encoding="utf-8")).values():
        for x, y, z, state in cells:
            done += land.put(x, y, z, state)
    land.force = False
    return done


def mine_path(town):
    """Northwood mine lies four blocks under its street, in a hollow: broad steps lead down, and the banks are green"""
    from town import paving
    land = town.land
    land.force = True
    #        z: (y, is it a step)
    walk = {-4220: (75, 0), -4219: (75, 0), -4218: (75, 0), -4217: (76, 1), -4216: (76, 0), -4215: (77, 1), -4214: (77, 0), -4213: (78, 1), -4212: (79, 1)}
    for z, (y, step) in walk.items():
        for x in (3348, 3349, 3350):
            for b in range(land.ground(x, z), y):
                land.put(x, b, z, "minecraft:dirt")
            for b in range(y + 1, y + (3 if z == -4220 else 5)):
                if land.at(x, b, z) not in survey.AIR and "lantern" not in land.at(x, b, z):
                    land.put(x, b, z, "minecraft:air")
            kind = "mossy_cobblestone" if noise(x, y, z, 31) < .4 else "cobblestone"
            land.put(x, y, z, f"minecraft:{kind}_stairs[facing=south,half=bottom,shape=straight,waterlogged=false]" if step else paving(x, y, z))
            town.open.add((x, z))
    for z in range(-4219, -4211):
        for x in (3345, 3346, 3347, 3351, 3352, 3353):
            y = land.ground(x, z)
            if short(land.at(x, y, z)) not in BARE:
                continue
            r = noise(x, y, z, 32)
            land.put(x, y, z, "minecraft:" + ("grass_block" if r < .62 else "coarse_dirt" if r < .74 else "mossy_cobblestone" if r < .88 else "stone"))
            if r < .3 and land.at(x, y + 1, z) in survey.AIR:
                land.put(x, y + 1, z, "minecraft:fern" if r < .1 else "minecraft:grass")
    for x in (3347, 3351):
        y = land.ground(x, -4214)
        land.put(x, y, -4214, "minecraft:mossy_cobblestone")
        land.put(x, y + 1, -4214, "minecraft:oak_fence[east=false,north=false,south=false,waterlogged=false,west=false]")
        land.put(x, y + 2, -4214, "minecraft:lantern[hanging=false,waterlogged=false]")
    land.force = False
