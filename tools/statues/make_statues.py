"""Carves stone statue blocks out of player skins.

usage: make_statues.py NAME=SKIN.png[:slim] ...

Writes to kubejs/assets/fotf: a stone-coloured texture per name and, for each name and pose, a block model,
a blockstate and an item model. kubejs/startup_scripts/statues.js registers the blocks, so a new name or pose
has to be added to the lists there as well. (Knights, guards and villagers: make_folk.py.)
Herobrine is Steve with white eyes and a shadow over them. The one statue there is an item for, fotf:statue, looks like PLAIN.
"""
import json, random, sys
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / 'kubejs/assets/fotf'
SCALE = 0.9375                      # a player stands 30 pixels tall, and a model may not rise above 32
PLAIN = 'steve_standing'
POSES = ('standing', 'waving', 'guarding')


def stone(skin):
    """The skin in greys: as light and dark as the colours were, pulled together into the range of cut stone."""
    im = skin.convert('RGBA'); px = im.load(); rnd = random.Random(7)
    seen = sorted(0.3 * r + 0.55 * g + 0.15 * b for r, g, b, a in im.get_flattened_data() if a > 127)
    lo, hi = seen[len(seen) // 50], seen[-len(seen) // 50 - 1]
    for y in range(64):
        for x in range(64):
            r, g, b, a = px[x, y]
            if a < 128: px[x, y] = (0, 0, 0, 0); continue
            t = min(1, max(0, (0.3 * r + 0.55 * g + 0.15 * b - lo) / max(1, hi - lo)))
            v = 92 + round(t * 9) / 9 * 92 + rnd.choice((-5, -2, 0, 0, 2, 4))
            px[x, y] = (round(v), round(v), round(v * 0.985), 255)
    return im


def box(at, size, uv, grow=0, turn=None, flip=False, dims=None):
    """One part of the body. `at` is its low corner and `uv` its place on the skin, both in skin pixels."""
    w, h, d = dims or size; u, v = uv
    low = [at[i] - grow for i in range(3)]; high = [at[i] + size[i] + grow for i in range(3)]
    def put(p): return [round(8 + (p[0] - 8) * SCALE, 4), round(p[1] * SCALE, 4), round(8 + (p[2] - 8) * SCALE, 4)]
    def face(x, y, fw, fh, turned=False):
        a, b, c, e = x / 4, y / 4, (x + fw) / 4, (y + fh) / 4
        return {'uv': [c, e, a, b] if turned else [a, b, c, e], 'texture': '#skin'}
    sides = {'north': (u + d, v + d, w, h), 'east': (u, v + d, d, h), 'west': (u + d + w, v + d, d, h), 'south': (u + 2 * d + w, v + d, w, h)}
    faces = {k: face(*s, turned=flip) for k, s in sides.items()}
    if flip: faces['east'], faces['west'] = faces['west'], faces['east']
    top, under = (u + d, v, w, d), (u + d + w, v, w, d)
    faces['up'] = face(*(under if flip else top), turned=True); faces['down'] = face(*(top if flip else under), turned=True)
    e = {'from': put(low), 'to': put(high), 'faces': faces}
    if turn:
        axis, angle, origin = turn
        e['rotation'] = {'origin': put(origin), 'axis': axis, 'angle': angle}
    return e


def plain(low, high, turn=None):
    """A piece that isn't on the skin (the sword), faced with plain stone."""
    e = box(low, [high[i] - low[i] for i in range(3)], (0, 0), turn=turn)
    for f in e['faces'].values(): f.update(uv=[0, 0, 4, 4], texture='#stone')
    return e


def body(pose, slim):
    a = 3 if slim else 4
    out = []
    def part(at, size, uv, over, grow, **k): out.extend((box(at, size, uv, **k), box(at, size, over, grow=grow, **k)))
    part((4, 24, 4), (8, 8, 8), (0, 0), (32, 0), 0.5)
    part((4, 12, 6), (8, 12, 4), (16, 16), (16, 32), 0.25)
    part((8, 0, 6), (4, 12, 4), (0, 16), (0, 32), 0.2)            # its right leg: a model looks north, so right is east
    part((4, 0, 6), (4, 12, 4), (16, 48), (0, 48), 0.2)
    part((4 - a, 12, 6), (a, 12, 4), (32, 48), (48, 48), 0.25, **({'turn': ('z', -22.5, (4, 22, 8))} if pose == 'waving' else {}))
    if pose == 'waving':                                          # the arm stands on the shoulder, hand up
        part((12, 20, 6), (a, 12, 4), (40, 16), (40, 32), 0.25, flip=True, turn=('z', -22.5, (12, 22, 8)))
    elif pose == 'guarding':                                      # a sword set point down before the right hand
        part((12, 12, 6), (a, 12, 4), (40, 16), (40, 32), 0.25, turn=('x', 22.5, (14, 22, 8)))
        m = 12 + a / 2; z = 2.4
        out.append(plain((m - 1, 0, z - 0.4), (m + 1, 11, z + 0.4)))
        out.append(plain((m - 3, 11, z - 0.7), (m + 3, 12.2, z + 0.7)))
        out.append(plain((m - 0.6, 12.2, z - 0.6), (m + 0.6, 16, z + 0.6)))
        out.append(plain((m - 1, 16, z - 1), (m + 1, 17.6, z + 1)))
    else:
        part((12, 12, 6), (a, 12, 4), (40, 16), (40, 32), 0.25)
    return out


DISPLAY = {
    'gui': {'rotation': [20, 205, 0], 'translation': [0, -3.5, 0], 'scale': [0.47, 0.47, 0.47]},
    'ground': {'translation': [0, 2, 0], 'scale': [0.3, 0.3, 0.3]},
    'fixed': {'rotation': [0, 180, 0], 'translation': [0, -4, 0], 'scale': [0.5, 0.5, 0.5]},
    'thirdperson_righthand': {'rotation': [60, 45, 0], 'translation': [0, 1, 1], 'scale': [0.3, 0.3, 0.3]},
    'firstperson_righthand': {'rotation': [0, 200, 0], 'translation': [0, -1, 0], 'scale': [0.35, 0.35, 0.35]},
}


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')


def main():
    for arg in sys.argv[1:]:
        name, _, src = arg.partition('=')
        slim = src.endswith(':slim'); src = src.removesuffix(':slim')
        skin = Image.open(src)
        if skin.size != (64, 64): sys.exit(f'{src}: needs a 64x64 skin')
        tex = OUT / f'textures/block/statue_{name}.png'; tex.parent.mkdir(parents=True, exist_ok=True)
        cut = stone(skin)
        for x in range(9, 15) if name == 'herobrine' else ():   # the eyes, in deep sockets
            for y in (11, 12, 13): cut.putpixel((x, y), (250, 250, 250, 255) if y == 12 and x not in (11, 12) else (74, 74, 73, 255) if x not in (11, 12) or y == 11 else cut.getpixel((x, y)))
        cut.save(tex)
        for pose in POSES:
            id_ = f'statue_{name}_{pose}'
            save(OUT / f'models/block/{id_}.json', {'parent': 'minecraft:block/block', 'ambientocclusion': False, 'render_type': 'minecraft:cutout',
                 'textures': {'skin': f'fotf:block/statue_{name}', 'stone': 'minecraft:block/stone', 'particle': 'minecraft:block/stone'},
                 'elements': body(pose, slim), 'display': DISPLAY})
            save(OUT / f'models/item/{id_}.json', {'parent': f'fotf:block/{id_}'})
            save(OUT / f'blockstates/{id_}.json', {'variants': {f'facing={f}': {'model': f'fotf:block/{id_}', **({'y': y} if y else {})}
                 for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}})
            print(id_)
            if f'{name}_{pose}' == PLAIN:
                save(OUT / 'models/item/statue.json', {'parent': f'fotf:block/{id_}'})
                (OUT / 'blockstates/statue.json').write_bytes((OUT / f'blockstates/{id_}.json').read_bytes())


if __name__ == '__main__': main()
