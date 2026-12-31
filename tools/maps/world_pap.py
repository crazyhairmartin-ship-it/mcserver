from papyrus import *
M=19; S=480; w=S-2*M; X0,Z0,X1,Z1=332,-7130,6372,-1090; B=(X1-X0)/w; q=np.load('world_px.npz'); o,wa=q['o'],q['wa']; exec(open('world_px.py').read().split('g=np.random')[0].split('\n',1)[1]); wa=wt; lab,n=nd.label(wa); wa=wa&(np.bincount(lab.ravel())>45)[lab]
P,g=sheet(S,S); P[M:M+w,M:M+w]=wash(o,wa,P[M:M+w,M:M+w],keep=.30,lift=.62); border(P,M,X0,Z0,B,250); P=fray(P,g); s=Map(P,4)
at=lambda x,z:(M+(x-X0)/B,M+(z-Z0)/B)
MAGE=[q.replace('r','m').replace('R','M') for q in SPIRE]; FILL.update(m=(126,86,150),M=(86,54,112))
TOWN=[('Reece',3380,-4150,KEEP,-35,6),('Gloomlocke',4084,-4712,VILLAGE,8,10),('Dustown',3530,-4800,VILLAGE,2,10),('Skyloft',3390,-4450,VILLAGE,31,1),('Shadowbark',2790,-4370,VILLAGE,-8,9),('Jadecliff',2960,-4960,VILLAGE,-6,10),('Sword of God',3109,-4680,'diamond_sword',-20,15),
 ("Eagle's Perch",2420,-4740,VILLAGE,-12,10),('Stonepine',3581,-5342,VILLAGE,0,10),('Acacia Rise',4100,-4330,VILLAGE,12,10),("Enchanter's Tower",3530,-3905,MAGE,58,3),('Krarcark',2900,-3800,None,-30,2),('Deep Harbor',3150,-3690,'oak_boat',-38,3),('Gazelle Harbour',3680,-3560,VILLAGE,51,5),
 ('Thornscrub',2700,-3440,VILLAGE,-8,10),('Redrock Bastion',2393,-3045,SPIRE,0,13),('Sunwell',2495,-2580,VILLAGE,-2,10),('Sunbaked Reach',3060,-2500,VILLAGE,30,11),('Shitak-City',1118,-2170,VILLAGE,38,0),('Old Mine',2387,-5384,'iron_pickaxe',0,12),("Evoker's Keep",2231,-5075,SPIRE,-14,13),('Spider Isle',906,-1900,'spider_eye',-6,12)]
hold=np.zeros((S,S),bool)
def keepfree(x,y,a,b): hold[max(0,int(y-b/2)):int(y+b/2)+1,max(0,int(x-a/2)):int(x+a/2)+1]=True
for n,x,z,k,dx,dy in TOWN: p=at(x,z); keepfree(p[0],p[1],20,18); keepfree(p[0]+dx,p[1]+dy,text(n).shape[1]*(1.5 if n=='Reece' else 1)+3,12)
LANDS=[('The High Crags',1950,-5870,4,3),('The Unwalked North',4980,-6560,4,2),('Eastreach',5200,-5250,4,2)]
for t,x,z,k,gp in LANDS: p=at(x,z); keepfree(p[0],p[1],text(t,gp).shape[1]+5,13)
land=np.zeros((S,S),bool); land[M:M+w,M:M+w]=~wa; Hh=np.zeros((S,S)); Hh[M:M+w,M:M+w]=nd.gaussian_filter(h,1.5); Lv=np.zeros((S,S)); Lv[M:M+w,M:M+w]=nd.uniform_filter(lv,5); top=nd.maximum_filter(Hh,9)
def kind(n):
    if re.search('cherry|snowblossom|magnolia|jacaranda|orchard|lavender',n): return 'blossom'
    if 'bamboo' in n: return 'bamboo'
    if re.search('jungle|tropic|rainforest',n): return 'palm'
    if re.search('saguaro|desert|badlands|outback|dryland|wasteland',n): return 'cactus'
    if re.search('redwood|pine|taiga|fir_|conifer|spruce|snowy|blackwood',n) or n.endswith(':grove'): return 'fir'
    if re.search('mediterranean|savanna|scrub|shrub|baobab',n): return 'pine'
    return 'round'
