import sys,pickle; sys.dont_write_bytecode=True; PK="C:/Users/Dylan/Documents/Minecraft server/pack/"; sys.path.insert(0,PK+"tools/reece")
import survey,numpy as np; from pathlib import Path
survey.WORLD=Path(PK+"../server/data/world"); w=survey.World()
X0,X1,Z0,Z1=3216,3680,-4304,-3968
top=np.empty((Z1-Z0,X1-X0),object); H=np.zeros(top.shape,np.int16); leaf=np.zeros(top.shape,bool); trunk=np.zeros(top.shape,bool)
skip=('leaves','air','_sign','vine')
for z in range(Z0,Z1):
    for x in range(X0,X1):
        for y in range(150,40,-1):
            s=w.section(x>>4,y>>4,z>>4)
            if s is None or s[0] is None: continue
            pal,ix,_=s; n=pal[ix[((y&15)<<8)|((z&15)<<4)|(x&15)]]["Name"]
            if n in survey.AIR: continue
            if 'leaves' in n: leaf[z-Z0,x-X0]=True; continue
            if 'vine' in n: continue
            top[z-Z0,x-X0]=n.split(':')[1]; H[z-Z0,x-X0]=y; break
pickle.dump((X0,Z0,top,H,leaf),open('town.pkl','wb'))
from collections import Counter; print(Counter(top.ravel()).most_common(90))
