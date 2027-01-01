"""Writes the pack's own emotes for Player Emotes (J): config/paxi/resourcepacks/reece-emotes.

An emote is a handful of poses in time. Hands and feet are given as places, and how the arm or leg is turned follows from those.
Limbs stay straight, as in the mod's own emotes: it can bend elbows and knees, but not the sleeves of 3D Skin Layers. Where a
hand should be nearer than an arm is long, the whole arm moves back or aside a little.
Dylan, 2027-01-01: "can we add more emotes too?", "I don't think they have knees and elbows".

 Places are in pixels as in Blockbench: x to the player's left, y up from the ground, z to the back; the torso's own space for
hands (shoulders at 22, chin at 24), the world for feet.

    python tools/emotes/emotes.py [preview.png]     # the second draws them all
"""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

PACK = Path(__file__).resolve().parents[2]
OUT = PACK / 'config/paxi/resourcepacks/reece-emotes'
NS, FOLDER = 'fotf', 'reece'

def rot(a):
    x, y, z = np.radians(a)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X

# the game's own space has y pointing down
F = np.diag([1, -1, 1])
def joint(parent, pivot, a=(0, 0, 0), pos=(0, 0, 0)):
    R, t = parent
    r = F @ rot(a) @ F
    p = np.array(pivot, float)
    return R @ r, R @ (p + np.array(pos, float) - r @ p) + t
def at(m, p): return m[0] @ np.array(p, float) + m[1]
ROOT = (np.eye(3), np.zeros(3))

LIMBS = {  # pivot, the joint halfway, its end
    'right_arm': ((-5, 22, 0), (-6, 18, 0), (-6, 13, 0)), 'left_arm': ((5, 22, 0), (6, 18, 0), (6, 13, 0)),
    'right_leg': ((-1.9, 12, 0), (-1.9, 6, 0), (-1.9, 0, 0)), 'left_leg': ((1.9, 12, 0), (1.9, 6, 0), (1.9, 0, 0)),
}
def reach(limb, target, hint, last):
    """Turn and shift (three each) that bring the limb's end to the target, its middle towards the hint."""
    pivot, mid, end = LIMBS[limb]
    arm = limb.endswith('arm')
    def off(v):
        up = joint(ROOT, pivot, v[:3], v[3:])
        return np.concatenate([(at(up, end) - target) * 3, (at(up, mid) - hint) * .25, (v[:3] - last[:3]) * .003, [v[1] * .006, v[2] * .004], v[3:] * (.3 if arm else (.5, .12, .3))])
    lo, hi = ([-200, -95, -95, -4, -3, -4], [70, 95, 95, 4, 3, 4]) if arm else ([-120, -50, -40, -2, -1, -5], [100, 50, 40, 2, 10, 5])
    best = min((least_squares(off, np.clip(s, np.array(lo) + .1, np.array(hi) - .1), bounds=(lo, hi)) for s in (last, np.array([-50., 0, 0, 0, 0, 0]))), key=lambda r: r.cost)
    return best.x, np.linalg.norm(at(joint(ROOT, pivot, best.x[:3], best.x[3:]), end) - target)

SIDE = {'R': -1, 'L': 1}
STAND = {'R': (-1.9, 0, 0), 'L': (1.9, 0, 0)}
HIP = ((6, 13.5, -1.5), (9, 19, 1.5))  # a hand there, and where the elbow is: for the left; mirrored for the right
def m(side, p): return np.array([abs(p[0]) * SIDE[side] if p[0] >= 0 else -abs(p[0]) * SIDE[side], p[1], p[2]], float)

def key(t, body=(0, 0, 0), up=0, back=0, torso=(0, 0, 0), head=(0, 0, 0), R=None, L=None, feet=None, lean=(0, 0, 0), sway=None):
    """R, L: None (hanging), 'hip', an angle triple ('a', x, y, z), or (hand, where the elbow would be) with x counted
    outwards from the middle. feet: places, or ('a', turn, shift)."""
    return dict(t=t, body=body, pos=(0, up, back), torso=torso, head=head, R=R, L=L, feet=feet, lean=lean, sway=sway or {})

