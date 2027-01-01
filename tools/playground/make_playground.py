"""Models, blockstates, item models, loot tables and the net texture of the playground blocks.

usage: make_playground.py

kubejs/startup_scripts/playground.js registers the blocks (same woods and pieces as here), server_scripts/playground.js has the
recipes, the sitting and what moves. A model looks north: its front is at z 0. Measures are in pixels, 16 to a block.

In vanilla's manner: nothing thinner than two pixels but planes as vanilla's ladder and chain have, whole pixels, and each
pixel of a texture as large as a pixel of the block.
"""
import json
from pathlib import Path
from PIL import Image

PACK = Path(__file__).resolve().parents[2]
ASSETS = PACK / 'kubejs/assets/fotf'; DATA = PACK / 'kubejs/data/fotf'
WOODS = ('oak', 'spruce', 'birch')


def span(a, b):
    """from a to b on a texture that repeats every 16 pixels"""
    k = 16 * (a // 16)
    return (a - k, b - k) if b - k <= 16 else (0, b - a)


def box(x0, y0, z0, x1, y1, z1, tex='planks', turn=None, to=(8, 8, 8), rescale=False, top=None):
    if z1 - z0 > 16: raise ValueError('too long for a texture')
    X, Z, XX, ZZ, YY = span(x0, x1), span(z0, z1), span(16 - x1, 16 - x0), span(16 - z1, 16 - z0), span(16 - y1, 16 - y0)
    def face(u, v, t=tex): return {'uv': [u[0], v[0], u[1], v[1]], 'texture': '#' + t}
    e = {'from': [x0, y0, z0], 'to': [x1, y1, z1], 'faces': {'north': face(XX, YY), 'south': face(X, YY), 'west': face(Z, YY), 'east': face(ZZ, YY),
         'up': face(X, Z, top or tex), 'down': face(X, ZZ, top or tex)}}
    if turn: e['rotation'] = {'origin': list(to), 'axis': turn[0], 'angle': turn[1], **({'rescale': True} if rescale else {})}
    return e


def chain(x, y0, y1):
    """two planes across one another, as vanilla's chain"""
    t = {'origin': [x, 8, 8], 'axis': 'y', 'angle': 45}; h = y1 - y0
    return [{'from': [x - 1.5, y0, 8], 'to': [x + 1.5, y1, 8], 'rotation': t, 'shade': False, 'faces': {'north': {'uv': [3, 0, 0, h], 'texture': '#chain'}, 'south': {'uv': [0, 0, 3, h], 'texture': '#chain'}}},
            {'from': [x, y0, 6.5], 'to': [x, y1, 9.5], 'rotation': t, 'shade': False, 'faces': {'west': {'uv': [6, 0, 3, h], 'texture': '#chain'}, 'east': {'uv': [3, 0, 6, h], 'texture': '#chain'}}}]


def slide():
    down = {'turn': ('x', -45), 'rescale': True}
    return [box(2, 7, 0, 14, 8, 16, 'bed', **down), box(0, 6, 0, 2, 10, 16, **down), box(14, 6, 0, 16, 10, 16, **down),
            box(0, 0, 13, 2, 13, 15, 'log'), box(14, 0, 13, 16, 13, 15, 'log')]


def slide_end(): return [box(2, 0, 0, 14, 1, 16, 'bed'), box(0, 0, 0, 2, 4, 16), box(14, 0, 0, 16, 4, 16)]


def slide_curve():
    """open to the north and the east"""
    return [box(2, 0, 2, 14, 1, 14, 'bed'), box(2, 0, 0, 14, 1, 2, 'bed'), box(14, 0, 2, 16, 1, 14, 'bed'), box(0, 0, 0, 2, 4, 16), box(2, 0, 14, 16, 4, 16), box(14, 0, 0, 16, 4, 2),
            box(2, 1, 9, 4, 4, 14), box(4, 1, 12, 7, 4, 14)]


def swing(): return [box(1, 8, 4, 15, 10, 12)] + [e for x in (2.5, 13.5) for y0, y1 in ((10, 26), (26, 32)) for e in chain(x, y0, y1)]


def seesaw_base(): return [box(5, 0, 5, 11, 7, 11, 'log', top='log_top')]
def seesaw_plank(up):
    t = {'turn': ('x', 22.5 if up else -22.5), 'to': (8, 9, 8)}
    return [box(4, 8, a, 12, 10, b, **t) for a, b in ((-12, 0), (0, 16), (16, 28))] + [
        e for z in (-4, 18) for e in (box(7, 10, z, 9, 14, z + 2, 'log', **t), box(4, 14, z, 12, 16, z + 2, 'log', **t))]


def monkey_bars(): return [box(x, 7, 0, x + 2, 9, 16) for x in (1, 13)] + [box(3, 7, z, 13, 9, z + 2, 'bed') for z in (1, 5, 9, 13)]


def climbing_net():
    return [{'from': [0, 0, 15.2], 'to': [16, 16, 15.2], 'shade': False, 'faces': {'north': {'uv': [0, 0, 16, 16], 'texture': '#net'}, 'south': {'uv': [16, 0, 0, 16], 'texture': '#net'}}}]


def sandbox_edge(): return [box(0, 0, 0, 16, 6, 4), box(0, 0, 4, 16, 4, 16, 'sand')]
def sandbox_corner(): return [box(0, 0, 0, 16, 6, 4), box(0, 0, 4, 4, 6, 16), box(4, 0, 4, 16, 4, 16, 'sand')]
def sandbox_middle(): return [box(0, 0, 0, 16, 4, 16, 'sand')]


def spring_horse():
    return [box(4, 0, 4, 12, 2, 12, 'iron'), box(6, 2, 6, 10, 6, 10, 'iron'), box(4, 6, 1, 12, 12, 15), box(3, 10, 6, 13, 13, 12, 'wool'),
            box(6, 12, 1, 10, 16, 5), box(5, 16, -5, 11, 21, 3), box(5, 21, 1, 7, 23, 3), box(9, 21, 1, 11, 23, 3), box(7, 12, 5, 9, 22, 7, 'mane'), box(7, 7, 15, 9, 13, 17, 'mane'),
            box(4.9, 18, -2, 11.1, 19, -1, 'eye'), box(2, 13, 2, 14, 15, 4, 'log'), box(2, 6, 7, 14, 8, 9, 'log')]


PIECES = {'slide': slide(), 'slide_end': slide_end(), 'slide_curve': slide_curve(), 'swing': swing(), 'swing_empty': [], 'seesaw': seesaw_base() + seesaw_plank(False), 'seesaw_up': seesaw_base() + seesaw_plank(True),
          'seesaw_base': seesaw_base(), 'seesaw_plank': seesaw_plank(False), 'monkey_bars': monkey_bars(), 'climbing_net': climbing_net(), 'sandbox_edge': sandbox_edge(), 'sandbox_corner': sandbox_corner(),
          'spring_horse': spring_horse(), 'spring_horse_empty': []}
PARTS = ('swing_empty', 'seesaw_up', 'seesaw_base', 'seesaw_plank', 'spring_horse_empty')  # of a block, not blocks
SMALL = {'swing': 0.42, 'seesaw': 0.36, 'spring_horse': 0.48}


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')


def display(name):
    s = SMALL.get(name, 0.625)
    return {'gui': {'rotation': [30, 225, 0], 'translation': [0, -3 if name == 'swing' else -1 if name == 'spring_horse' else 0, 0], 'scale': [s] * 3}, 'ground': {'translation': [0, 3, 0], 'scale': [0.25] * 3},
            'fixed': {'rotation': [0, 180, 0], 'scale': [min(s, 0.5)] * 3}, 'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [s * 0.6] * 3},
            'firstperson_righthand': {'rotation': [0, 45, 0], 'scale': [s * 0.64] * 3}, 'firstperson_lefthand': {'rotation': [0, 225, 0], 'scale': [s * 0.64] * 3}}


def textures(els, wood):
    at = {'planks': f'{wood}_planks', 'log': f'{wood}_log', 'log_top': f'{wood}_log_top', 'bed': f'stripped_{wood}_log', 'sand': 'sand', 'iron': 'anvil', 'wool': 'red_wool', 'mane': 'brown_wool', 'eye': 'black_concrete', 'chain': 'chain'}
    used = {f['texture'][1:] for e in els for f in e['faces'].values()}
    return {**{k: 'fotf:block/climbing_net' if k == 'net' else 'minecraft:block/' + at[k] for k in sorted(used)},
            'particle': 'minecraft:block/sand' if used == {'sand'} else 'fotf:block/climbing_net' if used == {'net'} else f'minecraft:block/{wood}_planks'}


TURNS = {'north': 0, 'east': 90, 'south': 180, 'west': 270}
def turned(model, y, x=0): return {'model': 'fotf:block/' + model, **({'x': x} if x else {}), **({'y': y} if y else {})}


def piece(id_, name, els, wood):
    cut = {'render_type': 'minecraft:cutout'} if name in ('swing', 'climbing_net') else {}
    save(ASSETS / f'models/block/{id_}.json', {'parent': 'minecraft:block/block', **cut, 'textures': textures(els, wood), 'elements': els, 'display': display(name)})


def net():
    """a net of rope, drawn as vanilla draws its ladder"""
    light, mid, dark, knot = (196, 164, 118), (160, 128, 86), (112, 86, 54), (84, 62, 38)
    im = Image.new('RGBA', (16, 16))
    for k in (1, 9):
        for i in range(16):
            a, b = (light, mid) if i % 4 < 2 else (mid, dark)
            im.putpixel((k, i), a + (255,)); im.putpixel((k + 1, i), b + (255,))
        for i in range(16):
            a, b = (light, mid) if i % 4 < 2 else (mid, dark)
            im.putpixel((i, k + 2), a + (255,)); im.putpixel((i, k + 3), b + (255,))
    for x in (1, 9):
        for y in (3, 11):
            for dx, dy, c in ((0, 0, mid), (1, 0, dark), (0, 1, dark), (1, 1, knot)): im.putpixel((x + dx, y + dy), c + (255,))
    return im


def main():
    (ASSETS / 'textures/block').mkdir(parents=True, exist_ok=True); net().save(ASSETS / 'textures/block/climbing_net.png')
    for wood in WOODS:
        for name, els in PIECES.items():
            id_ = f'{wood}_{name}'; piece(id_, name, els, wood)
            if name in PARTS: continue
            save(ASSETS / f'models/item/{id_}.json', {'parent': 'fotf:block/' + id_})
            by = lambda m: {f'facing={f}': turned(wood + '_' + m, y) for f, y in TURNS.items()}
            if name == 'monkey_bars': v = {'axis=z': turned(id_, 0), 'axis=x': turned(id_, 90), 'axis=y': turned(id_, 0, 90)}
            elif name == 'seesaw':  # lit: it moves, and a block display shows the plank
                v = {f'{f},lit={l},powered={p}': m for (l, p), part in {('false', 'false'): 'seesaw', ('false', 'true'): 'seesaw_up', ('true', 'false'): 'seesaw_base', ('true', 'true'): 'seesaw_plank'}.items() for f, m in by(part).items()}
            elif name in ('swing', 'spring_horse'): v = {f'{f},lit={l}': m for l, part in (('false', name), ('true', name + '_empty')) for f, m in by(part).items()}
            else: v = by(name)
            save(ASSETS / f'blockstates/{id_}.json', {'variants': v})
        save(DATA / f'loot_tables/blocks/{wood}_monkey_bars.json', {'type': 'minecraft:block', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': f'fotf:{wood}_monkey_bars'}], 'conditions': [{'condition': 'minecraft:survives_explosion'}]}]})
    piece('sandbox_middle', 'sandbox_middle', sandbox_middle(), 'oak'); save(ASSETS / 'models/item/sandbox_middle.json', {'parent': 'fotf:block/sandbox_middle'}); save(ASSETS / 'blockstates/sandbox_middle.json', {'variants': {'': turned('sandbox_middle', 0)}})


if __name__ == '__main__': main()
