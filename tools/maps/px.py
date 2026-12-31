"""Maps the way Minecraft draws them: its map colours and shading, its letters and item pictures."""
import numpy as np,math,random,re
from PIL import Image
from pathlib import Path
T=Path(__file__).parent/'tex'; R=random.Random(3)
C=dict(GRASS=0x7FB238,SAND=0xF7E9A3,WOOL=0xC7C7C7,FIRE=0xFF0000,ICE=0xA0A0FF,METAL=0xA7A7A7,PLANT=0x007C00,SNOW=0xFFFFFF,CLAY=0xA4A8B8,DIRT=0x976D4D,STONE=0x707070,WATER=0x4040FF,WOOD=0x8F7748,QUARTZ=0xFFFCF5,ORANGE=0xD87F33,LBLUE=0x6699D8,YELLOW=0xE5E533,LIME=0x7FCC19,PINK=0xF27FA5,GRAY=0x4C4C4C,LGRAY=0x999999,PURPLE=0x7F3FB2,BLUE=0x334CB2,BROWN=0x664C33,GREEN=0x667F33,RED=0x993333,BLACK=0x191919,GOLD=0xFAEE4D,PODZOL=0x815631,TPINK=0xA04D4E,TWHITE=0xD1B1A1,DEEP=0x646464)
C={k:np.array([v>>16,v>>8&255,v&255],float) for k,v in C.items()}
# -- letters
_A=np.asarray(Image.open(T/'ascii.png').convert('RGBA'))[...,3]>0
def glyph(c):
    if c==' ': return np.zeros((8,3),bool)
    i=ord(c); g=_A[i//16*8:i//16*8+8,i%16*8:i%16*8+8]; w=np.where(g.any(0))[0]; return g[:,:w[-1]+1]
def text(t,gap=1):
    P=[]
    for c in t: P+=[glyph(c),np.zeros((8,gap),bool)]
    return np.hstack(P[:-1])
class Map:
    """a grid of map pixels, drawn `up` times larger"""
    def __init__(s,a,up): s.im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).resize((a.shape[1]*up,a.shape[0]*up),Image.NEAREST).convert('RGB'); s.up=up; s.taken=[]
    def words(s,t,x,y,size=None,col=(255,255,255),back=.45,turn=0,outline=None,gap=1,bold=False):
        """middle at x,y in map pixels; size: picture pixels to a letter's pixel"""
        k=size or s.up; m=text(t,gap)
        if bold: m=np.hstack([m,np.zeros((8,1),bool)]); m[:,1:]|=m[:,:-1].copy()
        g=np.pad(m,((1,0),(1,1))) if back else np.pad(m,1); lo=np.zeros_like(g)
        if outline is not None: 
            for i in (-1,0,1):
                for j in (-1,0,1): lo|=np.roll(np.roll(g,i,0),j,1)
        if turn: g,lo=np.rot90(g,turn//90),np.rot90(lo,turn//90)
        g,lo=[np.kron(q,np.ones((k,k),bool)) for q in (g,lo)]; h,w=g.shape; X=round((x*s.up-w/2)/k)*k; Y=round((y*s.up-h/2)/k)*k
        a=np.asarray(s.im).copy(); X=min(max(X,0),a.shape[1]-w); Y=min(max(Y,0),a.shape[0]-h); r=a[Y:Y+h,X:X+w].astype(float)
        if back: r*=1-back
        if outline is not None: r[lo]=outline
        r[g]=col; a[Y:Y+h,X:X+w]=r; s.im=Image.fromarray(a); s.taken.append((X/s.up,Y/s.up,(X+w)/s.up,(Y+h)/s.up,t)); return s
    def pic(s,name,x,y,k=None,shadow=True):
        i=Image.open(T/(name+'.png')).convert('RGBA'); i=i.crop((0,0,i.width,i.width)); s.put(i,x,y,k,shadow)
    def put(s,i,x,y,k=None,shadow=True):
        k=k or s.up; i=i.resize((i.width*k,i.height*k),Image.NEAREST); X=round((x*s.up-i.width/2)/k)*k; Y=round((y*s.up-i.height/2)/k)*k
        if shadow:   # a dark rim, so that it stands out on any ground
            a=np.asarray(i)[...,3]>99; r=np.zeros_like(a); a=np.pad(a,k); r=a.copy()
            for d in (k,-k): r|=np.roll(a,d,0)|np.roll(a,d,1)
            o=np.zeros(r.shape+(4,),np.uint8); o[r]=(38,26,16,235); o=Image.fromarray(o); s.im.paste(o,(X-k,Y-k),o)
        s.im.paste(i,(X,Y),i)
    def art(s,rows,pal,x,y,k=None,shadow=True):
        w=max(map(len,rows)); a=np.zeros((len(rows),w,4),np.uint8)
        for j,r in enumerate(rows):
            for i,c in enumerate(r):
                if c in pal: a[j,i]=(*pal[c],255)
        s.put(Image.fromarray(a),x,y,k,shadow)
def shade(base,h,scale):
    """the game's own rule: brighter where the ground rises from the north, darker where it falls"""
    n=np.vstack([h[:1],h[:-1]]); yy,xx=np.mgrid[0:h.shape[0],0:h.shape[1]]; d=(h-n)*4/(scale+4)+(((xx+yy)&1)-.5)*.4
    return base*(np.where(d>.6,255,np.where(d<-.6,180,220))/255)[...,None]
def water(depth):
    yy,xx=np.mgrid[0:depth.shape[0],0:depth.shape[1]]; d=depth*.1+((xx+yy)&1)*.2; return C['WATER']*(np.where(d<.5,255,np.where(d>.9,180,220))/255)[...,None]
def paper(h,w,seed=2,m=14):
    """the map item's paper with a ragged rim; m: how wide it shows round the land"""
    bg=np.asarray(Image.open(T/'map_background.png').convert('RGBA')).astype(float); g=np.random.default_rng(seed); tile=bg[8:56,8:56,:3]; a=np.tile(tile,(h//48+1,w//48+1,1))[:h,:w].copy()
    a+=g.normal(0,3,(h,w,1)); dark=np.array([88,58,32.]); 
    for side in range(4):
        L=w if side<2 else h; t=0
        for i in range(L):
            if g.random()<.35: t=int(np.clip(t+g.integers(-1,2),0,2))
            for q in range(t+2):
                c=dark*.62 if q<t+1 else dark*1.35; p=(q,i) if side==0 else (h-1-q,i) if side==1 else (i,q) if side==2 else (i,w-1-q); a[p]=c
    a[m-1,m-1:w-m+1]=a[h-m,m-1:w-m+1]=dark; a[m-1:h-m+1,m-1]=a[m-1:h-m+1,w-m]=dark; return a
def aged(a,sea):
    """the same map in weathered ink"""
    l=(a@np.array([.35,.5,.15]))/255; l=np.clip((l-.12)/.75,0,1)[...,None]; land=np.array([112,76,42])*(1-l)+np.array([244,222,172])*l; w=(a[...,2:]/255-.6)/.4; wa=np.array([150,110,66])*(1-w)+np.array([186,146,96])*w; return np.where(sea[...,None],wa,land)
HOUSE=["...rrrr...","..rrrrrr..",".rrrrrrrr.","rrrrrrrrrr",".wwwwwwww.",".wbwddwbw.",".wwwddwww."]
CASTLE=["......r.......","......rr......","......p.......","g.g..g.g..g.g.","ggg..ggg..ggg.","ggg..ggg..ggg.","ggggggggggggg.","gkggggkgggkgg.","gggggkkkggggg.","gggggkkkggggg.","gggggkkkggggg."]
TOWER=["...r...","..rrr..",".rrrrr.","rrrrrrr",".sssss.",".ssksk.",".sssss.",".sksss.",".sssss.",".ssdss.",".ssdss."]
SHIP=[".......p......","...cccpccc....","...cccpcccc...","...cccpcccc...",".......p......","..ccccpcccccc.","..ccccpcccccc.","..ccccpccccc..",".......p......","bbbbbbbbbbbbbb",".bobobobobobb.","..bbbbbbbbbb.."]
SQUID=["....qqqq....","...qqqqqq...","...qwqqwq...","...qqqqqq...","...qqqqqq...","....qqqq....","..q.q..q.q..",".q..q..q..q.",".q.q....q.q.","..q.q..q.q.."]
PAL=dict(r=(178,64,42),w=(236,220,184),b=(96,160,214),d=(108,72,38),g=(158,158,158),k=(52,46,44),p=(94,64,36),s=(150,146,140),c=(244,240,226),o=(70,46,24),q=(58,92,132))
PAL['b']=(120,82,46)
def rose():
    n=33; a=np.zeros((n,n,4),np.uint8); c=n//2
    for y in range(n):
        for x in range(n):
            u,v=x-c,y-c; r=math.hypot(u,v); au,av=abs(u),abs(v)
            if 13.4<r<15: a[y,x]=(96,64,34,255)
            if au+av*.28<4.0 and av<=16 and au*4.2<16.5-av: a[y,x]=(206,58,42,255) if v<0 and u<=0 else (150,36,28,255) if v<0 else (238,228,200,255) if u<=0 else (176,160,130,255)
            elif av*4.2<16.5-au: a[y,x]=(238,228,200,255) if v<=0 else (176,160,130,255)
            elif abs(au-av)<=max(0,(9-(au+av)/2)*.35) and r<11.5: a[y,x]=(126,88,48,255) if (u*v>0)^(au>av) else (170,126,76,255)
    a[c-1:c+2,c-1:c+2]=(60,40,24,255); return Image.fromarray(a)
