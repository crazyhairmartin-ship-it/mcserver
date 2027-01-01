import pickle,re,sys
from px import *
X0,Z0,top,H,leaf=pickle.load(open('town.pkl','rb')); 
TOWERS=((3297,-4161),(3368,-4257),(3443,-4270),(3538,-4284),(3594,-4070),(3241,-4089),(3652,-4116))
if 'plain' in sys.argv:  # without the watchtowers and the street lights: what stands next to them goes on there
    from scipy import ndimage as nd
    is_=lambda p: np.array([[bool(q and re.search(p,q)) for q in r] for r in top])
    lamp=is_('lantern|lightning_rod'); gone=lamp|(is_('fence$|_wall$|chain|trapdoor')&nd.binary_dilation(lamp,iterations=3))
    for x,z in TOWERS:
        b=np.zeros(top.shape,bool); b[max(0,z-Z0-8):z-Z0+6,max(0,x-X0-5):x-X0+6]=True; gone|=nd.binary_dilation(b&is_('^brick_|stone_brick|cracked|ladder|red_wall|banner|lantern'),iterations=1)&b
    i,j=nd.distance_transform_edt(gone,return_distances=False,return_indices=True); top,H,leaf=top[i,j],H[i,j],leaf[i,j]; print('left out',gone.sum())
M=14; W_,H_=480,320; x0,z0=3214+4,-4288
w,h=W_-2*M,H_-2*M; c=np.s_[z0-Z0:z0-Z0+h,x0-X0:x0-X0+w]; t=top[c]; hh=H[c].astype(float); lf=leaf[c]; print(t.shape,'x',x0,x0+w,'z',z0,z0+h)
RULES=[('water|seagrass|kelp|lily_pad|waterdrop','WATER'),('grass_block|^grass$|medium_grass|tall_grass|fern|bush|clover|petals|azalea$|sprout|shrub|dandelion|poppy|daisy|bluet|allium|tulip|peony|lilac|flower|rose|buttercup|wild_|moss_c|nettle|lily|ribwort|violet','GRASS'),('desert_grass|sand|beach|tent.*brown','SAND'),
 ('podzol','PODZOL'),('coarse_dirt|^dirt|farmland|rooted|mud','DIRT'),('dirt_path|packed_mud','SAND'),('wheat|barley|oat_crop|hay|emmer','YELLOW'),('corn','GOLD'),('carrots|ginger','ORANGE'),('potatoes|onions|cabbage|lettuce|tea|coffee|flax|vine|leaves|sapling|bamboo|scaffold','LIME'),('strawberr|beetroot|tomato','RED'),
 ('brick_(stairs|slab|chimney)|^bricks|red_|netherrack|awning_red','RED'),('stone_brick|cobble|^stone|andesite|gravel|tuff|ore|deepslate|iron|copper|wall$|campfire|chimney','STONE'),('quartz|white|snow|glass|canvas','QUARTZ'),('pink','PINK'),('light_blue|cyan','LBLUE'),('yellow|gold|lantern','GOLD'),('lime|green','LIME'),('terracotta','TPINK'),
 ('dark_oak|spruce','PODZOL'),('log|branch|fence|plank|oak|barrel|chest|composter|bench|hive|wood|door|slab|stairs|ladder|table|banister','WOOD')]
def colour(n):
    if n is None: return 'STONE'
    n2=n
    if 'stone_brick' in n: return 'STONE'
    for p,k in RULES:
        if re.search(p,n2): return k
    return 'WOOD'
names={n:C[colour(n)] for n in set(t.ravel())}; a=np.array([[names[q] for q in r] for r in t]); wa=np.array([[colour(q)=='WATER' for q in r] for r in t])
road=np.array([[q in('dirt_path','cobblestone','mossy_cobblestone','cobblestone_stairs','mossy_cobblestone_stairs','cobblestone_slab','mossy_cobblestone_slab','packed_mud','gravel') for q in r] for r in t])
built=np.array([[bool(q and re.search('stairs|_slab|planks|bricks|chimney|wool|quartz|trapdoor|awning',q)) and 'cobble' not in q for q in r] for r in t])
from scipy import ndimage as nd
trunk=np.array([[bool(q and re.search('_log$|branch',q)) for q in r] for r in t])&~nd.binary_dilation(built,iterations=1)
green=lf|trunk; plain=shade(a,hh,0)
near=nd.binary_dilation(road,iterations=1); g2=np.random.default_rng(4).random(lf.shape)
show=green&~road&~wa&~(near&(g2<.6)); hl=hh+lf*6+np.random.default_rng(5).normal(0,1.2,hh.shape); trees=shade(np.broadcast_to(C['PLANT'],a.shape).copy(),hl,0)
o=np.where(show[...,None],trees,plain); 
rd=shade(np.broadcast_to(np.array([222,196,140.]),a.shape).copy(),hh,3); o=np.where(road[...,None],rd,o)
o=np.where(wa[...,None],shade(water(np.minimum(nd.distance_transform_edt(wa),14)*.75),hh*0,0)*255/220,o)
np.savez('town_px.npz',o=o,wa=wa,built=built,road=road,show=show); P=paper(H_,W_,M,M); P[M:M+h,M:M+w]=o; Map(P,4).im.save('town_base.png')
