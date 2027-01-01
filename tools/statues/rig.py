"""A figure that can be posed, as a Minecraft block model. See make_statues.py for what is made with it.

A model's pieces may each be turned once, about one axis, by 22.5 or 45 degrees. So every part of the body points one of the six
ways first (that only swaps its sides round) and may then be turned a little. Measures are skin pixels, the figure looks north
(low z) and its right hand is at high x. A limb hangs down at rest.
"""
import math

WAYS = {"down": [], "fwd": [("x", 1)], "back": [("x", -1)], "up": [("x", 2)], "left": [("z", -1)], "right": [("z", 1)], "ahead": [("x", -1)]}
AXES = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}


def spin(p, axis, angle):
    a = math.radians(angle); c, s = math.cos(a), math.sin(a); x, y, z = p
    if axis == "x": return (x, y * c - z * s, y * s + z * c)
    if axis == "y": return (x * c + z * s, y, -x * s + z * c)
    return (x * c - y * s, x * s + y * c, z)


def quarters(p, way):
    for axis, n in way: p = spin(p, axis, 90 * n)
    return tuple(round(c, 5) for c in p)


def add(a, b): return tuple(i + j for i, j in zip(a, b))
def sub(a, b): return tuple(i - j for i, j in zip(a, b))


def corners(side, a, b):
    """the corners of that side in the order the game gives them its uv: top left, bottom left, bottom right, top right"""
    (x0, y0, z0), (x1, y1, z1) = a, b
    return {"north": [(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)], "south": [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)],
            "east": [(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)], "west": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            "up": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], "down": [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]}[side]


def face(uv):
    """uv of the four corners -> the rectangle and the quarter turn that give them"""
    for r in range(4):
        c = [uv[(i - r) % 4] for i in range(4)]
        if c[0][0] == c[1][0] and c[2][0] == c[3][0] and c[0][1] == c[3][1] and c[1][1] == c[2][1]:
            return {"uv": [round(v, 4) for v in (*c[0], *c[2])], **({"rotation": 90 * r} if r else {})}
    raise ValueError(uv)


class Piece:
    """a box with, for each side, the uv of its four corners"""
    def __init__(self, low, high, uv, tex="#skin", turn=None):
        self.low, self.high, self.uv, self.tex, self.turn = tuple(low), tuple(high), uv, tex, turn

    def moved(self, joint, way, to, turn=None):
        """turned by quarters about the joint, and the joint brought to `to`"""
        def go(p): return add(quarters(sub(p, joint), way), to)
        a, b = go(self.low), go(self.high)
        low, high = tuple(map(min, a, b)), tuple(map(max, a, b))
        uv = {}
        near = lambda p, q: all(abs(i - j) < 1e-3 for i, j in zip(p, q))
        old = [(frozenset(range(4)), [go(c) for c in corners(s, self.low, self.high)], self.uv[s]) for s in self.uv]
        for side in ("north", "south", "east", "west", "up", "down"):
            want = corners(side, low, high)
            for _, at, tx in old:
                if all(any(near(p, q) for q in at) for p in want):
                    uv[side] = [tx[next(i for i, q in enumerate(at) if near(p, q))] for p in want]
        own = self.turn
        if own and not turn: # its own slant comes along
            axis, angle, origin = own
            v = quarters(AXES[axis], way); k = max(range(3), key=lambda i: abs(v[i]))
            turn = ("xyz"[k], angle * (1 if v[k] > 0 else -1), go(origin))
        elif turn: turn = (turn[0], turn[1], to)
        return Piece(low, high, uv, self.tex, turn)

    def element(self, scale):
        def put(p): return [round(8 + (p[0] - 8) * scale, 3), round(p[1] * scale, 3), round(8 + (p[2] - 8) * scale, 3)]
        e = {"from": put(self.low), "to": put(self.high), "faces": {s: {**face(u), "texture": self.tex} for s, u in self.uv.items()}}
        assert all(-16 <= c <= 32 for c in e["from"] + e["to"]), ("too far out", e["from"], e["to"])
        if self.turn and self.turn[1]: e["rotation"] = {"origin": put(self.turn[2]), "axis": self.turn[0], "angle": self.turn[1]}
        return e


