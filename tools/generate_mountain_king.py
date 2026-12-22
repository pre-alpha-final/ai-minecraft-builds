"""Generate and round-trip The Mountain King. Run again with --check to compare bytes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
import generate_skyline_cyclone as nbt
from generate_inferno import TURNS, write
from generate_tidal_kingdom import verify_catalog
from phoenix_assets import encode
from mountain_audit import trace
import mountain_geometry as g
import mountain_loading as loading

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'src/structures/ai_minecraft_builds'
DOCS=ROOT/'docs/mountain_king'


def music(index,x,y,z,note):
    payload=(nbt.tag_string('id','Music')+nbt.tag_byte('isMovable',1)+nbt.tag_byte('note',note)
             +nbt.tag_int('x',x)+nbt.tag_int('y',y)+nbt.tag_int('z',z))
    return nbt.tag_compound(str(index),nbt.tag_compound('block_entity_data',payload))


def region(t,x,y,z,src,name,check):
    sx,sy,sz=src.shape
    assert 0<sx<=64 and 0<sy<=257 and 0<sz<=64
    X,Y,Z=x+sx-1,y+sy-1,z+sz-1
    assert -64<=y-60<=Y-60<=319
    entries=[int(i) for i in np.unique(src) if i>=0]
    table=np.full(len(t.blocks)+1,-1,dtype=np.int32)
    table[entries]=np.arange(len(entries))
    palette=[t.blocks[i] for i in entries]
    notes={((a-x)*sy+(b-y))*sz+c-z:(a-x,b-y,c-z,pitch)
           for (a,b,c),(pitch,_,_) in t.notes.items() if x<=a<=X and y<=b<=Y and z<=c<=Z}
    encoded=encode(table[src],palette,b''.join(music(k,*v) for k,v in sorted(notes.items())))
    assert encoded[:3]==b'\x0a\x00\x00'
    decoded,end=nbt.read_payload(encoded,3,10)
    assert end==len(encoded) and decoded['size']==list(src.shape) and decoded['format_version']==1
    assert decoded['structure_world_origin']==[0,0,0]
    structure=decoded['structure']
    a,b=structure['block_indices']
    assert len(a)==len(b)==src.size and set(b)=={-1}
    assert min(a)>=-1 and max(a)<len(entries)
    assert np.array_equal(np.asarray(entries+[-1])[a].reshape(src.shape),src)
    assert structure['entities']==[]
    default=structure['palette']['default']
    assert default['block_palette']==[dict(name=p.name,states=dict(p.states),version=nbt.BLOCK_VERSION)
                                      for p in palette]
    data=default['block_position_data']
    assert len(data)==len(notes)==np.count_nonzero(src==t.material('noteblock'))
    for k,(u,v,w,pitch) in notes.items():
        assert palette[a[k]].name=='minecraft:noteblock'
        assert data[str(k)]['block_entity_data']==dict(id='Music',isMovable=1,x=u,y=v,z=w,note=pitch)
    occupied=np.argwhere(src>0)
    # Check a high point and a point part way through each slice after installation.
    candidates=occupied[occupied[:,1]>4]
    samples=[]
    for u,v,w in (candidates[len(candidates)//2],candidates[candidates[:,1].argmax()]):
        samples.append(dict(position=[x+int(u),y+int(v),z+int(w)],block=t.blocks[src[u,v,w]].name))
    asset=dict(name=name,low=[x,y,z],high=[X,Y,Z],size=[sx,sy,sz],samples=samples,
               non_air=len(occupied),notes=len(notes))
    u,w=np.indices((sx,sz))
    for angle,turn in TURNS.items():
        ax,_,az=loading.anchor(asset,angle)
        rx,rz=((u,w),(sz-1-w,u),(sx-1-u,sz-1-w),(w,sx-1-u))[angle//90]
        wx,wz=turn(ax,az)
        ex,ez=turn(x+u,z+w)
        assert np.array_equal(wx+rx,ex) and np.array_equal(wz+rz,ez)
    write(OUT/f'{name}.mcstructure',encoded,check)
    return asset


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--verify-bedrock',action='store_true')
    args=parser.parse_args()
    t=g.build()
    metrics,times=trace(t)
    if args.verify_bedrock:
        print('Block states:',verify_catalog(t))
    # Verify a continuous walk via the right-hand passage around the screen.
    route=[(0,z) for z in range(24,92)]+[(x,91) for x in range(1,14)]
    route.extend((13,z) for z in range(92,106))
    route.extend((x,105) for x in range(12,-1,-1))
    route.extend((0,z) for z in range(106,121))
    last=0
    for x,z in route:
        h=min(48,(z-24)*3//4)+(z>=101)
        assert abs(last-h)<=1 and t.get(x,h-1,z) and not any(t.get(x,h+i,z) for i in range(2)),(x,h,z)
        last=h
    assert t.get(0,50,121)==t.material(g.block('lever',lever_direction='up_north_south',open_bit=False))
    distance=max((x*x+(y-50.62)**2+(z-119)**2)**.5 for x,y,z in t.notes)
    assert distance<48
    # Ground outside the excavation is left intact even in Classic Flat.
    x,y,z=np.ogrid[-192:192,-4:0,24:344]
    layer=t.a[:,:4,:]
    layer[(layer==0)&((abs(x)>105)|(z<78)|(z>285))]=-1
    counts=Counter()
    for i,n in zip(*np.unique(t.a,return_counts=True)):
        if i>0:
            counts[t.blocks[i].name]+=int(n)
    # Each repeater is a separate command or an exact run. Count isolated
    # material cells as a representation-independent lower bound.
    single=t.a>0
    for axis in range(3):
        for d in (-1,1):
            single &= t.a!=np.roll(t.a,d,axis)
    lower=int(single.sum())
    assert lower>10000
    bounds=[]
    for i in range(3):
        active=np.flatnonzero((t.a>0).any(axis=tuple(j for j in range(3) if j!=i)))
        bounds.append((int(active[0]),int(active[-1])))
    assert bounds==[(0,383),(0,239),(0,319)],bounds
    metrics.update(bounds=[[-192,-4,24],[191,235,343]],dimensions=[384,240,320],
                   relative_y=[-4,235],feet_y=[-60,84],non_air_blocks=sum(counts.values()),
                   materials=dict(sorted(counts.items())),max_note_distance=round(distance,2),
                   isolated_blocks=lower)
    print(metrics,flush=True)
    assets=[]
    # A full central tile keeps the whole orchestra, input and piston together.
    edges=(-192,-160,-96,-32,32,96,160,192)
    for i,(x,end) in enumerate(zip(edges,edges[1:]),1):
        for j,z in enumerate(range(24,344,64),1):
            src=t.a[x+192:end+192,:,z-24:z+40]
            h=int(np.flatnonzero((src>0).any(axis=(0,2)))[-1])+1
            assets.append(region(t,x,-4,z,src[:,:h,:],f'mountain_king_x{i}_z{j}',args.check))
    assert sum(a['non_air'] for a in assets)==sum(counts.values())
    assert sum(a['notes'] for a in assets)==len(t.notes)
    metrics['structures']=assets
    for name,value in loading.functions(metrics).items():
        assert value.endswith('\n') and not value.endswith('\n\n')
        assert all(line.rstrip()==line and not line.startswith('/') and '\r' not in line
                   for line in value.split('\n'))
        write(ROOT/'src/functions'/f'{name}.mcfunction',value.encode(),args.check)
    write(DOCS/'metrics.json',(json.dumps(metrics,indent=2)+'\n').encode(),args.check)
    print('Commands:',metrics['public_commands'],metrics['callback_commands'])


if __name__=='__main__':
    main()
