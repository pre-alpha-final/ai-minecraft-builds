#!/usr/bin/env python3
"""Generate and check Phoenix Awakening's Bedrock structures, functions, and maps."""

import argparse
from collections import Counter
from itertools import permutations
import json
from pathlib import Path

import numpy as np

import generate_skyline_cyclone as nbt
from generate_tidal_kingdom import compressed_count, verify_catalog
from phoenix_assets import encode, launcher
import phoenix_geometry as g
import phoenix_loading as loading


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/phoenix'
ASSETS = ROOT / 'src/structures/ai_minecraft_builds'
TURNS = {0: lambda x,z: (x,z), 90: lambda x,z: (-z,x),
         180: lambda x,z: (-x,-z), 270: lambda x,z: (z,-x)}


def write(path, data, check):
    if check:
        assert path.read_bytes() == data, f'out of date: {path}'
    else:
        if path.exists() and path.suffix not in (".mcstructure", ".png"):
            assert b"\r" not in path.read_bytes(), f"expected LF in {path}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def structure_assets(park, check):
    air = park.material('air')
    known_samples = set(g.ROCKETS) | {(2,9,26), (-2,9,26), (4,82,104), (0,58,107)}
    assets = []
    total = 0
    for xi,x0 in enumerate(range(g.X0,g.X1+1,64),1):
        for zi,(z0,z1) in enumerate([(8,71),(72,87),(88,151)],1):
            x1 = min(x0+63,g.X1)
            src = park.a[x0-g.X0:x1-g.X0+1,:,z0-g.Z0:z1-g.Z0+1]
            sy = int(np.nonzero(np.any(src >= 0,axis=(0,2)))[0].max())+1
            src = src[:,:sy,:]
            sx,_,sz = src.shape
            y1 = g.Y0+sy-1
            entries = sorted(int(i) for i in np.unique(src) if i >= 0)
            table = np.full(len(park.blocks)+1,-1,dtype=np.int32)
            table[entries] = np.arange(len(entries))
            primary = table[src]
            inventory = {}
            for x,y,z in g.ROCKETS:
                if x0<=x<=x1 and z0<=z<=z1:
                    idx = ((x-x0)*sy + y-g.Y0)*sz+z-z0
                    inventory[str(idx)] = launcher(idx, x-x0,y-g.Y0,z-z0,x<0)
            encoded = encode(primary,[park.blocks[i] for i in entries],b''.join(inventory.values()))
            assert encoded[:3]==b'\x0a\x00\x00'
            decoded,end = nbt.read_payload(encoded,3,10)
            assert end == len(encoded) and decoded['size'] == list(src.shape) and decoded['format_version'] == 1
            assert decoded['structure_world_origin'] == [0,0,0] and sx <= 64 and sy <= 257 and sz <= 64
            region = decoded['structure']
            a,b = region['block_indices']
            assert len(a) == len(b) == src.size and set(b) == {-1}
            assert min(a) >= -1 and max(a) < len(entries)
            inversion = np.asarray(entries+[-1])
            assert np.array_equal(inversion[a].reshape(src.shape),src)
            assert region['entities']==[]
            data = region['palette']['default']['block_position_data']
            assert data.keys()==inventory.keys()
            for index in data:
                assert park.blocks[entries[a[int(index)]]].name=='minecraft:dispenser'
                item = data[index]['block_entity_data']['Items'][0]
                assert item['Name']=='minecraft:firework_rocket' and item['Count']==64
                assert len(item['tag']['Fireworks']['Explosions'][0]['FireworkColor'])==2
            assert region['palette']['default']['block_palette'] == [
                dict(name=park.blocks[i].name, states=dict(park.blocks[i].states), version=nbt.BLOCK_VERSION)
                for i in entries
            ]
            samples = {p for p in known_samples if x0 <= p[0] <= x1 and z0 <= p[2] <= z1}
            candidates = np.argwhere((src != -1) & (src != air))
            # Include a high point and a second sample in each region.
            surface = candidates[candidates[:,1] > 0] if candidates[:,1].max() else candidates
            for u,h,v in (surface[len(surface)//2], surface[np.argmax(surface[:,1])]):
                samples.add((int(u)+x0,int(h)+g.Y0,int(v)+z0))
            name = f'{loading.NAME}_x{xi}_z{zi}'
            count = int(np.count_nonzero(src >= 0))
            asset = dict(name=name,low=[x0,g.Y0,z0],high=[x1,y1,z1],size=list(src.shape),written_cells=count,
                         samples=[dict(position=list(p),block=park.blocks[park.get(*p)].name) for p in sorted(samples)])
            u,_,v = np.nonzero(src >= 0)
            for angle,turn in TURNS.items():
                ax,_,az = loading.anchor(asset,angle)
                rx,rz = ((u,v), (sz-1-v,u), (sx-1-u,sz-1-v), (v,sx-1-u))[angle//90]
                wx,wz = turn(ax,az)
                ex,ez = turn(x0+u,z0+v)
                assert np.array_equal(wx+rx,ex) and np.array_equal(wz+rz,ez), (name, angle)
            total += count
            assets.append(asset)
            write(ASSETS/f'{name}.mcstructure',encoded,check)
    assert total == np.count_nonzero(park.a >= 0)
    return assets


def validate(t):
    occupied = np.argwhere(t.a>=0)
    lo,hi = [list(map(int,op(occupied,axis=0)+[g.X0,g.Y0,g.Z0])) for op in (np.min,np.max)]
    lamps = set()
    sockets = set()
    for key,positions in t.cues.items():
        for x,y,z in positions:
            assert (x,y,z) not in sockets and t.get(x,y,z)==t.material(g.OB), (key,x,y,z)
            sockets.add((x,y,z))
            if key=='shutters':
                assert t.blocks[t.get(x,y,z-1)].name=='minecraft:sticky_piston'
            elif key.startswith('rocket'):
                assert (x,y+1,z) in g.ROCKETS
                assert np.all(t.a[x-g.X0,y+2-g.Y0:,z-g.Z0]<0)
            else:
                lamp = (x,y+1,z) if key.startswith(('path','stair')) else (x,y,z-1)
                assert t.get(*lamp)==t.material(g.LAMP), (key,lamp)
                lamps.add(lamp)
    assert len(lamps)==np.count_nonzero(t.a==t.material(g.LAMP))
    for ix,iy,iz in np.argwhere(t.a==t.material(g.LAVA)):
        for dx,dy,dz in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,-1,0)):
            assert t.a[ix+dx,iy+dy,iz+dz]>=0
    # Ground route to the controls, stairs and both dispenser banks.
    for z in range(8,99):
        h = min(z-8,7) if z<56 else min(11,7+(z-55)//2) if z<82 else z-71
        for x in (-1,0):
            assert t.get(x,h,z)>=0 and t.get(x,h+1,z)==t.get(x,h+2,z)==-1,(x,h,z)
    for x in range(-28,28):
        assert t.get(x,11,65)>=0 and t.get(x,12,65)==t.get(x,13,65)==-1
    counts = Counter()
    for i,b in enumerate(t.blocks):
        counts[b.name]+=int(np.count_nonzero(t.a==i))
    return dict(bounds=[lo,hi], dimensions=[b-a+1 for a,b in zip(lo,hi)], wingspan=160,
                relative_y=[lo[1],hi[1]],feet_y=[-64-lo[1],319-hi[1]],
                non_air_blocks=sum(counts.values())-counts['minecraft:air'],materials=dict(sorted(counts.items())),
                lamps=len(lamps), sockets=len(sockets), launchers=len(g.ROCKETS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--verify-bedrock', action='store_true')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    t = g.Temple()
    g.grounds(t)
    g.phoenix(t)
    m = validate(t)
    print(m,flush=True)
    if args.verify_bedrock:
        print('Block variants checked:',verify_catalog(t))
    m['structures'] = structure_assets(t,args.check)
    for name,content in loading.functions(m).items():
        assert not any(line.rstrip()!=line or line.startswith('/') for line in content.splitlines())
        write(ROOT/'src/functions'/f'{name}.mcfunction',content.encode(),args.check)
    script = '// Generated by tools/generate_phoenix.py. Each group lists local redstone sockets.\nexport const cues = {\n'
    for k,positions in t.cues.items():
        script += f'    {k}: [\n'
        points = sorted(positions)
        for i in range(0,len(points),6):
            script += '        '+json.dumps(points[i:i+6])[1:-1]+',\n'
        script += '    ],\n'
    write(ROOT/'src/scripts/phoenix_cues.js',(script+'};\n').encode(),args.check)
    if args.preview:
        from phoenix_preview import render
        DOCS.mkdir(exist_ok=True,parents=True)
        render(t,DOCS/'overview.png')
        render(t,DOCS/'terrace.png',terrace=True)
    m['best_cuboid_count'] = min(compressed_count(t,axes) for axes in permutations(range(3)))
    assert m['best_cuboid_count']>10000
    write(DOCS/'metrics.json',(json.dumps(m,indent=2)+'\n').encode(),args.check)
    print(m['public_commands'],m['callback_commands'],m['best_cuboid_count'])


if __name__=='__main__':
    main()
