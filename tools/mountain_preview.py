"""First-person voxel projections with approximate light propagation, no game assets."""
import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter
from mountain_geometry import X0,Y0,Z0

COLORS={
    'air':'a7c7e4','deepslate_tiles':'393749','deepslate_bricks':'4b4b57','stone':'8a8985',
    'cobblestone':'6c6b6b','grass_block':'5d7940','andesite':'888a88','polished_andesite':'a3a6a6',
    'smooth_stone':'c7c7c7','snow':'ebf5ff','blackstone':'382e39','spruce_leaves':'284d3d',
    'spruce_log':'3d2c25','polished_blackstone_bricks':'3f3848','polished_blackstone':'4e4656',
    'waxed_cut_copper':'be6a42','gold_block':'ffce39','iron_block':'e7e6ea','diamond_block':'55f1e9',
    'lapis_block':'254fae','dark_oak_planks':'452c22','shroomlight':'ffb055','torch':'ffdd84',
    'redstone_lamp':'ffc05b','redstone_wire':'7c281c','unpowered_repeater':'8a8482','lever':'c3a384',
    'orange_stained_glass':'d36818'}
XYZ=np.eye(3,dtype=int)


def render(t,times,path,cutoff=9999,outside=False):
    a=t.a
    names=[b.name[10:] for b in t.blocks]
    palette=np.array([list(bytes.fromhex(COLORS.get(n,'65606b'))) for n in names],np.float32)
    lamp=names.index('redstone_lamp')
    light=np.zeros_like(a,dtype=np.int16)
    for (x,y,z),k in times.items():
        if k<=cutoff and t.get(x,y,z)==lamp:
            light[x-X0,y-Y0,z-Z0]=15
    for m in ['torch','shroomlight']:
        light[a==names.index(m)]=15
    if not outside:
        sub=np.s_[86:296,:170,72:260]
        layer=light[sub]
        mask=np.isin(a[sub],[0,names.index('redstone_wire'),names.index('unpowered_repeater')])
        for i in range(14):
            more=layer.copy()
            for axis in range(3):
                more=np.maximum(more,maximum_filter(layer,size=3,axes=axis,mode='constant'))
            np.maximum(layer,more-1,out=layer,where=mask)
    W,H=1100,650
    u,v=np.meshgrid(np.arange(W),np.arange(H))
    origin,ty,f=(np.array([53,52,-114.]),.26,590) if outside else (np.array([2,50.62,121.]),.12,451)
    origin=origin-[X0,Y0,Z0]+.5
    start=np.array([0,0,1.])
    if outside:
        start=np.array([-.24,0,.971])
    right=np.array([-start[2],0,start[0]])
    up=np.array([0,1,0])
    rays=(start+ty*up+(u[...,None]-W/2)*right/f+(H/2-v[...,None])*(up-ty*start)/f).reshape(-1,3)
    image=np.zeros_like(rays)
    image[:]=palette[0] if outside else (9,10,16)
    # Intersect the plot before traversing block faces in distance order.
    scale=1/np.where(rays==0,1e-10,rays)
    dist=np.maximum(0,np.minimum(-origin*scale,(a.shape-origin)*scale).max(axis=1))
    stop=np.maximum(-origin*scale,(a.shape-origin)*scale).min(axis=1)
    ids=np.flatnonzero(dist<stop)
    pos=np.floor(origin+rays[ids]*(dist[ids,None]+1e-5)).astype(int)
    step=np.sign(rays[ids]).astype(int)
    delta=abs(scale[ids])
    edge=(pos+(step>0)-origin)*scale[ids]
    face=np.full(len(pos),2)
    last=np.zeros(len(pos))
    while len(ids):
        mat=a[tuple(pos.T)]
        hit=mat!=0
        q=pos[hit]
        normal=-XYZ[face[hit]]*step[hit]
        m=mat[hit]
        shade=np.array([.78,1,.89])[face[hit]]
        jitter=1+(((q@[71,31,43])%13)-6)*.012
        col=palette[m]*shade[:,None]*jitter[:,None]
        if not outside:
            near=np.clip(q+normal,0,np.array(a.shape)-1)
            intensity=light[tuple(near.T)]/15
            lit=light[tuple(q.T)]==15
            col[m==lamp]=[69,42,30]
            col*=.077+intensity[:,None]**1.25*np.array([1.13,.98,.79])
            col+=np.array([4,5,10])
            col[lit]=[255,193,90]
        else:
            col=col*.92+np.minimum(45,last[hit,None]*.103)
        image[ids[hit]]=col
        keep=np.flatnonzero(~hit)
        axis=np.argmin(edge[keep],axis=1)
        last=edge[keep,axis]
        keep2=last<stop[ids[keep]]-1e-5
        keep,face,last=keep[keep2],axis[keep2],last[keep2]
        ids,pos,step,edge,delta=ids[keep],pos[keep],step[keep],edge[keep],delta[keep]
        q=np.arange(len(ids))
        pos[q,face]+=step[q,face]
        edge[q,face]+=delta[q,face]
    Image.fromarray(np.clip(image.reshape(H,W,3),0,255).astype('uint8')).save(path)


if __name__=='__main__':
    from mountain_geometry import build
    from mountain_audit import trace
    from pathlib import Path
    t=build()
    metrics,times=trace(t)
    print(metrics,flush=True)
    target=Path(__file__).resolve().parents[1]/'docs/mountain_king'
    target.mkdir(exist_ok=True)
    render(t,times,target/'hall.png')
    render(t,times,target/'mountain.png',outside=True)