def solve(keys):
    last = {k: np.zeros(6) for k in LIMBS}
    out = []
    for k in keys:
        b = joint(ROOT, (0, 12, 0), k['body'], k['pos'])
        p = {'body': (k['body'], k['pos']), 'torso': (k['torso'], k['lean']), 'head': (k['head'], None)}
        def put(limb, v, miss=0):
            if miss > 1.2: print(f'   {limb} at {k["t"]}: {miss:.1f} short')
            last[limb] = v; p[limb] = (v[:3], v[3:])
        fixed = lambda a: np.array((list(a[1:]) + [0] * 6)[:6], float)
        for s in 'RL':
            limb = {'R': 'right', 'L': 'left'}[s] + '_arm'
            a = HIP if k[s] == 'hip' else k[s]
            if a is None: put(limb, np.zeros(6))
            elif a[0] == 'a': put(limb, fixed(a))
            else: put(limb, *reach(limb, m(s, a[0]), m(s, a[1]), last[limb]))
            limb = limb.replace('arm', 'leg')
            a = (k['feet'] or {}).get(s, STAND[s])
            if a[0] == 'a': put(limb, fixed(a)); continue
            foot = np.linalg.inv(b[0]) @ (np.array(a, float) - b[1])
            if np.linalg.norm(foot - STAND[s]) < .1 or (k['pos'][1] > 0 and not k['feet']): put(limb, np.zeros(6))
            else: put(limb, *reach(limb, foot, (foot + np.array(LIMBS[limb][0])) / 2, last[limb]))
        out.append((k['t'], p, k['sway']))
    return out

