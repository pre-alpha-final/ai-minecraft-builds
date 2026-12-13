"""Generate Lantern Skies with Python, NumPy, SciPy and Pillow."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

import numpy as np

from generate_tidal_kingdom import walking, write, verify_catalog
from generate_skyline_cyclone import rail_state
from lantern_skies_geometry import build, X0, Y0, Z0, RIDES
from lantern_skies_loading import AREAS, REGIONS, PUBLIC, DISPATCH, FACING, functions
from tidal_kingdom_loading import structure_assets

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT/'docs/lantern_skies'


def validate(b):
    air = b.material('air')
    solid = (b.a>=0)&(b.a!=air)
    water = b.material('water',liquid_depth=0)
    for dx,dy,dz in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,-1,0)):
        i,h,j = np.nonzero(b.a==water)
        assert np.all(solid[i+dx,h+dy,j+dz])
    assert max(np.where(np.any(solid,axis=(0,2)))[0])+Y0==171
    for x,z in b.ice:
        assert b.get(x,-1,z)==b.material('blue_ice')
        assert not solid[x-X0-2:x-X0+3,-Y0:3-Y0,z-Z0-2:z-Z0+3].any(),(x,z)
    counts = Counter()
    for i,n in enumerate(np.bincount(b.a[b.a>=0])):
        counts[b.blocks[i].name] += int(n)
    m = dict(public=PUBLIC,non_air_blocks=int(solid.sum()),air_cells=counts['minecraft:air'],
             materials=counts,source_bounds=[[-319,-5,32],[320,171,481]],placement_lift=1,
             bounds=[[-319,-4,32],[320,172,481]],feet_y=[-60,147],
             destinations=b.destinations,walkable_surfaces=walking(b,(0,32,-2)),rides={})
    for name,track in b.routes.items():
        rails = {p:i for i,p in enumerate(track)}
        assert len(rails)==len(track)
        columns = {}
        curves = 0
        for i,(x,z,y) in enumerate(track):
            a,c,h = track[i-1]
            assert abs(a-x)+abs(c-z)==1 and abs(h-y)<=1
            rail,curve = rail_state(track,i)
            assert b.blocks[b.get(x,y+1,z)]==rail and b.get(x,y,z)==b.material('redstone_block')
            curves += int(curve)
            columns.setdefault((x,z),[]).append(y+2)
            for dx in (-1,0,1):
                for dz in (-1,0,1):
                    for dy in (-1,0,1):
                        j = rails.get((x+dx,z+dz,y+dy))
                        if abs(dx)+abs(dz)==1 and j is not None:
                            assert (j-i)%len(track) in (1,len(track)-1)
                    for dy in (2,3,4):
                        if solid[x+dx-X0,y+dy-Y0,z+dz-Z0]:
                            j = rails.get((x+dx,z+dz,y+dy-1))
                            assert j is not None and min((i-j)%len(track),(j-i)%len(track))<=2,(i,x,z,y)
        crosses = [max(h)-min(h) for h in columns.values() if len(h)>1]
        assert min(crosses)>=6
        points = RIDES[name]
        changes = [p[2]-points[i-1][2] for i,p in enumerate(points)]
        m['rides'][name] = dict(rails=len(track),curves=curves,rail_y=[min(p[2] for p in track)+2,
                                max(p[2] for p in track)+2],crossing_gaps=crosses,
                                climbs_20=sum(v>=20 for v in changes),drops_20=sum(v<=-20 for v in changes),
                                largest_drop=-min(changes))
    return m


def samples(b,assets):
    for (name,x,u,z,v,p),asset in zip(REGIONS,assets,strict=True):
        assert asset['file']==name+'.mcstructure' and asset['stage_number']==p+1
        assert -60-4>=-64 and 147-4+asset['size'][1]-1<=319
        data = b.a[x-X0:u-X0+1,:,z-Z0:v-Z0+1]
        valid = [i for i,block in enumerate(b.blocks) if not block.name.endswith(
            ('rail','water','grass_block','air','leaves','slab'))]
        a,h,c = np.nonzero(np.isin(data,valid))
        k = h.argmax()
        asset['sample'] = [x+int(a[k]),int(h[k])+Y0+1,z+int(c[k]),b.blocks[data[a[k],h[k],c[k]]].name]


def verify_loads(b,texts):
    source = texts[DISPATCH]
    assert source.count(' run structure load ')==400
    for stage,areas in enumerate(AREAS):
        cover = np.zeros((320,450),dtype=np.int8)
        offset = X0+stage*320
        for _,x,u,z,v in areas:
            cover[x-offset:u-offset+1,z-Z0:v-Z0+1] += 1
            assert ((u-x+31)//16)*((v-z+31)//16)<=88
        assert np.all(cover==1)
    for selector,angle in FACING:
        for name,x,u,z,v,p in REGIONS:
            ax,az = u if angle in (180,270) else x,v if angle in (90,180) else z
            assert source.count(f'{selector} run structure load ai_minecraft_builds:{name} '
                                f'^{ax} ^-4 ^{az} {angle}_degrees none')==1
            data = b.a[x-X0:u-X0+1,:,z-Z0:v-Z0+1]
            i,h,j = np.nonzero(data>=0)
            if angle==0:
                a,c = ax+i,az+j
            elif angle==90:
                a,c = ax+i,-(-az+v-z-j)
            elif angle==180:
                a,c = -(-ax+u-x-i),-(-az+v-z-j)
            else:
                a,c = -(-ax+u-x-i),az+j
            assert np.array_equal(a,x+i) and np.array_equal(c,z+j)
            assert np.array_equal(data[i,h,j],b.a[a-X0,h,c-Z0])
        for track in b.routes.values():
            world = track
            for _ in range(angle//90):
                world = [(-z,x,y) for x,z,y in world]
            for i,(x,z,y) in enumerate(track):
                state = dict(b.blocks[b.get(x,y+1,z)].states)['rail_direction']
                for _ in range(angle//90):
                    state = [1,0,5,4,2,3,7,8,9,6][state]
                assert state==dict(rail_state(world,i)[0].states)['rail_direction']
    for text in texts.values():
        for line in text.splitlines():
            assert line==line.rstrip() and not line.startswith('/') and '...' not in line
            if line and not line.startswith('#'):
                assert re.match(r'(execute|schedule|scoreboard) ',line),line


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--verify-bedrock',action='store_true')
    args = parser.parse_args()
    b = build()
    m = validate(b)
    if args.verify_bedrock:
        print('Validated palette entries:',verify_catalog(b))
    print(m['rides'],m['non_air_blocks'],flush=True)
    m['assets'] = structure_assets(b,args.check,REGIONS)
    samples(b,m['assets'])
    texts = functions(m)
    verify_loads(b,texts)
    for name,text in texts.items():
        write(ROOT/'src/functions'/(name+'.mcfunction'),text,args.check)
    DOCS.mkdir(exist_ok=True,parents=True)
    write(DOCS/'metrics.json',json.dumps(m,indent=2),args.check)
    print(m['commands'],flush=True)
    if not args.check:
        from lantern_skies_preview import render,plan
        plan(b,DOCS/'route.png')
        render(b,DOCS/'overview.png')
        render(b,DOCS/'dragon.png',12,12,(-15,84,219,16))


if __name__=='__main__':
    main()
