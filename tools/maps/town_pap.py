import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'C:/Users/Dylan/Documents/Minecraft server/pack/tools/reece')
from papyrus import *; from addresses import STREETS
M=19; W_,H_=480,320; w,h=W_-2*M,H_-2*M; q=np.load('town_px.npz'); X0,Z0=3218,-4288; o,wa=q['o'][:h,:w],q['wa'][:h,:w]
P,g=sheet(H_,W_,5); lab,n=nd.label(wa); wa=wa&(np.bincount(lab.ravel())>60)[lab]
built,road,show=[q[k][:h,:w] for k in ('built','road','show')]
wood=show&~built; bare=wash(o,wa,P[M:M+h,M:M+w],keep=.30,lift=.62)
# houses: whole roofs only, a warm wash and an ink line round them
b=nd.binary_closing(built&~road,iterations=1)&~wa&~road; lab,n=nd.label(b); b=(np.bincount(lab.ravel())>=22)[lab]&b
ii=nd.distance_transform_edt(~(b&~show),return_distances=False,return_indices=True); o=np.where((b&show)[...,None],o[ii[0],ii[1]],o)
roof=wash(o,wa,P[M:M+h,M:M+w],keep=.50,lift=.40,coast=False); bare[b]=roof[b]; rim=~b&~wa&nd.binary_dilation(b); bare[rim]=bare[rim]*.45+np.array(INKC)*.55
P[M:M+h,M:M+w]=bare; roofs=b.copy(); border(P,M,X0,Z0,1,25); P=fray(P,g); s=Map(P,4); at=lambda x,z:(M+x-X0,M+z-Z0)
used=[]
def clear(b,pad=0): return all(b[2]+pad<=a[0] or b[0]-pad>=a[2] or b[3]+pad<=a[1] or b[1]-pad>=a[3] for a in used) and b[0]>=M and b[2]<=W_-M and b[1]>=M and b[3]<=H_-M
# numbers of the places, told in the key on the lake
KEY=[('Reece Castle',3374,-4092),('Reece Elementary',3406,-4131),('Market',3392,-4157),('The Copperpot',3471,-4112),('Great Forge',3379,-4176),('Sawmill',3347,-4164),("Miners' Guild",3413,-4186),('Weaving House',3430,-4185),('Manor',3431,-4206),('Vineyard',3448,-4196),("Mother Rue's Stump",3315,-4130),('Bakery',3426,-4144),
     ('Alchemist',3523,-4161),('Great Barn',3528,-4222),('Observatory',3590,-4166),('Furrow Farm',3585,-4144),('Sanctuary',3613,-4138),('Lake Villa',3491,-4114),('Docks',3418,-4042),('Hunting Lodge',3278,-4124),('Westridge Mines',3281,-4076),('Northwood Mines',3349,-4238),('Eastfield Mine',3556,-4247),('Deep Mine',3613,-4236)]
SQUARES=[('Library',3393,-4132),('Fountain Square',3372,-4130),('Playground',3400,-4120),('Tea Shop',3384,-4120),('Book Shop',3354,-4115),('Pet Shop',3361,-4100),('Ice Cream Shop',3386,-4071),('Wine Shop',3431,-4157),('Cheese Shop',3468,-4146),('Flower Shop',3481,-4122)]
LEGEND='legend' in sys.argv  # Dylan, 2027-01-01: "just street names and no legend"; `town_pap.py legend` numbers the places and explains them
if not LEGEND: KEY,SQUARES=[],[]
BARE='bare' in sys.argv  # and not even the street names
def tag(n,x,y):
    t=text(str(n)); k=3; tw=(t.shape[1]+4)*k; a=np.zeros((11,t.shape[1]+4,4),np.uint8); a[:]=(*INKC,255); a[1:-1,1:-1]=(244,224,178,255); a[2:10,2:-2][t]=(*RED,255); s.put(Image.fromarray(a),x,y,k,shadow=False); return tw/4,33/4
