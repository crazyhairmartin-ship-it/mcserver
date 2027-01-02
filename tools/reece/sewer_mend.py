import re,sys,pickle,subprocess; sys.path.insert(0,'tools/reece'); import build_sewer as B
from collections import Counter
S=sys.argv[1]
def diff():
    B.rcon('server-mc-1',['save-all flush']); import time; time.sleep(4); subprocess.run([sys.executable,S+'/gridbig.py',S+'/after.pkl'],stdout=subprocess.DEVNULL)
    d=pickle.load(open(S+'/sewer.pkl','rb')); X0,Y0,Z0,G,N=pickle.load(open(S+'/after.pkl','rb')); c=Counter(); m={}
    laid=pickle.load(open(S+'/change.pkl','rb')); own=lambda w,b: re.search(r'gravel$|:sand$|water\[level=[1-9]',w.split('[')[0] if 'water' not in w else w) or 'waterlogged=true' in w and 'waterlogged=true' not in b  # never anything a person may have set: only falling and flowing things
    for (x,y,z),b in d['put'].items():
        if (x,y,z) not in laid or not own(N[G[y-Y0,z-Z0,x-X0]],b): continue
        w=N[G[y-Y0,z-Z0,x-X0]]; ws=w.split('[')[0].replace('minecraft:',''); bs=b.split('[')[0]
        if ws!=bs and not(bs=='chest'): c[bs,w]+=1; m[x,y,z]=b
        elif 'waterlogged=true' in w and 'waterlogged=true' not in b and bs!='water': c[b,w]+=1; m[x,y,z]=b
        elif bs=='water' and w!='minecraft:water[level=0]': c[b,w]+=1; m[x,y,z]=b
    for p in [p for p in m if d['put'][p].split('[')[0] in('air','light') and ('vine' in N[G[p[1]-Y0,p[2]-Z0,p[0]-X0]] or 'water[level=' in N[G[p[1]-Y0,p[2]-Z0,p[0]-X0]] and 'level=0' not in N[G[p[1]-Y0,p[2]-Z0,p[0]-X0]])]: m.pop(p)
    return m,c,d['nbt']
for n in range(4):
    m,c,nbt=diff(); print(n,len(m),c.most_common(6),list(m)[:3])
    if not m: break
    B.lay('server-mc-1',m,{p:v for p,v in nbt.items() if p in m})
