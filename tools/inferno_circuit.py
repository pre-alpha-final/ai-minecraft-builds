"""Inferno Crossing. All dimensions relative to the deck and canyon center.

Each bank has its own rotated copy of the drive train. Only the two inputs,
memory cell, timing lines and interlocks are shared. No game code runs here.
"""

from generate_skyline_cyclone import state_block

E, W, S, N = (1, 0), (-1, 0), (0, 1), (0, -1)
BACK = {E: 'west', W: 'east', S: 'north', N: 'south'}
BASE = 'polished_blackstone'
LAMP = 'redstone_lamp'
TILE = 'waxed_cut_copper'


def block(name, **states):
    return state_block('minecraft:'+name, **states)


DUST = block('redstone_wire', redstone_signal=0)
TORCH = block('redstone_torch', torch_facing_direction='top')
BUTTON = block('stone_button', facing_direction=1, button_pressed_bit=False)
GATE = block('warped_fence_gate', direction=0, open_bit=False, in_wall_bit=False)


def diode(d, ticks=1):
    return block('unpowered_repeater', **{'minecraft:cardinal_direction': BACK[d]}, repeater_delay=ticks-1)


def subtract(d):
    return block('unpowered_comparator', **{'minecraft:cardinal_direction': BACK[d]},
                 output_lit_bit=False, output_subtract_bit=True)


