"""The sewers of Reece, as somebody who lives down there might have drawn them, with every way in.
    python tools/maps/sewer_map.py PLAN.pkl [CRYPT.pkl] GRID.pkl [full | wide]   (in the folder with tex/ and town_px.npz, like the other maps)
PLAN: what tools/reece/sewer.py wrote; GRID: what tools/reece/sewer_grid.py read from the world.
As a rule only the tunnels, the ways in and the names of places; full: the border, the lake, the streets, pictures, title, rose and numbers too; wide: 4 x 2 blocks.
The town is twice as wide as it is deep: on 3 x 2 it is drawn a little taller than it is, to fill the sheet."""
import sys, pickle; sys.dont_write_bytecode = True
from papyrus import *
FULL = 'full' in sys.argv; M = 19; W_, H_ = 480, 320; w, h = W_ - 2 * M, H_ - 2 * M; X0, Z0 = 3241, -4282
PW, PH = (640, 320) if 'wide' in sys.argv else (W_, H_)  # the sheet
# drawn: these x and z, over this much of the sheet
BX, BZ = (3285, 3664), (-4240, -4049); EX, EZ = (22, PW - 22), (24, PH - 24)
sx, sz = (1, 1) if FULL else ((EX[1] - EX[0]) / (BX[1] - BX[0]), (EZ[1] - EZ[0]) / (BZ[1] - BZ[0])); px0, pz0 = (M, M) if FULL else (EX[0] - (BX[0] - X0) * sx, EZ[0] - (BZ[0] - Z0) * sz)
*plans, grid = [a for a in sys.argv[1:] if a.endswith('.pkl')]; put = {}; [put.update(pickle.load(open(a, 'rb'))['put']) for a in plans]; gx, gy, gz, G_, N_ = pickle.load(open(grid, 'rb'))
air = np.array([n.split('[')[0].endswith(':air') or 'cave_air' in n or 'cobweb' in n for n in N_])
U = 4; rng = np.random.default_rng(11)
walk, wet, cave = [np.zeros((H_, W_), bool) for _ in range(3)]
cell = lambda x, z: (M + x - X0, M + z - Z0); at = lambda x, z: (px0 + (x - X0) * sx, pz0 + (z - Z0) * sz); ok = lambda a, b: M <= a < W_ - M and M <= b < H_ - M
low = {(x, z) for (x, y, z), b in put.items() if 52 <= y <= 54 and ('air' in b.split('[')[0] or b.split('[')[0] in ('moss_carpet', 'cobweb', 'redstone_wire'))} 
for x, z in low:
    a, b = cell(x, z)
    if ok(a, b): walk[b, a] = True
for (x, y, z), b in put.items():
    a, c = cell(x, z)
    if b.startswith('water') and y == 52 and ok(a, c): wet[c, a] = walk[c, a] = True
    if y in (55, 57, 59) and b == 'air' and (3500 <= x <= 3504 and -4124 <= z <= -4114 or 3410 <= x <= 3423 and -4071 <= z <= -4067) and ok(a, c): walk[c, a] = True  # the sloping pipes
# the caves they run into, near the tunnels only
open_ = air[G_[53 - gy]] | air[G_[55 - gy]] | air[G_[51 - gy]]; c = np.zeros((H_, W_), bool)
for j in range(open_.shape[0]):
    for i in np.where(open_[j])[0]:
        a, b = cell(i + gx, j + gz)
        if ok(a, b) and i + gx > 3560: c[b, a] = True
