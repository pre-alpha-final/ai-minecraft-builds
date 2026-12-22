"""Static rising-edge audit. Models the unidirectional network used here only.
Does not simulate chunk scheduling, audio playback or engine block updates.
"""
from collections import Counter
import heapq
from inferno_circuit import BACK
from mountain_geometry import X0,Y0,Z0


def trace(t):
    m={p:t.blocks[i] for p,i in t.parts.items()}
    names={p:b.name.split(':')[1] for p,b in m.items()}
    relays={p:(*next(d for d,k in BACK.items() if k==dict(b.states)['minecraft:cardinal_direction']),
               dict(b.states)['repeater_delay']+1) for p,b in m.items() if 'repeater' in b.name}
    dust={p for p in names if names[p]=='redstone_wire'}
    lamps={p for p in names if names[p]=='redstone_lamp'}
    def air(x,y,z):
        return not t.a[x-X0,y-Y0,z-Z0]
    for x,y,z in relays.keys()|dust:
        assert not air(x,y-1,z)
        assert air(x,y+1,z) or (y==47 and z>=124)
    for x,y,z in t.notes:
        assert air(x,y+1,z) and not air(x,y-1,z)
    assert (0,47,123) not in dust
    # Signal supplied by the moved redstone block. Strength is restored by
    # repeaters, but dust on slopes consumes strength just like level dust.
    queue=[(0,-15,(0,47,124))]
    seen={}
    arrived={}
    def send(q,time,strength):
        if strength>0 and seen.get(q,0)<strength:
            heapq.heappush(queue,(time,-strength,q))
    while queue:
        when,v,p=heapq.heappop(queue)
        power=-v
        if seen.get(p,0)>=power:
            continue
        seen[p]=power
        arrived.setdefault(p,when)
        x,y,z=p
        if p in relays:
            dx,dz,dt=relays[p]
            q=x+dx,y,z+dz
            assert not air(*q) and q not in t.notes,(p,q)
            if q in relays:
                assert relays[q][:2]==(dx,dz),p
            send(q,when+dt,16)
            continue
        if p in dust:
            if (x,y-1,z) in lamps:
                arrived.setdefault((x,y-1,z),when)
            for dx,dz in BACK:
                for dy in (-1,1):
                    q=x+dx,y+dy,z+dz
                    if q in dust and (air(x,y+1,z) if dy==1 else air(x+dx,y,z+dz)):
                        send(q,when,power-1)
        elif (x,y+1,z) in t.notes or (x,y+1,z) in lamps:
            arrived.setdefault((x,y+1,z),when)
        for dx,dz in BACK:
            q=x+dx,y,z+dz
            if q in relays and relays[q][:2]==(dx,dz):
                send(q,when,16)
            if q in dust:
                send(q,when,power-1)
            if p not in dust and (q in lamps or q in t.notes):
                arrived.setdefault(q,when)
    missed=relays.keys()|dust|lamps|t.notes.keys()
    missed-=arrived.keys()
    if missed:
        print(Counter(names[p] for p in missed), sorted(missed,key=lambda p:p[1])[:10])
        for p in sorted(missed):
            if p in dust:
                x,y,z=p
                for a,c in BACK:
                    for b in (-1,0,1):
                        q=x+a,y+b,z+c
                        if q in dust and q in seen and seen[q]==1:
                            print('Exhausted',q,p)
                            break
        raise AssertionError(len(missed))
    start=min(arrived[p] for p in t.notes)
    for p,(_,time,_) in t.notes.items():
        assert arrived[p]==time+start,(p,arrived[p],time,start)
    cues=Counter(arrived[p]-start for p in lamps)
    return dict(first_note_tick=start,score_ticks=t.duration,notes=len(t.notes),lamps=len(lamps),
                lamp_cues=len(cues),last_lamp_tick=max(cues),repeaters=len(relays),dust=len(dust)),arrived


if __name__=='__main__':
    from mountain_geometry import Mountain,orchestra,lights
    t=Mountain()
    orchestra(t)
    lights(t)
    for (x,y,z),i in t.parts.items():
        t.a[x-X0,y-Y0,z-Z0]=i
    print(trace(t)[0])