def machine():
    cells = {}

    def put(x, y, z, material):
        value = block(material) if isinstance(material, str) else material
        old = cells.setdefault((x,y,z), value)
        assert old == value, (x,y,z,old,value)

    def wire(x, y, z, part=DUST, base=BASE):
        put(x,y-1,z,base)
        put(x,y,z,part)

    # A redstone block slides one cell. Subtract a full-strength inhibit
    # input from either button bus while the opposite transition settles.
    put(-1,0,0,'redstone_block')
    for s,x,u in [(-1,-1,22),(1,0,13)]:
        facing = (-s,0)
        put(x+s,0,0,block('piston', facing_direction=4 if s < 0 else 5))
        wire(x+2*s,0,0,subtract(facing))
        for z in range(-26,27):
            part = diode((0,-1 if z>0 else 1)) if abs(z) in (1,5,13,22,25) else DUST
            if abs(z)==26:
                wire(x+3*s,1,z,BUTTON,'emerald_block' if s<0 else 'red_concrete')
            else:
                wire(x+3*s,0,z,part)
        # Read the opposite position. Fold the long reset delay back on
        # itself. A shorter parallel path inhibits Deploy before Retract
        # becomes available, even when both stations are used at once.
        for i in range(1,u+1):
            wire(-1-x,0,s*i,DUST if i==u or (s<0 and i==5) else diode((0,s),4))
            wire(x+2*s,0,s*i,DUST if i==u or (s<0 and i==5) else diode((0,-s),4))
        for i in (1,2):
            wire(-1-x+i*s,0,s*u,diode((s,0),4))
            if s<0:
                wire(-1-x+i*s,0,-5,diode(W))

    # Fast ON and delayed OFF. The fast path and the 8-second hold line
    # meet at an isolated OR junction. It feeds gates before deck drives.
    wire(0,0,1,diode(S))
    put(0,0,2,BASE)
    put(0,1,2,TORCH)
    put(0,2,2,BASE)
    put(0,3,2,TORCH)
    wire(1,3,2)
    wire(2,3,2)
    wire(3,3,2,diode(E))
    wire(4,3,2)
    for z in range(-8,2):
        wire(2,3,z,DUST if z==-8 else diode(N,4))
        wire(4,3,z,DUST if z==-8 else diode(S,4))
    wire(3,3,-8,diode(E,4))
    wire(4,3,3,diode(S))
    put(4,3,4,BASE)
    put(4,4,4,TORCH)
    wire(3,4,4)
    wire(3,5,3)
    wire(3,6,2)
    wire(3,6,1,diode(N))
    wire(4,3,5)
    for x in range(-6,7):
        wire(x,3,6,diode(W) if x==0 else DUST)

    # Gate enable. Four terminal signals are inverted on the abutments
    # and ORed with the inverse of the hold timer. Only all-low opens.
    for x in range(-7,8):
        if x:
            wire(x,6,0,diode(E if x<0 else W) if abs(x)==1 else DUST)
    put(0,6,0,BASE)
    put(0,7,0,TORCH)

    for sign in (-1,1):
        # u increases from the middle towards the station. Positive v is
        # the arriving lane. Negative v is the departing wave.
        def pos(v,y,u):
            return sign*v, y, u if sign==1 else -1-u

        def p(v,y,u,m):
            put(*pos(v,y,u),m)

        def w(v,y,u,m=DUST,base=BASE):
            wire(*pos(v,y,u),m,base)

        outward, inward = (0,sign), (0,-sign)
        # One delay per quartet. The fourth row crosses an isolation
        # repeater instead of the adjacent three-cell dust manifold.
        for i in range(40):
            u = 19-i
            for v,step in [(-11,-1),(-16,1)]:
                dx = step*sign
                p(v,0,u,block('sticky_piston',facing_direction=4 if dx==1 else 5))
                p(v+step,0,u,TILE)
                w(v-step,0,u,diode((dx,0)))
                w(v-2*step,0,u,diode((dx,0)) if i%4==3 else DUST)
                if i%4 in (1,3):
                    w(v-3*step,0,u,diode((dx,0),2 if i%4==1 else 1))
                w(v-4*step,0,u,diode(inward,4) if i%4==0 else DUST,
                  LAMP if i%4==2 else BASE)

        # The two outbound feeds step down to the deck plane.
        for u in range(7 if sign==1 else -6,25):
            delay = 4 if u in (9,10,11,12) else 1 if u in (8,18) or (sign<0 and u==-4) else 0
            w(-6,3-max(0,u-21),u,diode(outward,delay) if delay else DUST)
        for v in range(-20,-6):
            w(v,0,24,diode((-sign,0)) if v==-13 else DUST)
        for v in (-7,-20):
            for u in (23,22,21,20):
                w(v,0,u,diode(inward,2 if v==-7 and u==22 else 1))

        # Carry the actual ends of the four spines up the gate towers.
        for v in (7,20):
            w(v,0,20,diode(outward))
            for y in range(6):
                p(v,y,21,TORCH if y%2 else BASE)
            p(v,6,21,BASE)
        for v in range(8,21):
            w(v,6,20,diode((-sign,0)) if v==13 else DUST)
        for u in range(1 if sign==1 else 0,21):
            w(7,6,u,diode(inward) if u in (4,15,19) else DUST)

    # A common overhead line descends the four jambs on each side.
    put(0,8,0,BASE)
    for s in (-1,1):
        for i in range(1,14):
            wire(0,8,s*i,diode((0,s)) if i in (1,10) else DUST)
        for t in (-1,1):
            for v in range(1,16):
                wire(t*v,8,s*13,diode((t,0)) if v in (2,10) else DUST)
            end = 20 if s>0 else 21
            for v in (12,15):
                for i in range(14,end+1):
                    wire(t*v,min(8,2+end-i),s*i,DUST)
            put(t*16,1,s*end,block('redstone_torch',torch_facing_direction=BACK[(-t,0)]))
            put(t*17,1,s*end,LAMP)
            for v in (13,14):
                put(t*v,1,s*end,GATE)

    # A separate, immediate copy of the memory signal reaches the
    # annunciators while the deck hold is still counting down.
    wire(-1,3,2,diode(W))
    for y in range(3,13):
        put(-2,y,2,BASE if y%2 else TORCH)
    for s in (-1,1):
        d = (0,s)
        def line(x,i,part=DUST,h=12,base=BASE):
            wire(x,h,s*i,part,base)

        for i in range(2*s+1,14):
            line(-2,i,diode(d) if i in (4,11) else DUST)
        for x in range(-8,-2):
            line(x,13)
        for i in range(14,18):
            line(-6,i,h=i-5)
        line(-6,18)
        line(-8,14)
        line(-8,15)
        line(-8,16)
        line(-8,17,diode(d))
        line(-4,14,h=11)
        line(-4,15,diode(d),h=11)
        put(-4,11,16*s,BASE)
        put(-4,12,16*s,TORCH)
        line(-4,17,diode(d))
        for x,dx in [(-7,W),(-5,E)]:
            line(x,18,diode(dx))
            line(x+dx[0],18,subtract(dx))

        # Green lamps over both portals. Amber lamps cascade with the
        # note blocks when the memory resets while gates are still open.
        for x in range(-14,-8):
            line(x,18,diode(W) if x==-10 else DUST,base=LAMP if x<=-13 else BASE)
        for i in range(19,23):
            line(-11,i)
        for x in range(-10,15):
            line(x,22,diode(E) if x in (-8,2,11) else DUST,base=LAMP if x>=13 else BASE)
        # Trim the alarm to a single pulse before the chime cascade.
        line(-3,18)
        line(-2,18,diode(E))
        line(-1,18,subtract(E))
        line(-3,19,diode(d,4))
        line(-3,20)
        line(-2,20,diode(E,4))
        line(-1,20)
        line(-1,19,diode((0,-s)))
        for x in range(0,15):
            line(x,18,diode(E,4) if x%4 in (1,2) else DUST,base=LAMP if x%4==0 else BASE)
            if x%4==0:
                put(x,12,s*19,'noteblock')
                put(x,11,s*19,'gold_block' if x%8==0 else 'stone')
    return cells