JOINTS = {"torso": (8, 12, 8), "head": (8, 24, 8), "ra": (14, 22, 8), "la": (2, 22, 8), "ra2": (14, 18, 8), "la2": (2, 18, 8),
          "rl": (10, 12, 8), "ll": (6, 12, 8), "rl2": (10, 6, 8), "ll2": (6, 6, 8)}
HAND = -5.2  # from the elbow


def part(spec, side):
    """'fwd', or ('fwd', axis, angle, shift): about y and z a turn is towards the middle for 'fwd' and 'up', outwards for a hanging one, on either side"""
    if isinstance(spec, str): spec = (spec,)
    way, axis, angle, shift = (*spec, None, 0, (0, 0, 0))[:4] if len(spec) in (1, 4) else (*spec[:3], (0, 0, 0))
    if axis in ("y", "z"): angle *= side
    if way in ("in", "out"): way = {("in", 1): "left", ("out", 1): "right", ("in", -1): "right", ("out", -1): "left"}[way, side]
    return WAYS[way], (axis, angle) if angle else None, (shift[0] * side, *shift[1:])


def posed(figure, pose, props):
    """the pieces of the figure, and of what it holds, in this pose"""
    out, hip = [], pose.get("hip", (0, 0, 0))
    def turned(v, turn): return spin(v, *turn) if turn else v
    def place(name, way, at, turn): out.extend(p.moved(JOINTS[name], way, at, turn) for p in figure[name])
    bend = pose.get("torso"); base = add(JOINTS["torso"], hip)
    place("torso", [], base, bend)
    follow = lambda name: add(base, turned(sub(JOINTS[name], JOINTS["torso"]), bend))
    place("head", [], follow("head"), pose.get("head", bend))
    hands = {}
    for limb, side in (("ra", 1), ("la", -1), ("rl", 1), ("ll", -1)):
        upper, lower = pose.get(limb, ("down", "down"))
        way, turn, shift = part(upper, side)
        at = add(follow(limb) if limb[1] == "a" else add(JOINTS[limb], hip), shift)
        place(limb, way, at, turn)
        joint = add(at, turned(quarters(sub(JOINTS[limb + "2"], JOINTS[limb]), way), turn))
        way2, turn2, shift2 = part(lower, side)
        at2 = add(joint, shift2)
        place(limb + "2", way2, at2, turn2)
        if way2 != way and not any(shift2): out.extend(p.moved(JOINTS[limb + "2"], way2, at2, turn2) for p in figure[limb + "-joint"])
        if limb[1] == "l" and way: out.extend(p.moved(JOINTS[limb + "2"], way, at, turn) for p in figure[limb + "-joint"])
        if limb[1] == "a": hands[limb[0]] = add(at2, turned(quarters((0, HAND, 0), way2), turn2))
    hands["both"] = tuple((a + b) / 2 for a, b in zip(hands["r"], hands["l"]))
    for prop in pose.get("props", []):
        name, where, *rest = prop
        way, turn, shift = (*rest, *("down", None, (0, 0, 0))[len(rest):])
        at = hands[where] if isinstance(where, str) else where
        if name in ON_GROUND: at = (at[0], 0, at[2])
        at = add(at, shift)
        out.extend(p.moved((0, 0, 0), WAYS[way], at, turn) for p in props[name])
    if pose.get("lying"): # on the back, the feet to the front
        flat = []
        for p in out:
            q = p.moved((0, 0, 0), WAYS["fwd"], (0, 12.4, -9))
            flat.append(q)
        out = flat
    return out


ON_GROUND = {"spear", "staff", "hayfork", "banner", "swordrest"}
