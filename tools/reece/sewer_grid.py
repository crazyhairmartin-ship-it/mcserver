"""Reads the blocks of Reece (x 3248-3680, y 16-96, z -4256..-4032) for sewer.py. First `save-all flush`, then from pack/:

    python tools/reece/sewer_grid.py GRID.pkl [WORLD_FOLDER]"""
import sys,pickle; sys.dont_write_bytecode=True; sys.path.insert(0,'tools/reece'); import survey,numpy as np; from pathlib import Path
survey.WORLD=Path(sys.argv[2] if len(sys.argv)>2 else '../server/data/world'); w=survey.World()
X0,X1,Y0,Y1,Z0,Z1=3248,3680,16,96,-4256,-4032
names=['minecraft:air']; ids={'minecraft:air':0}; G=np.zeros((Y1-Y0,Z1-Z0,X1-X0),np.uint16)
for cx in range(X0>>4,X1>>4):
    for cz in range(Z0>>4,Z1>>4):
        for cy in range(Y0>>4,Y1>>4):
            s=w.section(cx,cy,cz)
            if s is None or s[0] is None: continue
            pal,ix,_=s; m=[]
            for p in pal:
                n=p['Name']+(('['+','.join(f'{k}={v}' for k,v in sorted(p['Properties'].items()))+']') if p.get('Properties') else '')
                if n not in ids: ids[n]=len(names); names.append(n)
                m.append(ids[n])
            a=np.array(m,np.uint16)[np.array(ix)].reshape(16,16,16); G[cy*16-Y0:cy*16-Y0+16,cz*16-Z0:cz*16-Z0+16,cx*16-X0:cx*16-X0+16]=a
pickle.dump((X0,Y0,Z0,G,names),open(sys.argv[1],'wb')); print(G.shape,len(names))