c &= ~walk; lab, n = nd.label(c | walk & False); near = nd.binary_dilation(walk, iterations=3); keep = [i for i in range(1, n + 1) if (near & (lab == i)).any() and (lab == i).sum() > 60]; cave = np.isin(lab, keep)
walk = nd.binary_closing(walk, iterations=1)
lab, n = nd.label(walk); walk &= (np.bincount(lab.ravel()) > 20)[lab]; wet &= walk  # a shaft by itself is only a speck
# by hand: everything a little crooked
yy, xx = np.mgrid[0:PH * U, 0:PW * U].astype(float); jig = lambda s, k: nd.zoom(rng.normal(0, 1, (PH * U // k + 4, PW * U // k + 4)), k, order=3)[:PH * U, :PW * U] * s
dx, dy = jig(3.2, 46) + jig(1.1, 9), jig(3.2, 46) + jig(1.1, 9)
big = lambda m: nd.gaussian_filter(nd.map_coordinates(nd.zoom(m.astype(float), 2, order=0), [2 * (((yy + dy) / U - pz0) / sz + M) - .5, 2 * (((xx + dx) / U - px0) / sx + M) - .5], order=1), 1.7) > .5
Wk, Wt, Cv = big(walk), big(wet), big(cave)
P, g = sheet(PH, PW, 9); FULL and border(P, M, X0, Z0, 1, 25); P = fray(P, g); s = Map(P, U); A = np.asarray(s.im).astype(float).copy(); ink = np.array(INKC, float)
# the town above, hardly there: the shore and the streets
q = np.load('town_px.npz'); ox, oz = 3218, -4288; shore, road = np.zeros((H_, W_), bool), np.zeros((H_, W_), bool)
for m, t in (('wa', shore), ('road', road)):
    v = q[m]
    for b in range(M, H_ - M):
        for a in range(M, W_ - M):
            i, j = a - M + X0 - ox, b - M + Z0 - oz
            if 0 <= j < v.shape[0] and 0 <= i < v.shape[1]: t[b, a] = v[j, i]
lab, n = nd.label(shore); shore = (np.bincount(lab.ravel()) > 300)[lab] & shore; Sh = big(shore); Rd = big(road)
if not FULL: Sh[:] = Rd[:] = False
d = nd.distance_transform_edt(Sh) if FULL else np.full(Sh.shape, 1e6); inside = np.zeros_like(Sh); inside[M * U:-M * U, M * U:-M * U] = True
A[Sh & inside] *= np.array([.93, .945, .93]); 
for k, v in ((1.5, .62), (14, .84), (26, .9)): A[(np.abs(d - k) < 1.3) & Sh & inside] *= v
A[Rd & inside & ~Wk] *= .955
# the caves: loose hatching
e = Cv & ~nd.binary_erosion(Cv, iterations=2); hat = ((xx + yy + dx * 2).astype(int) % 15 < 2) & Cv; A[Cv & ~Wk] *= .86; A[hat & ~Wk] = A[hat & ~Wk] * .6 + ink * .4; A[e & ~Wk] = A[e & ~Wk] * .35 + ink * .65
# the tunnels: pale walks, green water, a double ink line
A[Wk] = A[Wk] * .55 + np.array([246, 228, 186.]) * .45; green = np.array([112, 132, 74.]); A[Wt & Wk] = A[Wt & Wk] * .30 + green * .70
rip = ((xx * .6 + np.sin(yy / 5) * 3 + dx).astype(int) % 23 < 2) & Wt & Wk; A[rip] = A[rip] * .6 + np.array([74, 92, 48.]) * .4
thick = np.clip(2.1 + jig(.9, 24), 1.2, 3.6); out = nd.distance_transform_edt(~Wk); A[(out > 0) & (out <= thick)] = ink
A[(out > thick) & (out < 10) & (((xx - yy + dy * 2).astype(int) % 7) < 1)] *= .74  # earth, hatched along the walls
s.im = Image.fromarray(np.clip(A, 0, 255).astype(np.uint8)); rm = (236, 214, 164)
# pictures
SKULL = ["..wwwww..", ".wwwwwww.", "wwwwwwwww", "wkkwwwkkw", "wkkwwwkkw", "wwwwkwwww", ".wwwwwww.", "..wkwkw..", "..wkwkw.."]
GATOR = ["..............gg..", ".gg.........gggkg.", "ggggggggggggggggggg", ".gGGGGGGGGGGGwkwkwk", "..gg.gg....gg......"]
SPIDER = ["k..k...k..k", ".k..k.k..k.", "..kkkkkkk..", "kkkrkrkkkkk", "..kkkkkkk..", ".k.k...k.k.", "k..k...k..k"]
MUG = [".wwwww..", "ttttttt.", "tdtdtdtt", "tdtdtd.t", "tdtdtdtt", "ttttttt."]
BOAT = ["....t....", "....tww..", "....twww.", "....tww..", "t...t...t", "ttttttttt", ".ttttttt."]
TENT = ["....o.....", "...oro....", "..orrRo...", ".orrrRRo..", "orrrkRRRo.", "orrkkkRRo."]
GEM = [".ooooo.", "oyywyyo", "oyyyyyo", ".oyyyo.", "..oyo..", "...o..."]
def rimmed(rows, x, y, k=3): FULL and s.art(rows, {**FILL, 'k': (40, 26, 16), 'G': (84, 96, 52), 'g': (110, 124, 66)}, *at(x, z_(y)), k, shadow=True)
z_ = lambda v: v
for x, z in ((3305, -4112), (3418, -4205)): rimmed(SKULL, x, z)
rimmed(SPIDER, 3621, -4223, 3); rimmed(GATOR, 3290, -4131, 3); rimmed(GATOR, 3515, -4154, 3)
rimmed(MUG, 3379, -4077, 3); rimmed(GEM, 3400, -4099, 3); rimmed(BOAT, 3427, -4087, 3); rimmed(TENT, 3568, -4164, 4)
# names of what is down there
def name(t, x, z, k=3, col=INKC): say(s, t, *at(x, z), k, col=col, rim=rm)
for t, x, z in (('The Sink', 3568, -4151), ('Cistern', 3515, -4138), ('The Drowned Rat', 3352, -4062), ('Night Market', 3402, -4110), ('The Landing', 3456, -4077), ('Old Works', 3303, -4093), ('Old Graves', 3418, -4218), ('Webs', 3640, -4236)): name(t, x, z, 3)
# the ways up: a red cross where one leaves the sewer, not where one comes out above (Dylan, 2027-01-02), a number of steps of red ink to its name
# Dylan, 2027-01-01: real shop names, and plain names for the rest ("i dont like the nicknames")
WAYS = [('Main Dock', 3419, -4069, 3436, -4050), ('Open Drain', 3502, -4117, 3530, -4120), ('Dry Well', 3343, -4141, 3331, -4126), ('Well on Manor Row', 3435, -4146, 3437, -4128 + 2), ('Lake Bed', 3431, -4085, 3474, -4087), ('Old Statue', 3296, -4141, 3300, -4152),
        ('The Crooked Cork', 3429, -4152, 3425, -4180 + 2), ('The Copper Pot', 3474, -4123, 3488, -4108), ('Reece Library', 3384, -4130, 3399, -4119), ('Church Crypt', 3368, -4101, 3391, -4095), ("Hesk's Mill", 3433, -4091, 3468, -4097), ('The Great Barn', 3526, -4222, 3526, -4235), ('Ivy Moss', 3522, -4162, 3513, -4177), ('Reece Observatory', 3586, -4169, 3604, -4157), ('The Gorge', 3626, -4108, 3600, -4098), ('Ridge Cave', 3645, -4157, 3642, -4143)]
def on_tunnel(x, z):  # the nearest spot of what is drawn, a little in from its edge
    a, b = cell(x, z); deep = nd.binary_erosion(walk, iterations=1) | cave; js, is_ = np.where(deep); i = np.argmin((is_ - a) ** 2 + (js - b) ** 2); return x + int(is_[i]) - a, z + int(js[i]) - b
WAYS = [(t, *on_tunnel(x, z), lx, lz) for t, x, z, lx, lz in WAYS]; print([(t, x, z) for t, x, z, *_ in WAYS])
B = np.asarray(s.im).copy()
def stroke(B, a, b, col, r=2):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for i in range(n):
        x, y = a[0] + (b[0] - a[0]) * i / n + math.sin(i / 9) * 1.2, a[1] + (b[1] - a[1]) * i / n + math.cos(i / 11) * 1.2; B[int(y) - r + 1:int(y) + r, int(x) - r + 1:int(x) + r] = col
for t, x, z, lx, lz in WAYS:
    a, l = at(x, z), at(lx, lz); a = [v * U for v in a]; l = [v * U for v in l]; stroke(B, a, l, (150, 58, 40), 2)
for t, x, z, *_ in WAYS:
    a = [v * U for v in at(x, z)]
    for wid, col in ((6, rm), (3, RED)):
        for q_ in (1, -1): stroke(B, (a[0] - 11, a[1] - 11 * q_), (a[0] + 12, a[1] + 12 * q_), col, wid)
s.im = Image.fromarray(B)
for t, x, z, lx, lz in WAYS: say(s, t, *at(lx, lz), 3, col=RED, rim=rm)
# the title, the rose, and a word of advice
if FULL:
    scroll(s, 92, 43, 124, 38); say(s, 'Under Reece', 92, 39, 7, col=RED, rim=rm); say(s, 'and every way in', 92, 54, 3, rim=rm)
    rx, ry = 436, 274; s.put(old_rose(), rx, ry - 3, 4, shadow=False)
    for t, a, b in (('N', 0, -1), ('S', 0, 1), ('W', -1, 0), ('E', 1, 0)): say(s, t, rx + a * 21, ry - 3 + b * 21, 4)
    scroll(s, 318, 282, 120, 24); say(s, 'X  a way in, if you know it', 318, 278, 3, col=RED, rim=None); say(s, 'Touch what looks wrong.', 318, 286.5, 3, rim=None)
    for v in range(3250, 3680, 50): say(s, str(v), at(v, 0)[0], 8, 2, rim=None); say(s, str(v), at(v, 0)[0], H_ - 9, 2, rim=None)
    for v in range(-4250, -4001, 50): say(s, str(v), 8, at(0, v)[1], 2, turn=90, rim=None); say(s, str(v), W_ - 9, at(0, v)[1], 2, turn=90, rim=None)
s.im.save('sewer_papyrus_wide.png' if PW > W_ else 'sewer_papyrus.png'); print(s.im.size)