for i,(n,x,z) in enumerate(KEY+SQUARES): p=at(x,z); used.append((p[0]-6,p[1]-4.5,p[0]+6,p[1]+4.5))
TITLE=(84,46,112,38); used.append((410,238,460,300)); used.append((296,282,356,302))
if LEGEND: used+=[(18,246,200,302),(226,222,362,274)]
 
used.append((TITLE[0]-TITLE[2]/2-8,TITLE[1]-TITLE[3]/2-5,TITLE[0]+TITLE[2]/2+8,TITLE[1]+TITLE[3]/2+5))
# street names, each along its own street where nothing else is written: those with least room choose first
def legs(l): return sorted(((math.dist(a,b),a,b) for a,b in zip(l,l[1:])),reverse=True)
if BARE: STREETS={}
put,miss=[],[]; size=lambda n,k:(text(n).shape[1]+2)*k/4
def place(n,k,over=1.0,off=(0,),pad=.5):
    tw,th=size(n,k),8*k/4
    for d in off:
        for L,a,b in legs(STREETS[n]):
            if L*over<tw: continue
            flat=abs(b[0]-a[0])>abs(b[1]-a[1]); c=((a[0]+b[0])/2,(a[1]+b[1])/2); room=max(0,(L*over-tw)/2)
            for sh in sorted(np.arange(-room,room+.1,1),key=abs):
                x,y=at(c[0]+(sh if flat else d),c[1]+(d if flat else sh)); bx=(x-tw/2,y-th/2,x+tw/2,y+th/2) if flat else (x-th/2,y-tw/2,x+th/2,y+tw/2)
                if clear(bx,pad): used.append(bx); put.append((n,x,y,0 if flat else 90,k)); return True
    return False
FIX={'Fountain Street':(3382.5,-4146,0,2),'Garden Street':(3459,-4155,0,2),'Copperpot Lane':(3476,-4131,1,2),'Dock Lane':(3406,-4051,0,2),'High Street':(3496,-4167,1,3),'Merchant Row':(3423,-4151.5,1,2),'Carter Street':(3483,-4140,1,2),'Manor Row':(3440,-4175,0,2)}
if BARE: FIX={}
for n,(x,z,f,k) in FIX.items():
    x,y=at(x,z); a,b=size(n,k)/2,k; used.append((x-a,y-b,x+a,y+b) if f else (x-b,y-a,x+b,y+a)); put.append((n,x,y,0 if f else 90,k))
big=[n for n in STREETS if n not in FIX and legs(STREETS[n])[0][0]-size(n,3)>34]; small=[n for n in STREETS if n not in big and n not in FIX]
for n in sorted(small,key=lambda n:legs(STREETS[n])[0][0]-size(n,2)): miss+=[] if place(n,2,1.05) else [n]
miss=[n for n in miss if not (place(n,2,1.3) or place(n,2,1.3,(0,2,-2,3,-3,4,-4)) or place(n,2,2.3,(0,2,-2,3,-3,4,-4,5,-5),0))]
for n in sorted(big,key=lambda n:legs(STREETS[n])[0][0]-size(n,3)): 
    if not (place(n,3) or place(n,2) or place(n,2,1.2,(0,2,-2,3,-3,4,-4))): miss.append(n)
print('streets named',len(put),'of',len(STREETS),'small',[p[0] for p in put if p[4]==2],'not',miss)
PLAIN='plain' in sys.argv  # without the watchtowers; town_px.py takes the same word
# little trees in the woods, clear of houses, streets and names
block=np.zeros((H_,W_),bool); block[M:M+h,M:M+w]=nd.binary_dilation(roofs|wa,iterations=1)|road
for u in used: block[max(0,int(u[1])-1):int(u[3])+2,max(0,int(u[0])-1):int(u[2])+2]=True
for x,z in () if PLAIN else ((3297,-4161),(3368,-4257),(3443,-4270),(3594,-4070),(3241,-4089),(3652,-4116)): x,y=map(int,at(x,z)); block[max(0,y-14):y+8,x-6:x+7]=True
for x0_,y0_,x1_,y1_ in ((20,22,150,70),(408,238,462,302),(296,282,356,302),*([(18,240,204,302)] if LEGEND else [])): block[y0_:y1_,x0_:x1_]=True
wd=np.zeros((H_,W_)); wd[M:M+h,M:M+w]=nd.uniform_filter(show.astype(float),9); G=[]
for _ in range(9000):
    x,y=R.randrange(M+5,W_-M-5),R.randrange(M+9,H_-M-2)
    if wd[y,x]<.5 or block[y-8:y+1,x-4:x+5].any() or any((x-a)**2+((y-c)*1.3)**2<(12+R.random()*3)**2 for c,a,_ in G): continue
    G.append((y,x,R.choice(['round','round','pine','fir'])))
