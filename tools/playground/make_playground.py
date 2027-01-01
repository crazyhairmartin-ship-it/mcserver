"""Models, blockstates, item models, loot tables and the rope texture of the playground blocks.

usage: make_playground.py

kubejs/startup_scripts/playground.js registers the blocks (same woods and pieces as here), server_scripts/playground.js has the
recipes and the sitting. A model looks north: its front is at z 0. Measures are in pixels, 16 to a block.
"""
import json, random
from pathlib import Path
from PIL import Image

PACK = Path(__file__).resolve().parents[2]
ASSETS = PACK / 'kubejs/assets/fotf'; DATA = PACK / 'kubejs/data/fotf'
WOODS = ('oak', 'spruce', 'birch')


def box(x0, y0, z0, x1, y1, z1, tex='planks', turn=None, to=(8, 8, 8)):
    w, h, d = x1 - x0, y1 - y0, z1 - z0
    def face(a, b): return {'uv': [0, 0, round(min(16, a), 2), round(min(16, b), 2)], 'texture': '#' + tex}
    e = {'from': [round(v, 3) for v in (x0, y0, z0)], 'to': [round(v, 3) for v in (x1, y1, z1)],
         'faces': {'north': face(w, h), 'south': face(w, h), 'east': face(d, h), 'west': face(d, h), 'up': face(w, d), 'down': face(w, d)}}
    if turn: e['rotation'] = {'origin': list(to), 'axis': turn[0], 'angle': turn[1]}
    return e


def slide():
    down = ('x', -45); h = 11.314
    return [box(1.5, 6.5, 8 - h, 14.5, 8, 8 + h, 'bed', down),
            box(0, 5.5, 8 - h, 1.5, 11, 8 + h, 'planks', down), box(14.5, 5.5, 8 - h, 16, 11, 8 + h, 'planks', down),
            box(0.2, 0, 13.8, 1.3, 14, 15.8, 'log'), box(14.7, 0, 13.8, 15.8, 14, 15.8, 'log')]


def slide_end():
    return [box(1.5, 0, 2, 14.5, 1, 16, 'bed'), box(0, 0, 2, 1.5, 4, 16), box(14.5, 0, 2, 16, 4, 16)]


def swing():
    ropes = [box(x, y, 7.5, x + 1, y + 12, 8.5, 'rope') for x in (2.5, 12.5) for y in (8, 20)]
    return [box(2, 8, 5, 14, 9.5, 11)] + ropes


def swing_frame():
    return [box(7, -2.64, 7, 9, 32, 9, 'log', ('x', a), (8, 32, 8)) for a in (22.5, -22.5)] + [box(7.2, 11, 0, 8.8, 12.5, 16, 'log')]


def seesaw(up):
    t = ('x', 22.5 if up else -22.5); c = (8, 9, 8)
    out = [box(5.5, 0, 5.5, 10.5, 2, 10.5, 'log'), box(6.5, 2, 6.5, 9.5, 8.6, 9.5, 'log')]
    out += [box(5, 8.25, z, 11, 9.75, z + 10, 'planks', t, c) for z in (-12, -2, 8, 18)]
    for seat, grip in ((-11.5, -3), (22, 18)):
        out += [box(4.8, 9.75, seat, 11.2, 10.75, seat + 5.5, 'wool', t, c), box(7.4, 9.75, grip, 8.6, 14, grip + 1, 'log', t, c), box(4.5, 14, grip, 11.5, 15, grip + 1, 'log', t, c)]
    return out


def monkey_bars():
    return [box(2, 7, 0, 3.5, 9, 16, 'log'), box(12.5, 7, 0, 14, 9, 16, 'log')] + [box(3.5, 7.4, z, 12.5, 8.6, z + 1.2, 'planks') for z in (1.4, 5.4, 9.4, 13.4)]


def climbing_net():
    return [box(p, 0, 14.6, p + 1, 16, 15.6, 'rope') for p in (1.5, 5.5, 9.5, 13.5)] + [box(0, p, 14.4, 16, p + 1, 15.4, 'rope') for p in (1.5, 5.5, 9.5, 13.5)]


def sandbox_edge(): return [box(0, 0, 0, 16, 5, 3, 'log'), box(0, 0, 3, 16, 3, 16, 'sand')]
def sandbox_corner(): return [box(0, 0, 0, 16, 5, 3, 'log'), box(0, 0, 3, 3, 5, 16, 'log'), box(3, 0, 3, 16, 3, 16, 'sand')]