G=[]; pts=[]; far=lambda x,y,r:all((x-a)**2+((y-b)*1.4)**2>((r+c)/2)**2 for a,b,c in pts)
def ok(x,y,a,b): x,y,a,b=map(int,(x,y,a,b)); return x-a>M and x+a<S-M and y-b>M and y<S-M-1 and land[y-3:y+1,x-a:x+a+1].all() and not hold[y-b:y+1,x-a:x+a+1].any()
cand=[(R.uniform(M,S-M),R.uniform(M,S-M)) for _ in range(40000)]
for x,y in cand:
    e=Hh[int(y),int(x)]
    if e<128 or top[int(y),int(x)]-e>16: continue
    n=int(np.clip((e-95)/7.2,8,22)*R.uniform(.85,1.1))
    if ok(x,y,n*.75,n) and far(x,y,n*1.45): pts.append((x,y,n*1.45)); G.append((y,x,peak(n,e>205)))
m=len(G)
for x,y in cand[::-1]:
    i,j=int(x)-M,int(y)-M; e=Hh[int(y),int(x)]; f=Lv[int(y),int(x)]; k=kind(bi[min(max(j,0),w-1),min(max(i,0),w-1)])
    if e>160 or (k!='cactus' and f<.10 and R.random()<.93): continue
    r=27 if k=='cactus' else 10.5+16*max(0,.42-f)
    if ok(x,y,4,8) and far(x,y,r): pts.append((x,y,r)); G.append((y,x,TREES[k]))
print(m,'mountains',len(G)-m,'trees')
for y,x,a in sorted(G,key=lambda g:g[0]): s.art(a,FILL,x,y-len(a)/2+.5,shadow=False)
for n,x,z,k,dx,dy in sorted(TOWN,key=lambda t:t[2]):
    p=at(x,z)
    if isinstance(k,str): aged_pic(s,k,*p)
    elif k: s.art(k,FILL,*p,shadow=False)
    else: s.art([".ooo.","owwso","owkso","owwso","okwso","owwso","ooooo"],FILL,*p,shadow=False)
for t,x,z,k,gp in LANDS: say(s,t,*at(x,z),k,gap=gp,col=(112,66,34))
for n,x,z,k,dx,dy in TOWN: p=at(x,z); say(s,n,p[0]+dx,p[1]+dy,6 if n=='Reece' else 4,col=RED if n=='Reece' else INKC,bold=n=='Reece')
SEA=(116,76,42); no=(212,182,126)
for t,x,z,k,gp,tn in [('The Western Deep',1000,-3130,4,2,90),('The Lantern Sea',3400,-2050,8,1,0),('Bay of Gulls',5130,-4330,4,4,0)]: say(s,t,*at(x,z),k,gap=gp,turn=tn,col=SEA,rim=no)
s.put(old_rose(),*at(5800,-3060),6,shadow=False)
for t,a,b in (('N',0,-1),('S',0,1),('W',-1,0),('E',1,0)): x,y=at(5800,-3060); say(s,t,x+a*31,y+b*31,4,rim=no)
s.art(GALLEON,FILL,*at(840,-4640),6,shadow=False); s.art([r[::-1] for r in GALLEON],FILL,*at(1720,-2560),6,shadow=False); s.art(GALLEON,FILL,*at(4330,-2870),4,shadow=False); s.art(GUARD,FILL,*at(690,-2620),4,shadow=False)
x,y=at(2790,-1430); scroll(s,x,y,214,34); say(s,'The Lands about Reece',x,y-6,6,rim=(236,214,164)); say(s,'from the High Crags to the Lantern Sea',x,y+9,3,rim=(236,214,164))
bx,by=at(3260,-1740); n=250/B; A=np.asarray(s.im).copy()
for i in range(4): a,b=int((bx+i*n)*4),int((bx+(i+1)*n)*4); A[int(by*4):int(by*4)+12,a:b]=INKC; 
for i in (1,3): a,b=int((bx+i*n)*4)+4,int((bx+(i+1)*n)*4)-4; A[int(by*4)+4:int(by*4)+8,a:b]=PALE
s.im=Image.fromarray(A); say(s,'1000 blocks',bx+2*n,by-6,3,rim=no)
for v in range(1000,6001,1000): 
    x=at(v,0)[0]; say(s,str(v),x,8,2,rim=None); say(s,str(v),x,S-9,2,rim=None)
for v in range(-7000,-1000,1000): y=at(0,v)[1]; say(s,str(v),8,y,2,turn=90,rim=None); say(s,str(v),S-9,y,2,turn=90,rim=None)
s.im.save('world_papyrus.png')
