"""Reads heights, water, leaves, biomes and how long players have been there from the saved region files (read only)."""
import os,sys,struct,zlib,gzip,pickle
import numpy as np
from multiprocessing import Pool
R="C:/Users/Dylan/Documents/Minecraft server/server/data/world/region"
RX0,RX1,RZ0,RZ1=-1,13,-16,-1   # regions
def longs(b,name):
    k=b'\x0c'+struct.pack('>H',len(name))+name; i=b.find(k)
    if i<0: return None
    i+=len(k); n=struct.unpack('>i',b[i:i+4])[0]; return np.frombuffer(b,'>u8',n,i+4)
def heights(b,name):
    a=longs(b,name)
    if a is None or len(a)!=37: return None
    a=a.astype(np.uint64); out=np.empty(256,np.int32)
    idx=np.arange(256); return ((a[idx//7]>>(idx%7*9).astype(np.uint64))&np.uint64(511)).astype(np.int32).reshape(16,16)-64
def biomes(b):
    """biome compounds in section order -> list of (palette, data)"""
    out=[]; i=0; key=b'\x0a\x00\x06biomes'
    while True:
        i=b.find(key,i)
        if i<0: return out
        i+=len(key); pal=None; data=None
        while b[i]!=0:
            t=b[i]; n=struct.unpack('>H',b[i+1:i+3])[0]; nm=b[i+3:i+3+n]; i+=3+n
            if t==9:
                m=struct.unpack('>i',b[i+1:i+5])[0]; i+=5; pal=[]
                for _ in range(m):
                    l=struct.unpack('>H',b[i:i+2])[0]; pal.append(b[i+2:i+2+l].decode()); i+=2+l
            elif t==12:
                m=struct.unpack('>i',b[i:i+4])[0]; data=np.frombuffer(b,'>u8',m,i+4); i+=4+8*m
            else: raise ValueError(t)
        out.append((pal,data))
def region(a):
    rx,rz=a; p=f"{R}/r.{rx}.{rz}.mca"; 
    H=np.full((512,512),-999,np.int16); W=np.zeros((512,512),bool); L=np.zeros((512,512),bool); F=np.zeros((512,512),np.int8); B=np.zeros((128,128),object); I=np.zeros((32,32),np.int64); B[:]=''
    if not os.path.exists(p) or os.path.getsize(p)<8192: return a,H,W,L,B,I,F
    f=open(p,'rb').read(); bad=0
    for c in range(1024):
        o=int.from_bytes(f[c*4:c*4+3],'big')*4096
        if not o: continue
        try:
            n=struct.unpack('>i',f[o:o+4])[0]; k=f[o+4]; d=f[o+5:o+4+n]; b=zlib.decompress(d) if k==2 else gzip.decompress(d) if k==1 else d
        except Exception: bad+=1; continue
        mb,ofl,nl=heights(b,b'MOTION_BLOCKING'),heights(b,b'OCEAN_FLOOR'),heights(b,b'MOTION_BLOCKING_NO_LEAVES')
        if mb is None or ofl is None or nl is None: continue
        x,z=c%32,c//32; s=np.s_[z*16:z*16+16,x*16:x*16+16]
        H[s]=nl-1; F[s]=np.clip(mb-ofl,0,127); W[s]=mb>ofl; L[s]=mb>nl
        j=b.find(b'\x04\x00\x0dInhabitedTime'); I[z,x]=struct.unpack('>q',b[j+16:j+24])[0] if j>=0 else 0
        bs=biomes(b); y=int(np.median(nl))-1; sec=min(max((y+64)//16,0),len(bs)-1)
        if bs:
            pal,data=bs[sec]; yy=(y+64)%16//4
            for q in range(16):
                if data is None or len(pal)==1: v=pal[0]
                else:
                    bits=max(1,(len(pal)-1).bit_length()); per=64//bits; t=yy*16+q; v=pal[(int(data[t//per])>>(t%per*bits))&((1<<bits)-1)]
                B[z*4+q//4,x*4+q%4]=v
    return a,H,W,L,B,I,F
if __name__=='__main__':
    rs=[(x,z) for z in range(RZ0,RZ1) for x in range(RX0,RX1)]; w,h=(RX1-RX0),(RZ1-RZ0)
    H=np.full((h*512,w*512),-999,np.int16); W=np.zeros_like(H,bool); L=W.copy(); I=np.zeros((h*32,w*32),np.int64); F=np.zeros_like(H,np.int8); B=np.empty((h*128,w*128),object)
    with Pool(6) as p:
        for (x,z),a,b,c,d,e,g in p.imap_unordered(region,rs):
            i,j=z-RZ0,x-RX0; s=np.s_[i*512:i*512+512,j*512:j*512+512]; H[s]=a; W[s]=b; L[s]=c; F[s]=g; B[i*128:i*128+128,j*128:j*128+128]=d; I[i*32:i*32+32,j*32:j*32+32]=e
    names=sorted(set(B.ravel())); ix={n:k for k,n in enumerate(names)}; Bi=np.vectorize(ix.get)(B).astype(np.int16)
    np.savez_compressed('land.npz',H=H,F=F,W=W,L=L,I=I,B=Bi,names=np.array(names),x0=RX0*512,z0=RZ0*512)
    print(H.shape,'filled',(H>-999).mean(),'water',W.mean()); u,n=np.unique(Bi,return_counts=True)
    for a,b in sorted(zip(n,u),reverse=True): print(names[b],round(a/Bi.size*100,2))