def spring_horse():
    lean = ('x', -22.5); n = (8, 10, 3.5)
    return [box(5, 0, 5, 11, 1, 11, 'iron')] + [box(6, y, 6, 10, y + 0.9, 10, 'iron') for y in (1.6, 3.1, 4.6)] + [
        box(7.2, 1, 7.2, 8.8, 6, 8.8, 'iron'), box(5, 6, 2.5, 11, 11, 14), box(4.7, 11, 6, 11.3, 12, 11.5, 'wool'),
        box(6.2, 9, 1.8, 9.8, 17, 5, 'planks', lean, n), box(7.3, 10, 5, 8.7, 18.3, 6, 'mane', lean, n),
        box(6.2, 15.4, -4.6, 9.8, 18.8, 1.4), box(6.3, 18.8, -0.4, 7.3, 20.3, 0.6), box(8.7, 18.8, -0.4, 9.7, 20.3, 0.6),
        box(6.05, 17, -2.2, 9.95, 17.9, -1.3, 'eye'), box(7, 5.5, 14, 9, 11, 15.5, 'mane'),
        box(3, 13.6, 2.2, 13, 14.6, 3.2, 'log'), box(3, 6.6, 6.4, 13, 7.6, 7.6, 'log')]


PIECES = {'slide': slide(), 'slide_end': slide_end(), 'swing': swing(), 'swing_frame': swing_frame(), 'seesaw': seesaw(False), 'seesaw_up': seesaw(True),
          'monkey_bars': monkey_bars(), 'climbing_net': climbing_net(), 'sandbox_edge': sandbox_edge(), 'sandbox_corner': sandbox_corner(), 'spring_horse': spring_horse()}
TALL = ('swing', 'swing_frame', 'seesaw', 'seesaw_up', 'spring_horse')


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')


def display(tall):
    s = 0.36 if tall else 0.6
    return {'gui': {'rotation': [25, 215, 0], 'translation': [0, -3 if tall else 0, 0], 'scale': [s, s, s]}, 'ground': {'translation': [0, 3, 0], 'scale': [0.25] * 3},
            'fixed': {'rotation': [0, 180, 0], 'scale': [s, s, s]}, 'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [0.3] * 3},
            'firstperson_righthand': {'rotation': [0, 45, 0], 'scale': [0.35] * 3}}


def textures(els, wood):
    at = {'planks': f'minecraft:block/{wood}_planks', 'log': f'minecraft:block/stripped_{wood}_log', 'bed': f'minecraft:block/stripped_{wood}_log', 'rope': 'fotf:block/play_rope',
          'sand': 'minecraft:block/sand', 'iron': 'minecraft:block/anvil', 'wool': 'minecraft:block/brown_wool', 'mane': 'minecraft:block/white_wool', 'eye': 'minecraft:block/black_concrete'}
    used = {f['texture'][1:] for e in els for f in e['faces'].values()}
    return {**{k: at[k] for k in sorted(used)}, 'particle': at['sand'] if used == {'sand'} else at['planks']}


TURNS = {'north': 0, 'east': 90, 'south': 180, 'west': 270}
def turned(model, y, x=0): return {'model': 'fotf:block/' + model, **({'x': x} if x else {}), **({'y': y} if y else {})}


def piece(id_, els, wood, tall):
    save(ASSETS / f'models/block/{id_}.json', {'parent': 'minecraft:block/block', 'ambientocclusion': False, 'textures': textures(els, wood), 'elements': els, 'display': display(tall)})


def main():
    rope = Image.new('RGBA', (16, 16)); rnd = random.Random(5)
    for y in range(16):
        for x in range(16):
            k = ((x + y) % 4 in (0, 1)) * 22 + rnd.choice((-6, 0, 4)); rope.putpixel((x, y), (158 + k, 128 + k, 84 + k, 255))
    (ASSETS / 'textures/block').mkdir(parents=True, exist_ok=True); rope.save(ASSETS / 'textures/block/play_rope.png')
    for wood in WOODS:
        for name, els in PIECES.items():
            id_ = f'{wood}_{name}'; piece(id_, els, wood, name in TALL)
            if name == 'seesaw_up': continue
            save(ASSETS / f'models/item/{id_}.json', {'parent': 'fotf:block/' + id_})
            if name == 'monkey_bars': v = {'axis=z': turned(id_, 0), 'axis=x': turned(id_, 90), 'axis=y': turned(id_, 0, 90)}
            elif name == 'seesaw': v = {f'facing={f},powered={p}': turned(id_ + ('_up' if p == 'true' else ''), y) for f, y in TURNS.items() for p in ('false', 'true')}
            else: v = {f'facing={f}': turned(id_, y) for f, y in TURNS.items()}
            save(ASSETS / f'blockstates/{id_}.json', {'variants': v})
        save(DATA / f'loot_tables/blocks/{wood}_monkey_bars.json', {'type': 'minecraft:block', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': f'fotf:{wood}_monkey_bars'}], 'conditions': [{'condition': 'minecraft:survives_explosion'}]}]})
    sand = [box(0, 0, 0, 16, 3, 16, 'sand')]
    piece('sandbox_middle', sand, 'oak', False); save(ASSETS / 'models/item/sandbox_middle.json', {'parent': 'fotf:block/sandbox_middle'}); save(ASSETS / 'blockstates/sandbox_middle.json', {'variants': {'': turned('sandbox_middle', 0)}})


if __name__ == '__main__': main()
