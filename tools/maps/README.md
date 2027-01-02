Wall maps of Reece and the lands around it, Minecraft style on papyrus (Dylan, 2026-12-31). Reads the saved world only.

    land.py -> world_px.py -> world_pap.py     the wider world, 3 x 3 blocks
    town.py -> town_px.py -> town_pap.py       Reece, 3 x 2 blocks, one map pixel to a block
    town_px.py -> sewer_map.py PLAN GRID       the sewers and every way in, 3 x 2 blocks

Run them in a working folder with these scripts and `tex/` (item, map and font pictures from the 1.20.1 client jar; not kept here).
Only street names; `town_pap.py legend` also numbers the places, with two keys. `town_pap.py bare` leaves out the street names too. `plain` after town_px.py and town_pap.py leaves out the watchtowers and the street lights. Places are only those the players have unlocked. Hang the pictures with the camera (sneak + right-click with paper).
