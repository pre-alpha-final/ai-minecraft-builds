#!/usr/bin/env python3
"""Generate and check Inferno Crossing's Bedrock structures, functions, and maps."""

import argparse
from collections import Counter
from itertools import permutations
import json
from pathlib import Path

import numpy as np

import generate_skyline_cyclone as nbt
from generate_tidal_kingdom import compressed_count, verify_catalog
from phoenix_assets import encode
import inferno_geometry as g
import inferno_loading as loading


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/inferno_crossing'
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
    known_samples = {(x,17,z) for x in (-16,-11,11,16) for z in (50,89)}
    assets = []
    total = 0
    for xi,x0 in enumerate((-64,-32,32),1):
        for zi,(z0,z1) in enumerate([(6,37),(38,101),(102,133)],1):
            x1 = -33 if x0==-64 else min(x0+63,g.X1)
            src = park.a[x0-g.X0:x1-g.X0+1,:,z0-g.Z0:z1-g.Z0+1]
            sy = int(np.nonzero(np.any(src >= 0,axis=(0,2)))[0].max())+1
            src = src[:,:sy,:]
            sx,_,sz = src.shape
            y1 = g.Y0+sy-1
            entries = sorted(int(i) for i in np.unique(src) if i >= 0)
            table = np.full(len(park.blocks)+1,-1,dtype=np.int32)
            table[entries] = np.arange(len(entries))
            primary = table[src]
            encoded = encode(primary,[park.blocks[i] for i in entries],b'')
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
            assert not data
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
    # Audit the open drop, hidden deck, wiring, contained lava and approach.
    for (x,y,z),part in g.machine().items():
        assert t.blocks[t.get(x,y+17,z+70)] == part
    for z in range(50,90):
        for d in (-1,1):
            for x in (13,14):
                assert t.get(d*x,1,z)==t.material(g.LAVA)
                assert all(t.get(d*x,y,z)==0 for y in range(2,21))
            for x in (12,15):
                assert t.get(d*x,17,z)==t.material(g.COPPER) and t.get(d*x,18,z)
    for axis,step in ((0,1),(0,-1),(2,1),(2,-1),(1,-1)):
        assert not np.any((t.a==t.material(g.LAVA)) & (np.roll(t.a,-step,axis=axis)==0))
    for z in range(6,43):
        h = min(z-6,17)
        assert t.get(0,h,z) and not t.get(0,h+1,z) and not t.get(0,h+2,z)
    assert (lo,hi) == ([-64,-1,6],[63,70,133])
    counts = Counter()
    for i,b in enumerate(t.blocks):
        counts[b.name]+=int(np.count_nonzero(t.a==i))
    assert counts['minecraft:sticky_piston']==160
    return dict(bounds=[lo,hi], dimensions=[b-a+1 for a,b in zip(lo,hi)], deck_length=40,
                relative_y=[lo[1],hi[1]],feet_y=[-64-lo[1],319-hi[1]],
                non_air_blocks=sum(counts.values())-counts['minecraft:air'],materials=dict(sorted(counts.items())),
                sticky_pistons=counts['minecraft:sticky_piston'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--verify-bedrock', action='store_true')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    t = g.build()
    m = validate(t)
    print(m,flush=True)
    if args.verify_bedrock:
        print('Block variants checked:',verify_catalog(t))
    m['structures'] = structure_assets(t,args.check)
    for name,content in loading.functions(m).items():
        assert not any(line.rstrip()!=line or line.startswith('/') for line in content.splitlines())
        write(ROOT/'src/functions'/f'{name}.mcfunction',content.encode(),args.check)
    if args.preview:
        from inferno_preview import render
        DOCS.mkdir(exist_ok=True,parents=True)
        render(t,DOCS/'overview.png')
        render(t,DOCS/'cutaway.png',cutaway=True)
    m['best_cuboid_count'] = min(compressed_count(t,axes) for axes in permutations(range(3)))
    assert m['best_cuboid_count']>10000
    write(DOCS/'metrics.json',(json.dumps(m,indent=2)+'\n').encode(),args.check)
    print(m['public_commands'],m['callback_commands'],m['best_cuboid_count'])


if __name__=='__main__':
    main()
