"""Passive delays and ascending lamp circuits for the Mountain King.

All times are in redstone ticks. No observers, clocks or chunk-load pulses.
A lamp directly under dust doubles as the support. Each turn of a vertical
riser climbs six blocks, with a repeater at the back and lamps at the front.
"""
from inferno_circuit import DUST, E, W, S, N, LAMP, diode

STONE = 'polished_blackstone'
GOLD = 'gold_block'
GLASS = 'orange_stained_glass'
# Lateral axis, front, last lit level, nominal delay, ticks per turn, purpose
BANKS = [
    (80,143,45,165,4,'lower arcades'),
    (30,142,141,320,4,'inner colonnade'),
    (60,193,141,425,4,'outer colonnade'),
    (50,180,105,566,4,'gate wardens'),
    (40,213,117,675,4,'axe wardens'),
    (70,236,117,785,3,'vault doors'),
    (20,242,111,985,2,'throne armrests'),
    (10,234,123,1024,2,'royal armour'),
    (0,226,81,1096,2,'hammer'),
]


def timer(t,a,z,delay):
    # Three or five isolated lanes folded under the bedrock-coloured floor.
    # The first repeater isolates the common bus. All turns are dust.
    s=1 if a>=0 else -1
    end=a-2*s
    rows=3 if not a else 5
    x0=end+(rows-1)*2*s if a else -6
    step=-2*s if a else 2
    far=z-2
    path=[]
    for i in range(rows):
        x=x0+i*step
        d=1 if i%2==0 else -1
        start=97 if not i else 100 if d==1 else far-1
        stop=far if d==1 else 99
        for v in range(start,stop,d):
            path.append((x,v,(0,d)))
        path.append((x,stop,None))
        if i+1<rows:
            path.append((x+step//2,stop,None))
            path.append((x+step,stop,None))
    size=sum(p is not None for _,_,p in path)
    assert delay<=size*4
    prev=0
    for x,v,d in path:
        item=DUST
        if d:
            n=1 if delay<size else round(delay/size)
            # Keep long low-delay runs powered by regenerating every 8 blocks.
            if delay<size and prev and size>1 and prev<8 and delay<=(size-1):
                prev+=1
            else:
                item=diode(d,n)
                prev=1
                delay-=n
            size-=1
        t.wire(x,-2,v,item)
    assert delay==0,(a,delay)
    t.wire(end,-2,z-1,diode(S))


def riser(t,a,z,high,pace,low=3,s=1,arms=(),reverse=False):
    # Approach from smaller z at x=a-2*s. Winding hand reflects with the hall.
    def step(x,y,v,item=DUST):
        face=(v==0 or x in (-2,2)) and low<=y-1<=high
        t.wire(a+x*s,y,z-v if reverse else z+v,item,LAMP if face else STONE)
    y=4 if reverse else -2
    step(-2,y,0)
    while y+5<=high:
        for i in range(1,4):
            step(-2,y+i,i)
        for i in (-1,0,1,2):
            step(i,y+3,3,diode((s,0),pace) if i==0 else DUST)
        for i in range(1,4):
            step(2,y+3+i,3-i)
        y+=6
        for i in (1,0,-1,-2):
            step(i,y,0)
        if y-1 in arms:
            # A tee at the middle of a flat front launches a horizontal
            # frieze one course in front of the spiral, isolated by a diode.
            t.wire(a,y,z-1,diode(N))
            t.wire(a,y,z-2,DUST,LAMP)
            for d in (-1,1):
                for i in range(1,arms[y-1]+1):
                    t.wire(a+d*i,y,z-2,diode((d,0)) if i%11==8 and i<arms[y-1] else DUST,
                           STONE if i%11==8 and i<arms[y-1] else LAMP)


def lights(t):
    # Marching bridge diamonds are lamps above strongly powered blocks.
    for z in range(125,225):
        if z%2:
            t.wire(0,47,z,diode(S,3 if z<185 else 4))
        else:
            t.part(0,47,z,STONE)
            t.part(0,48,z,LAMP)
            if z%6==0:
                for s in (-1,1):
                    t.part(s,47,z,LAMP)
    # Two vaulted braces appear beneath the bridge on its last phrase.
    # A powered pair of repeaters starts each descending run from the spine.
    for s in (-1,1):
        for i in range(1,30):
            y=47-min(19,max(0,i-3)-sum(i>=j for j in (13,14,24,25)))
            item=diode((s,0)) if i in (1,13,24) else DUST
            t.wire(s*i,y,194,item,STONE if item!=DUST else LAMP)
            t.box(s*i,y-3,193,s*i,y-2,195,'deepslate_bricks')
    # East takeoff descends to the cable floor outside the music chamber.
    y=47
    for i in range(1,41):
        flat=i%12 in (10,11) or i==40
        y-=not flat
        t.wire(21,y,124-i,diode(N) if i%12==10 else DUST)
    for x in range(22,45):
        if y>-2 and x not in (28,29,39,40):
            y-=1
        t.wire(x,y,84,diode(E) if x in (28,39) else DUST)
    assert y==-2
    for z in range(85,97):
        t.wire(44,-2,z,diode(S) if z==90 else DUST)
    # Never place a bus repeater at a tap or within a wire turn.
    taps={0,-6,96,-96}
    taps.update(d*(a+6) for a,*_ in BANKS if a for d in (-1,1))
    for d,stop in [(-1,-96),(1,96)]:
        for i in range(1,abs(stop-44)+1):
            x=44+i*d
            t.wire(x,-2,96,diode((d,0)) if i%10==5 else DUST)
            assert x not in taps or i%10!=5
    for axis,z,high,delay,pace,title in BANKS:
        for s in ((1,-1) if axis else (1,)):
            a=axis*s
            # Offset the two sides for the answering phrases and chord hits.
            offset={20:5,10:17}.get(axis,0) if s<0 else 0
            timer(t,a,z,delay+offset)
            if axis in (30,60):
                arms={h:(26 if h>=135 else 10) for h in (9,27,45,51,81,111,129,135,141)}
            elif axis==80:
                arms={h:24 for h in (9,21,33,45)}
            elif axis==70:
                arms={h:17 for h in (9,27,45,51,75,99,111)}
            elif axis==0:
                arms={h:11 for h in (9,27,51)}
            else:
                arms={h:8 for h in (9,27,45,51)}
                if axis==10:
                    arms[117]=9
            if axis in (40,50):
                arms={h:19 for h in (3,9,27,45,51)}
                arms[75]=14
                # Feed the inside edge of each guardian dais from the lowest frieze.
                t.wire(a-s*18,4,z-3,diode(N))
                riser(t,a-s*16,z-4,45,2,3,s,{},True)
            riser(t,a,z,high,pace,3,s,arms)
    # Rear distribution lines feed lamps framing the crown. Each shaft
    # begins emitting only on reaching its band of the stepped solar disc.
    for s in (-1,1):
        # The last two sweeps end on the downbeats of bars 86 and 88.
        timer(t,90*s,258,1148 if s>0 else 1159)
        for i in range(89):
            x=(88-i)*s
            if x==0 and s<0:
                continue
            t.wire(x,-2,258,diode((-s,0)) if i%10==7 else DUST)
        for a in range(5,86,10):
            x=s*(a-2)
            for z in range(259,265):
                t.wire(x,-2,z,diode(S) if z==264 else DUST)
            high=153-max(0,a-20) if a<50 else 117
            riser(t,s*a,265,high,1,57 if a<50 else 9,s,
                  {h:4 for h in range(57,high+1,12)})
