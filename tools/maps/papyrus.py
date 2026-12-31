from px import *
from scipy import ndimage as nd
INKC=(74,46,24); RED=(142,44,28); PALE=(238,216,168); RIM=(232,208,156)
def sheet(h,w,seed=2):
    """papyrus: strips laid across and down, a frayed dark rim"""
    g=np.random.default_rng(seed); a=np.ones((h,w,3))*np.array([224,196,142.])
    def strips(n,m):
        v=np.zeros(n); i=0
        while i<n: l=g.integers(5,12); v[i:i+l]=g.normal(0,5.5); v[i:i+1]-=7; i+=l
        return v[:,None]+nd.gaussian_filter1d(g.normal(0,1,(n,m)),9,axis=1)*13
    a+=((strips(h,w)+strips(w,h).T)*.62)[...,None]*np.array([1,1.05,1.1]); s=nd.zoom(g.normal(0,1,(h//40+3,w//40+3)),40,order=3)[:h,:w]; a+=(np.round(s*2)/2*6)[...,None]; a+=g.normal(0,1.6,(h,w,1))
    yy,xx=np.mgrid[0:h,0:w]; e=np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy)); a*=(1-.30*np.round(np.clip(1-e/34,0,1)**2*8)/8)[...,None]; return a,g
def fray(a,g):
    h,w=a.shape[:2]
    for side in range(4):
        t=1
        for i in range(w if side<2 else h):
            if g.random()<.4: t=int(np.clip(t+g.integers(-1,2),0,3))
            for q in range(t+3):
                c=(40,25,13) if q<=t else (104,70,38) if q==t+1 else None
                if c is None: continue
                a[(q,i) if side==0 else (h-1-q,i) if side==1 else (i,q) if side==2 else (i,w-1-q)]=c
    return a
def wash(o,wa,p,keep=.40,lift=.40,coast=True):
    """colours as thin old inks on the papyrus p; the sea stays papyrus, darker along the shore"""
    l=(o@np.array([.35,.5,.15]))[...,None]; c=l+keep*(o-l); c=c+(255-c)*lift; land=p*c/np.array([222,226,232.])
    yy,xx=np.mgrid[0:wa.shape[0],0:wa.shape[1]]; d=nd.distance_transform_edt(wa)+((xx+yy)&1)*1.2; f=np.select([d<2.6,d<5,d<9,d<16],[.60,.70,.79,.86],.92); r=np.where((np.abs(nd.distance_transform_edt(wa)-12)<.5)|(np.abs(nd.distance_transform_edt(wa)-20)<.5),.93,1)
    sea=p*(f*r)[...,None]*np.array([1,.985,.95]); out=np.where(wa[...,None],sea,land)
    if coast: e=~wa&nd.binary_dilation(wa,structure=np.ones((3,3))); out[e]=np.array(INKC)*1.15
    return out
def border(P,M,x0,z0,B,step):
    """a ruled border with dark and light bars, `step` blocks each"""
    h,w=P.shape[:2]; i=np.array(INKC,float); a,b=M-7,M-2
    for q in (a,b,M-1): P[q,q:w-q]=P[h-1-q,q:w-q]=i; P[q:h-q,q]=P[q:h-q,w-1-q]=i
    for x in range(M,w-M):
        if int(((x-M)*B+x0)//step)%2==0: P[a+1:b,x]=P[h-b:h-1-a,x]=i
    for z in range(M,h-M):
        if int(((z-M)*B+z0)//step)%2==0: P[z,a+1:b]=P[z,w-b:w-1-a]=i
FILL=dict(o=INKC,l=(228,202,150),d=(172,136,88),g=(170,164,98),G=(128,122,66),p=(206,138,122),P=(166,96,84),r=(170,76,48),R=(126,50,32),t=(110,70,38),w=(240,222,180),k=(48,30,16),s=(188,170,136),S=(140,122,92),y=(214,170,80))
TREES={'fir':["...o...","..ogo..","..ogo..",".oggGo.","..ogo..",".oggGo.","oggGGGo",".ooooo.","...t..."],'round':["..ooo..",".oggGo.","oggggGo","ogggGGo",".ogGGo.","..ooo..","...t...","...t..."],'blossom':["..ooo..",".oppPo.","oppppPo","opppPPo",".opPPo.","..ooo..","...t...","...t..."],
 'pine':["..ooooo..",".ogggGGo.","ogggGGGGo",".oooooo..","...t.t...","....t....","....t...."],'palm':[".oo.oo..","oggoggo.","ogoGoGgo","o..t..Go","...t...o","...t....","..t.....","..t....."],'cactus':["..oo...","..oGo..","oooGo..","oGoGooo","ooGGoGo","..oGGoo","..oGo..","..oGo.."],'bamboo':[".o..o..",".g.og..",".go.g.o",".g..gog","og..g.g",".g..g.g",".g..g.g"]}
def peak(n,snow=False):
    """a mountain n pixels tall"""
    w=int(n*1.5)|1; a=np.full((n+1,w+2),'.',object); c=w//2+1; l=r=float(c)
    for y in range(n+1):
        i,j=int(round(l)),int(round(r)); m=int(c+math.sin(y*1.1+n)*1.2+y*.12)
        for x in range(i,j+1): a[y,x]='l' if x<=m else 'd'
        if y>2:
            for x in range(m+1,j):
                if (x-y*1)%4==0 and R.random()<.8: a[y,x]='S'
        if snow and y<n*.36:
            for x in range(i,j+1): a[y,x]='w' if x<=m else 's'
        a[y,i]='o'; a[y,j]='o'; 
        if 1<y<n*.8 and y%3!=0: a[y,min(m,j)]='o'
        l-=(w/2-.5)/n*R.uniform(.55,1.45); r+=(w/2-.5)/n*R.uniform(.55,1.45); l=max(l,0); r=min(r,w+1)
    return [''.join(q) for q in a]
VILLAGE=["....ooo.......",  "...orrRo.ooo..","..orrrrRorrRo.",".orrrrrrrrrRRo","..owwwwsorrrRo",".ooooowsowwws.","orrrRokwsowks.","rrrrrRowsowks.","owwwwso......."]
KEEP=["......RR......","......RRR.....","......t.......","o.o..o.o..o.o.","ooo.ooooo.ooo.","ows.owwso.ows.","owsoowwsoooks.","owwwwwwwwwwws.","owkwwwwwwwkws.","owwwwwkkwwwws.","owwwwkkkkwwws.","owwwwkkkkwwws.","ooooooooooooo."]
SPIRE=["...o...","..oro..","..orRo.",".orrRo.",".orrRRo","orrrRRo","ooooooo",".owwso.",".owkso.",".owwso.",".okwso.",".owwso.",".owkso.",".owkso.",".ooooo."]
GALLEON=["...........t......","..........rt......","..........Rt...t..",".....oooo..oooo.t.",".....owwwo.owwwot.","..o..owwwwoowwwwo.","..oo.owwwwoowwwwoo","..owoowwwo.owwwoto","..owwooooo.ooooot.","o......t....t...t.","to....ot....t..tto","ttttttttttttttttt.","otdtdtdtdtdtdtto..",".ottttttttttttto..","..oooooooooooo...."]
GUARD=["....o......o....","..o..oooooo..o..","...oGGGGGGGGo...","..oGgGGGGGgGGo..",".oGGGGwwwwGGGGo.","ooGgGwwkkwwGgGo.",".oGGGwwkkwwGGGoo",".oGGGGwwwwGGGGo.","..oGgGGGGGGgGo.o","...oGGGGGGGGo...","..o..oooooo..o..","....o......o...."]
def aged_pic(s,name,x,y,k=None):
    i=Image.open(T/(name+'.png')).convert('RGBA').crop((0,0,16,16)); a=np.asarray(i).astype(float).copy(); l=(a[...,:3]@np.array([.35,.5,.15]))[...,None]; a[...,:3]=(l+.55*(a[...,:3]-l))*np.array([1.05,.93,.74]); s.put(Image.fromarray(np.clip(a,0,255).astype(np.uint8)),x,y,k)
def old_rose(): 
    i=np.asarray(rose()).astype(float).copy(); l=(i[...,:3]@np.array([.35,.5,.15]))[...,None]; i[...,:3]=(l+.7*(i[...,:3]-l))*np.array([1.,.92,.76]); return Image.fromarray(np.clip(i,0,255).astype(np.uint8))
def scroll(s,x,y,w,h):
    """a sheet with rolled ends, middle x,y in map pixels"""
    a=np.zeros((h+6,w+12,4),np.uint8); c=lambda q:(*q,255); a[3:h+3,6:w+6]=c((236,214,164)); a[3,6:w+6]=a[h+2,6:w+6]=c(INKC); a[5,8:w+4]=a[h,8:w+4]=c((150,112,68))
    for e in (0,w+5): 
        a[0:h+6,e:e+7]=c((206,172,114)); a[0:h+6,e+4:e+6]=c((164,126,78)); a[0:h+6,e]=a[0:h+6,e+6]=c(INKC); a[0,e:e+7]=a[h+5,e:e+7]=c(INKC); a[2,e:e+7]=a[h+3,e:e+7]=c((120,82,46))
    s.put(Image.fromarray(a),x,y,shadow=False)
def say(s,t,x,y,k=None,col=INKC,turn=0,gap=1,rim=RIM,bold=False): s.words(t,x,y,k,col=col,back=0,turn=turn,outline=rim,gap=gap,bold=bold)
