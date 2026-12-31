from px import *
from scipy import ndimage as nd
M=19; S=480; w=S-2*M; X0,Z0,X1,Z1=332,-7130,6372,-1090; B=(X1-X0)/w
d=np.load('land.npz',allow_pickle=True); x0,z0=int(d['x0']),int(d['z0']); xs=((np.arange(w)+.5)*B+X0-x0).astype(int); zs=((np.arange(w)+.5)*B+Z0-z0).astype(int)
H=np.where(d['H']<-900,63,d['H']).astype(np.float32); bl=int(B); f=lambda a:nd.uniform_filter(a.astype(np.float32),bl)[np.ix_(zs,xs)]
h=f(H); wt=f(d['W'])>.5; dp=f(d['F']); lv=f(d['L']); names=d['names']; bi=names[d['B'][np.ix_(zs//4,xs//4)]]
sea=np.vectorize(lambda n:'ocean' in n)(bi); lab,n=nd.label(~wt); sz=np.bincount(lab.ravel()); oc=np.bincount(lab.ravel(),sea.ravel())/np.maximum(sz,1); k=(sz>28)&(oc<.6); k[0]=False; lone=~wt&~k[lab]; wt|=lone; dp[lone]=12
g=np.random.default_rng(6); r=g.random(h.shape); a=np.zeros((w,w,3))
for z in range(w):
    for x in range(w):
        n=bi[z,x].split(':')[1]; y=h[z,x]; c='GRASS'
        if re.search('snow|frozen|icy|jagged|cold_boreal',n): c='SNOW'
        elif re.search('desert|beach|dune|dryland',n): c='SAND'
        elif re.search('badlands|outback|saguaro|red',n) and 'redwood' not in n and 'wood' not in n: c='ORANGE'
        elif re.search('wasteland|savanna|scrub|shrub|steppe|prairie|golden|barley',n): c='SAND' if r[z,x]<.22 else 'GREEN' if r[z,x]<.55 else 'GRASS'
        elif re.search('volcan|spires',n): c='GRAY'
        elif re.search('peaks|crag|stony|mountains|cliffs|rocky|highland$|chalk',n): c='STONE'
        elif re.search('mushroom|mystic',n): c='PURPLE' if r[z,x]<.4 else 'GRASS'
        if y>150 and c in('GRASS','GREEN') and r[z,x]<(y-150)/90: c='STONE'
        if y>232 and c in('GRASS','STONE','GREEN'): c='SNOW' if r[z,x]<(y-226)/26 else 'STONE'
        if lv[z,x]>.18+r[z,x]*.45:
            c='PLANT'
            if re.search('cherry|snowblossom|magnolia',n): c='PINK'
            elif re.search('maple|autumn|golden|seasonal',n): c='ORANGE' if r[z,x]<.5 else 'RED'
            elif re.search('jacaranda|lavender',n): c='PURPLE'
        a[z,x]=C[c]
o=shade(a,h,B*.55); o=np.where(wt[...,None],water(np.where(sea,dp*.55,2)),o); np.savez('world_px.npz',o=o,wa=wt); P=paper(S,S,M,M); P[M:M+w,M:M+w]=o; Map(P,4).im.save('world_base.png')