for y,x,k in sorted(G): s.art(TREES[k],FILL,x,y-3.5,shadow=False)
print('trees',len(G))
for n,x,y,t,k in put: say(s,n,x+.5,y+.5,k,turn=t,rim=(240,220,174))
for i,(n,x,z) in enumerate(KEY+SQUARES): tag(i+1,*at(x,z))
for x,z in () if PLAIN else ((3297,-4161),(3368,-4257),(3443,-4270),(3538,-4284),(3594,-4070),(3241,-4089),(3652,-4116)):
    p=at(x,z); 
    if M+4<p[1]<H_-M: s.art([r for r in SPIRE],FILL,p[0],max(p[1]-3,M+8),3,shadow=False)
x,y,a,b=TITLE; scroll(s,x,y,a,b); rm=(236,214,164); say(s,'Reece',x,y-4,10,col=RED,rim=rm,bold=False); say(s,'by the lake' if BARE else 'and all its streets',x,y+12.5,3,rim=rm)
# the key
kx,ky,kw,kh=109,271,170,56
s.im.save('town_papyrus.png'); print('lake key',kx,ky)
c=3; rows=8
if LEGEND: scroll(s,kx,ky,kw,kh)
for i,(n,_,_) in enumerate(KEY):
    X=kx-kw/2+2+[0,56,114][i//rows]; Y=ky-kh/2+5.4+(i%rows)*6.4; t=f'{i+1} {n}'; L=text(t).shape[1]*2/4; say(s,str(i+1),X+3+0,Y,2,col=RED,rim=None); q=text(n).shape[1]*2/4; say(s,n,X+8+q/2,Y,2,rim=None)
# and the shops and squares, out on the lake
kx,ky,kw,kh=294,248,122,42
if LEGEND: scroll(s,kx,ky,kw,kh)
for i,(n,_,_) in enumerate(SQUARES):
    X=kx-kw/2+4+[0,62][i//5]; Y=ky-kh/2+8+(i%5)*6.6; say(s,str(len(KEY)+i+1),X+3,Y,2,col=RED,rim=None); q=text(n).shape[1]*2/4; say(s,n,X+8+q/2,Y,2,rim=None)
rx,ry=436,272; s.put(old_rose(),rx,ry-3,4,shadow=False)
for t,a,b in (('N',0,-1),('S',0,1),('W',-1,0),('E',1,0)): say(s,t,rx+a*21,ry-3+b*21,4)
bx,by=300,293; A=np.asarray(s.im).copy()
for i in range(4): A[int(by*4):int(by*4)+12,int((bx+i*12.5)*4):int((bx+(i+1)*12.5)*4)]=INKC
for i in (1,3): A[int(by*4)+4:int(by*4)+8,int((bx+i*12.5)*4)+4:int((bx+(i+1)*12.5)*4)-4]=PALE
s.im=Image.fromarray(A); say(s,'50 blocks',bx+25,by-6,3)
for v in range(3250,3651,50): say(s,str(v),at(v,0)[0],8,2,rim=None); say(s,str(v),at(v,0)[0],H_-9,2,rim=None)
for v in range(-4250,-4001,50): say(s,str(v),8,at(0,v)[1],2,turn=90,rim=None); say(s,str(v),W_-9,at(0,v)[1],2,turn=90,rim=None)
s.im.save('town_papyrus.png')