SIT = dict(up=-10, feet={'R': (-4.5, 1.8, -11.5), 'L': (4.5, 1.8, -11.5)})
KNEEL = dict(up=-10, lean=(0, 1.8, 3.6), feet={'R': ('a', 0, 0, 0, -2.25, 10, -4), 'L': ('a', 90, 0, 0, .25, 0, -4)})  # as the mod's own
LUTE_R, LUTE_L = (-43, 0, -11), (-29, -23, -11)
MUG = 'brewery:beer_mug'
z = key(0)
# name: (loop, what it says in the list, options, poses); a sway moves a part of the last pose for as long as it is held
EMOTES = {
    'beckon': (True, 'Come Here', {}, [
        key(0, torso=(2, 0, 0), head=(-3, 0, 4), R=((5.5, 22.5, -8.5), (6, 18.5, -3)), L='hip'),
        key(.45, torso=(-2, 0, 0), head=(2, 0, 6), R=((4, 25, -3.5), (6, 19, -3.5)), L='hip'),
        key(1, torso=(2, 0, 0), head=(-3, 0, 4), R=((5.5, 22.5, -8.5), (6, 18.5, -3)), L='hip')]),
    'think': ('hold', 'Think', {}, [
        z, key(.5, torso=(3, 0, 0), head=(4, -8, 4), R=((2, 23.2, -6), (4.5, 18.5, -3)), L=((-.5, 17.5, -4.5), (7, 18, -1.5))),
        key(1, torso=(3, 0, 0), head=(-5, -12, 6), R=((2, 23.2, -6), (4.5, 18.5, -3)), L=((-.5, 17.5, -4.5), (7, 18, -1.5)), sway={'head': ((0, 50, 4), (1, 35, 6))})]),
    'point': ('hold', 'Point', {'look': True}, [
        z, key(.18, torso=(0, 6, 0), head=(2, 0, 0), R=((6, 20, -4), (7.5, 18.5, 1)), L='hip'),
        key(.4, torso=(4, -10, 0), head=(-3, 8, 0), R=('a', -94, 9, 0), L='hip', feet={'R': (-1.9, 0, -3), 'L': (1.9, 0, 1.5)}, up=-.3),
        key(.7, torso=(3, -8, 0), head=(-2, 6, 0), R=('a', -90, 8, 0), L='hip', feet={'R': (-1.9, 0, -3), 'L': (1.9, 0, 1.5)}, up=-.3)]),
    'warm_hands': ('hold', 'Warm Hands', {'look': True}, [
        z, key(.3, up=-4, torso=(14, 0, 0), head=(6, 0, 0), R=((4, 15, -6), (7, 18.5, -2)), L=((4, 15, -6), (7, 18.5, -2))),
        key(.7, **SIT, torso=(10, 0, 0), head=(4, 0, 0), R=((2.5, 17, -9), (6.5, 18.5, -2)), L=((2.5, 17, -9), (6.5, 18.5, -2))),
        key(1.1, **SIT, torso=(8, 0, 0), head=(2, 0, 0), R=((2.6, 18.5, -9.5), (6.5, 19, -2.5)), L=((2.6, 18.5, -9.5), (6.5, 19, -2.5)),
            sway={'right_arm': ((0, 200, 4),), 'left_arm': ((0, 200, -4),), 'torso': ((0, 60, 1.2),)})]),
    'doze': ('hold', 'Doze Off', {}, [
        z, key(.5, **SIT, torso=(8, 0, 0), head=(0, 0, 0), R=((4, 13.5, -5), (7, 18, .5)), L=((4, 13.5, -5), (7, 18, .5))),
        key(1.4, **SIT, torso=(10, 0, 0), head=(18, 0, 4), R=((4, 13.5, -5), (7, 18, .5)), L=((4, 13.5, -5), (7, 18, .5))),
        key(1.6, **SIT, torso=(9, 0, 0), head=(6, 0, 2), R=((4, 13.5, -5), (7, 18, .5)), L=((4, 13.5, -5), (7, 18, .5))),
        key(3, **SIT, torso=(14, 0, 2), head=(32, 0, 8), R=((4, 13.5, -5), (7, 18, .5)), L=((4, 13.5, -5), (7, 18, .5)), sway={'head': ((0, 70, 3),), 'torso': ((0, 70, 1.5),)})]),
    'curtsy': ('hold', 'Curtsy', {}, [
        z, key(.3, torso=(-2, 0, 0), head=(-3, 0, 0), R=((11, 15.5, -1), (9, 18.5, 0)), L=((11, 15.5, -1), (9, 18.5, 0))),
        key(.8, up=-3.6, torso=(12, 0, 0), head=(16, 0, 0), R=((12, 16.5, -1), (9, 19, 0)), L=((12, 16.5, -1), (9, 19, 0)), feet={'R': (1.5, 1, 6), 'L': (1.9, 0, -2)}),
        key(1.2, up=-4, torso=(14, 0, 0), head=(20, 0, 0), R=((12, 16.8, -1), (9, 19, 0)), L=((12, 16.8, -1), (9, 19, 0)), feet={'R': (1.5, 1, 6), 'L': (1.9, 0, -2)})]),
    'oath': ('hold', 'Swear an Oath', {}, [
        z, key(.35, up=-1.5, torso=(8, 0, 0), head=(4, 0, 0), L=((5, 14, -4), (7, 18, 0)), feet={'R': (-1.9, 0, 2), 'L': (1.9, 0, -5)}),
        key(.75, **KNEEL, torso=(8, 0, 0), head=(4, 0, 0), R=((3, 17, -6), (7, 18, -1)), L=((3.5, 14, -7), (7, 18, -1))),
        key(1.05, **KNEEL, torso=(5, 0, 0), head=(6, 0, 0), R=((-1, 19.5, -4.5), (6.5, 17.8, -2.5)), L=((3.5, 14, -7), (7, 18, -1))),
        key(1.6, **KNEEL, torso=(8, 0, 0), head=(20, 0, 0), R=((-1, 19.5, -4.5), (6.5, 17.8, -2.5)), L=((3.5, 14, -7), (7, 18, -1)), sway={'torso': ((0, 60, .8),)})]),
    'pray': ('hold', 'Pray', {}, [
        z, key(.5, torso=(2, 0, 0), head=(6, 0, 0), R=((2, 20, -6.5), (6.5, 18, -2)), L=((2, 20, -6.5), (6.5, 18, -2))),
        key(1.1, torso=(6, 0, 0), head=(24, 0, 0), R=((2, 21, -6), (6.5, 18, -2.5)), L=((2, 21, -6), (6.5, 18, -2.5)), sway={'head': ((0, 60, 1.5),), 'torso': ((0, 60, .8),)})]),
    'sword_salute': (False, 'Sword Salute', {'item': 'minecraft:iron_sword'}, [
        z, key(.35, torso=(-2, 0, 0), head=(-2, 0, 0), R=((1.5, 20.5, -8), (5, 18.5, -2.5))),
        key(.55, torso=(-3, 0, 0), head=(-3, 0, 0), R=((1, 22, -8), (5, 19, -3))),
        key(1.35, torso=(-3, 0, 0), head=(4, 0, 0), R=((1, 22, -8), (5, 19, -3))),
        key(1.7, torso=(2, 10, 0), head=(6, -6, 0), R=((13, 17, -5), (8.5, 19.5, -1))),
        key(2.1, torso=(2, 10, 0), head=(8, -6, 0), R=((13, 15.5, -5), (8.5, 19, -1))), key(2.6)]),
    'toast': (False, 'Raise a Mug', {'look': True, 'item': MUG, 'sound': {'id': 'minecraft:entity.villager.celebrate', 'volume': 0.6}}, [
        z, key(.25, torso=(3, 0, 0), head=(2, 0, 0), R=((5, 17.5, -8), (6.5, 18.5, -1.5)), L='hip'),
        key(.55, up=.4, torso=(-6, 0, -3), head=(-10, 0, 0), R=((7, 26.5, -8.4), (6.5, 23.8, -3.6)), L='hip'),
        key(.75, torso=(-4, 0, -2), head=(-8, 0, 0), R=((7, 25, -8.6), (6.5, 23.2, -3.9)), L='hip'),
        key(.95, torso=(-5, 0, -3), head=(-9, 0, 0), R=((7, 26.3, -8.4), (6.5, 23.8, -3.6)), L='hip'),
        key(1.5, torso=(-4, 0, -2), head=(-8, 0, 0), R=((7, 26, -8.5), (6.5, 23.6, -3.7)), L='hip'), key(2)]),
    'drink': (False, 'Drink Up', {'item': MUG, 'sound': {'id': 'minecraft:entity.generic.drink', 'volume': 0.6}}, [
        z, key(.3, torso=(2, 0, 0), head=(4, 0, 0), R=((5, 17.5, -8), (6.5, 18.5, -1.5))),
        key(.65, torso=(-3, 0, 0), head=(-8, 0, 0), R=((1.5, 24, -7.5), (6.5, 20.5, -3.8))),
        key(1.1, torso=(-6, 0, 0), head=(-20, 0, 0), R=((1.5, 25.5, -7), (7, 22, -3.8))),
        key(1.5, torso=(-7, 0, 0), head=(-24, 0, 0), R=((1.5, 26.2, -6.8), (7, 23, -3.8))),
        key(2, torso=(-8, 0, 0), head=(-28, 0, 0), R=((1.5, 26.8, -6.5), (7, 23.5, -3.5))),
        key(2.4, torso=(2, 0, 0), head=(6, 0, 0), R=((5, 17.5, -8), (6.5, 18.5, -1.5))), key(2.9)]),
    'play_lute': (True, 'Play the Lute', {'item': 'immersive_melodies:lute', 'sound': {'id': 'minecraft:block.note_block.guitar', 'volume': 0.5}}, [
        key(.25 * i, torso=(3, 4, (-2, 0, 2, 0)[i // 2 % 4]), head=(8, -8, (-5, 0, 5, 0)[i // 2 % 4]), up=(-.3, 0)[i % 2],
            R=('a', LUTE_R[0] + (5, -5)[i % 2], LUTE_R[1], LUTE_R[2]), L=('a', LUTE_L[0], LUTE_L[1] + (0, 8, 3, -6)[i // 2 % 4], LUTE_L[2])) for i in range(9)]),
    'read': ('hold', 'Read a Book', {'item': 'minecraft:book'}, [
        z, key(.5, torso=(2, 0, 0), head=(14, 0, 0), R=((2.2, 18, -8), (6.5, 18, -1.5)), L=((2.2, 18, -8), (6.5, 18, -1.5))),
        key(.9, torso=(4, 0, 0), head=(24, 0, 0), R=((2.2, 18.8, -7.8), (6.5, 18.2, -1.5)), L=((2.2, 18.8, -7.8), (6.5, 18.2, -1.5)), sway={'head': ((1, 90, 7), (0, 45, 2)), 'torso': ((0, 60, .8),)})]),
    'jig': (True, 'Jig', {}, [
        key(.2 * i, up=(-.6, 1.6)[i % 2], body=(0, 0, 0), torso=(0, (-8, 8)[i // 2 % 2] if i % 2 else 0, 0), head=(-3, 0, (-6, 6)[i // 2 % 2] if i % 2 else 0), R='hip', L='hip',
            feet=({'R': (-1.9, 0, 0), 'L': (1.9, 0, 0)} if i % 2 == 0 else ({'R': (-1.9, 1, .5), 'L': (1.9, 2.8, -7.5)}, {'R': (-1.9, 2.8, -7.5), 'L': (1.9, 1, .5)}, {'R': (-1.9, 1, .5), 'L': (-2.2, 3, -6)}, {'R': (2.2, 3, -6), 'L': (1.9, 1, .5)})[i // 2 % 4])) for i in range(9)]),
    'march': (True, 'March', {'look': True}, [
        key(.25 * i, up=(.3, -.2)[i % 2], torso=(-2, (5, 0, -5, 0)[i % 4], 0), head=(-2, (-5, 0, 5, 0)[i % 4], 0),
            R=('a', (-42, 0, 32, 0)[i % 4], 0, 3), L=('a', (32, 0, -42, 0)[i % 4], 0, -3),
            feet=({'L': (1.9, 2.8, -7)}, {}, {'R': (-1.9, 2.8, -7)}, {})[i % 4]) for i in range(5)]),
    'stretch': (False, 'Stretch', {}, [
        z, key(.4, up=-.5, torso=(6, 0, 0), head=(8, 0, 0), R=((3, 20, -7), (7, 18.5, -2)), L=((3, 20, -7), (7, 18.5, -2))),
        key(1, up=.6, torso=(-8, 0, 0), head=(-16, 0, 0), R=((6, 31.5, 0), (7.5, 26, 0)), L=((6, 31.5, 0), (7.5, 26, 0))),
        key(1.5, up=.8, torso=(-10, 0, 5), head=(-20, 0, 4), R=((8.5, 31, 1), (8, 26, 0)), L=((8.5, 31, 1), (8, 26, 0))),
        key(2, up=.6, torso=(-9, 0, -5), head=(-18, 0, -4), R=((8.5, 31, 1), (8, 26, 0)), L=((8.5, 31, 1), (8, 26, 0))),
        key(2.5, torso=(3, 0, 0), head=(4, 0, 0), R=((11, 17, -2), (8.5, 19, 0)), L=((11, 17, -2), (8.5, 19, 0))), key(2.9)]),
    # Dylan, 2027-01-01: "make some more girl emotes". 'sparks': when, what and where (head, torso, right_hand...)
    'blow_kiss': (False, 'Blow a Kiss', {'look': True, 'sparks': {.95: ('heart', 'right_hand'), 1.15: ('heart', 'right_hand')}}, [
        z, key(.35, torso=(2, 4, 0), head=(6, 4, 6), R=((1.5, 25, -6), (6, 21, -3)), L='hip'),
        key(.7, torso=(4, 4, 0), head=(8, 4, 8), R=((1.5, 25, -6), (6, 21, -3)), L='hip'),
        key(1, torso=(-3, -6, 0), head=(-6, 2, 8), R=((6, 24, -9.5), (6, 22, -4)), L='hip', feet={'R': (-1.9, 0, 0), 'L': (1.9, .5, 3)}),
        key(1.6, torso=(-3, -8, 0), head=(-5, 2, 10), R=((7.5, 23, -9), (6.5, 22, -4)), L='hip', feet={'R': (-1.9, 0, 0), 'L': (1.9, .5, 3)}), key(2.1)]),
    'heart_hands': ('hold', 'Big Heart', {'look': True, 'sparks': {.7: ('heart', 'head'), 1.3: ('heart', 'right_hand'), 1.9: ('heart', 'left_hand')}}, [
        z, key(.3, torso=(3, 0, 0), head=(4, 0, 0), R=((8, 20, -6), (7, 20, -3)), L=((8, 20, -6), (7, 20, -3))),
        key(.7, up=.5, torso=(-3, 0, 0), head=(-4, 0, 6), R=((2, 33.5, -1), (8.5, 28, -.5)), L=((2, 33.5, -1), (8.5, 28, -.5))),
        key(2, torso=(-2, 0, 0), head=(-2, 0, 6), R=((2, 33, -1), (8.5, 28, -.5)), L=((2, 33, -1), (8.5, 28, -.5)), sway={'torso': ((2, 150, 5),), 'head': ((2, 150, 5),)})]),
    'twirl': (True, 'Twirl', {'even': True}, [
        key(.2 * i, body=(0, 45 * i, 0), up=(.3, .9)[i % 2], torso=(-3, 0, 0), head=(-6, 0, 5), R=((12, 20, -1), (8.5, 21, 0)), L=((12, 20, -1), (8.5, 21, 0)),
            feet={'R': ('a', 0, 0, 4, 0, 0, 0), 'L': ('a', 14, 0, -4, 0, 0, 0)}) for i in range(9)]),
    'hair_flip': (False, 'Hair Flip', {}, [
        z, key(.35, torso=(3, 8, 3), head=(8, 14, 10), R=((5.8, 27, -2), (8.5, 23, -2)), L='hip'),
        key(.6, torso=(3, 8, 3), head=(8, 16, 12), R=((5.8, 27, -2), (8.5, 23, -2)), L='hip'),
        key(.85, torso=(-4, -8, -3), head=(-12, -22, -8), R=((12.5, 26, 2), (9, 24, .5)), L='hip'),
        key(1.3, torso=(-3, -6, -2), head=(-8, -18, -6), R=((11.5, 24, 3), (9, 23, 1)), L='hip'), key(1.8)]),
    'giggle': (True, 'Giggle', {'look': True}, [
        key(.15 * i, up=(0, .4)[i % 2], torso=((5, 2)[i % 2], 0, (1.5, -1.5)[i // 2 % 2]), head=((4, -2)[i % 2], 0, (7, 4)[i // 2 % 2]),
            R=((1.6, 25, -6), (6, 21, -3)), L=((-1, 17, -4.5), (7, 18, -1.5))) for i in range(9)]),
    'shy': ('hold', 'Shy', {}, [
        z, key(.5, torso=(4, 0, 0), head=(12, 0, 6), R=((1.8, 13.5, -5), (6, 17.5, -1)), L=((1.8, 13.5, -5), (6, 17.5, -1)), feet={'R': (-1.5, 0, 0), 'L': ('a', 5, -22, 0, 0, 0, 0)}),
        key(1, torso=(4, 0, 0), head=(18, 0, 9), R=((1.8, 13.5, -5), (6, 17.5, -1)), L=((1.8, 13.5, -5), (6, 17.5, -1)), feet={'R': (-1.5, 0, 0), 'L': ('a', 5, -22, 0, 0, 0, 0)},
            sway={'torso': ((1, 130, 14),), 'head': ((1, 65, 8),)})]),
    'strike_pose': ('hold', 'Strike a Pose', {'look': True}, [
        z, key(.25, torso=(3, 10, 0), head=(6, 0, 0), R=((8, 19, -3), (8, 20, -1)), L='hip'),
        key(.5, torso=(-4, -10, 7), head=(-6, 12, -12), R=((4.5, 30.5, 2), (10, 27, 1)), L='hip', feet={'R': (-1.5, 0, 0), 'L': (4.5, 0, -3)}),
        key(.9, torso=(-3, -8, 6), head=(-5, 10, -10), R=((4.5, 30, 2), (10, 27, 1)), L='hip', feet={'R': (-1.5, 0, 0), 'L': (4.5, 0, -3)}, sway={'torso': ((0, 90, 1),)})]),
    'give_flower': ('hold', 'Give a Flower', {'look': True, 'item': 'minecraft:poppy', 'sparks': {1: ('heart', 'right_hand')}}, [
        z, key(.35, torso=(2, 0, 0), head=(4, 0, 4), R=((3, 19, -6.5), (6.5, 18.5, -2)), L=((3, 13.5, 4), (7, 17.5, 1.5))),
        key(.8, torso=(10, -8, 0), head=(-4, 6, 8), R=((4.5, 21, -10), (6, 21.5, -4)), L=((3, 13.5, 4), (7, 17.5, 1.5)), feet={'R': (-1.9, 0, -3), 'L': (1.9, .5, 2)}, up=-.3),
        key(1.2, torso=(9, -8, 0), head=(-3, 6, 10), R=((4.5, 21, -10), (6, 21.5, -4)), L=((3, 13.5, 4), (7, 17.5, 1.5)), feet={'R': (-1.9, 0, -3), 'L': (1.9, .5, 2)}, up=-.3, sway={'head': ((2, 70, 4),)})]),
    'swoon': ('hold', 'Swoon', {'sparks': {.6: ('heart', 'head'), 1.2: ('heart', 'head')}}, [
        z, key(.5, torso=(-3, 0, 0), head=(-6, 0, 0), R=((4.6, 25, -5), (7, 20.5, -4)), L=((4.6, 25, -5), (7, 20.5, -4))),
        key(1.2, torso=(-5, 0, 0), head=(-10, 0, 6), R=((4.6, 25, -5), (7, 20.5, -4)), L=((4.6, 25, -5), (7, 20.5, -4)), sway={'torso': ((2, 90, 5),), 'head': ((2, 90, 6),)})]),
    'happy_hop': (True, 'Happy Hop', {'look': True}, [
        key(.15 * i, up=(0, 3.5)[i % 2], torso=((6, -3)[i % 2], 0, (0, 4, 0, -4)[i % 4]), head=((2, -8)[i % 2], 0, (0, 5, 0, -5)[i % 4]),
            R=((3, 20, -7), (7, 19, -3)) if i % 2 == 0 else ((8, 29.5, -4), (7.5, 25, -2)), L=((3, 20, -7), (7, 19, -3)) if i % 2 == 0 else ((8, 29.5, -4), (7.5, 25, -2)),
            feet=None if i % 2 == 0 else {'R': ('a', 18, 0, 3, 0, 0, 0), 'L': ('a', 18, 0, -3, 0, 0, 0)}) for i in range(5)]),
    'royal_wave': (True, 'Royal Wave', {'look': True}, [
        key(.4 * i, torso=(-2, 0, 0), head=(-5, (-5, 0, 5, 0)[i % 4], 3), R=('a', -168, (-22, 22)[i % 2], (-24, -14)[i % 2]), L=((1, 15.5, -4.5), (6.5, 17.5, -1.5))) for i in range(5)]),
    'loves_me': (True, 'Loves Me, Loves Me Not', {'item': 'minecraft:oxeye_daisy', 'sparks': {1.35: ('heart', 'right_hand')}}, [
        key(0, torso=(3, 0, 0), head=(16, 0, 7), R=((2.5, 19.5, -8), (6.5, 18.5, -2)), L=((1, 21, -7), (6.5, 19, -2.5))),
        key(.3, torso=(3, 0, 0), head=(17, 0, 7), R=((2.5, 19.5, -8), (6.5, 18.5, -2)), L=((1, 20.5, -7), (6.5, 19, -2.5))),
        key(.65, torso=(1, 4, 0), head=(6, 10, -5), R=((2.5, 19.5, -8), (6.5, 18.5, -2)), L=((9.5, 22, -6), (8, 21, -2))),
        key(1, torso=(3, 0, 0), head=(16, 0, -7), R=((2.5, 19.5, -8), (6.5, 18.5, -2)), L=((1, 21, -7), (6.5, 19, -2.5))),
        key(1.3, torso=(1, 4, 0), head=(4, 10, 6), R=((2.5, 19.5, -8), (6.5, 18.5, -2)), L=((9.5, 22, -6), (8, 21, -2))),
        key(1.7, torso=(3, 0, 0), head=(16, 0, 7), R=((2.5, 19.5, -8), (6.5, 18.5, -2)), L=((1, 21, -7), (6.5, 19, -2.5)))]),
}

def write():
    solved, anims, lang, options = {}, {}, {f'emote_pack.{FOLDER}': 'Reece', f'emote_pack.{FOLDER}.description': 'Tavern, court and street'}, {}
    for n, (name, (loop, title, opts, keys)) in enumerate(EMOTES.items()):
        print(name)
        poses = solved[name] = solve(keys)
        bones, opts = {}, dict(opts)
        sparks, mode = opts.pop('sparks', {}), 'linear' if opts.pop('even', False) else 'catmullrom'
        for i, (t, pose, sway) in enumerate(poses):
            for bone, (r, pos) in pose.items():
                r = [round(float(v), 2) for v in r]
                for axis, speed, much in sway.get(bone, ()): r[axis] = f'{r[axis]} + math.sin((query.life_time - {t}) * {speed}) * {much}'
                bones.setdefault(bone, {}).setdefault('rotation', {})[str(float(round(t, 3)))] = {'post': r, 'lerp_mode': mode}
                if pos is not None: bones[bone].setdefault('position', {})[str(float(round(t, 3)))] = {'post': [round(float(v), 2) for v in pos], 'lerp_mode': mode}
        for b in list(bones):
            for c in list(bones[b]):
                if all(not any(k['post']) for k in bones[b][c].values()): del bones[b][c]
            if not bones[b]: del bones[b]
        anims[name] = {'loop': {'hold': 'hold_on_last_frame'}.get(loop, loop), 'animation_length': round(keys[-1]['t'], 3), 'bones': bones}
        if sparks: anims[name]['particle_effects'] = {str(t): {'effect': f'minecraft:{what}', 'locator': where} for t, (what, where) in sparks.items()}
        options[name] = {'look': False, 'order': n, **opts}
        lang[f'emote.{NS}.{name}'] = title
    d = OUT / f'assets/{NS}/playeremotes/{FOLDER}'
    d.mkdir(parents=True, exist_ok=True)
    (OUT / f'assets/{NS}/lang').mkdir(parents=True, exist_ok=True)
    save = lambda p, o: p.write_text(json.dumps(o, indent=1, ensure_ascii=False) + '\n', encoding='utf8', newline='\n')
    save(OUT / 'pack.mcmeta', {'pack': {'pack_format': 15, 'description': 'Emotes for the tavern, court and streets of Reece'}})
    save(OUT / f'assets/{NS}/lang/en_us.json', lang)
    (d / 'emotes.json').write_text(json.dumps({'format_version': '1.8.0', 'animations': anims}, separators=(',', ':')) + '\n', encoding='utf8', newline='\n')
    save(d / 'pack.json', {'name': 'Reece', 'description': 'Tavern, court and street', 'author': 'FOTF', 'emotes': options})
    return solved

def preview(solved, to):
    from PIL import Image, ImageDraw
    W, H, n, k = 130, 150, 6, 3.3
    img = Image.new('RGB', (W * n * 2 + 90, H * len(solved)), (235, 235, 230)); d = ImageDraw.Draw(img)
    boxes = {'torso': ((-4, 12, -2), (4, 24, 2), (70, 120, 170)), 'head': ((-4, 24, -4), (4, 32, 4), (225, 180, 145))}
    for s, x in (('right', -1), ('left', 1)):
        c = (200, 120, 90) if x < 0 else (90, 160, 110)
        a = sorted((x * 4, x * 8)); l = sorted((0, x * 3.9))
        boxes[s + '_arm'] = ((a[0], 12, -2), (a[1], 24, 2), c)
        boxes[s + '_leg'] = ((l[0], 0, -2), (l[1], 12, 2), tuple(int(v * .6) for v in c))
    for row, (name, poses) in enumerate(solved.items()):
        d.text((4, row * H + 4), name, fill=(0, 0, 0))
        pick = [poses[round(i * (len(poses) - 1) / (n - 1))] for i in range(n)]
        for view, yaw in enumerate((-25, -80)):
            V = rot((0, yaw, 0))
            for col, (t, p, _) in enumerate(pick):
                g = lambda b: [v if v is not None else (0, 0, 0) for v in p[b]]
                M = {'body': joint(ROOT, (0, 12, 0), *g('body'))}
                M['torso'] = joint(M['body'], (0, 12, 0), *g('torso')); M['head'] = joint(M['torso'], (0, 24, 0), *g('head'))
                for l, (pv, _, _) in LIMBS.items():
                    M[l] = joint(M['torso' if 'arm' in l else 'body'], pv, *g(l))
                ox, oy = 90 + (view * n + col) * W + W / 2, row * H + H - 12
                faces = []
                for b, (lo, hi, c) in boxes.items():
                    pts = np.array([[(lo, hi)[i >> j & 1][j] for j in range(3)] for i in range(8)])
                    w = np.array([V @ at(M[b], q) for q in pts])
                    for ids, sh in (((0, 1, 3, 2), 1.0), ((4, 5, 7, 6), .75), ((0, 1, 5, 4), .6), ((2, 3, 7, 6), 1.1), ((0, 2, 6, 4), .85), ((1, 3, 7, 5), .85)):
                        q = w[list(ids)]; col2 = tuple(min(255, int(v * sh)) for v in c)
                        if b == 'head' and ids == (0, 1, 3, 2): col2 = (250, 220, 190)
                        faces.append((q[:, 2].mean(), q, col2))
                hand = M['right_arm']; fist = V @ at(hand, (-6, 13, -1)); tip = V @ at(hand, (-6, 13, -9))
                scr = lambda q: (ox + q[0] * k, oy - q[1] * k)
                for _, q, c in sorted(faces, key=lambda f: -f[0]): d.polygon([scr(v) for v in q], fill=c, outline=(40, 40, 40))
                if 'item' in EMOTES[name][2]: d.line([scr(fist), scr(tip)], fill=(230, 180, 0), width=4)
                d.line([(ox - 40, oy), (ox + 40, oy)], fill=(120, 120, 120))
    img.save(to)

if __name__ == '__main__':
    s = write()
    if len(sys.argv) > 1: preview(s, sys.argv[1])
