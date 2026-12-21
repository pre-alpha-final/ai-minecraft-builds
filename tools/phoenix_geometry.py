"""Parametric feather surfaces, temple masonry and redstone hardware in local XYZ."""
from math import ceil, cos, hypot, pi, sin, sqrt

import numpy as np

from generate_skyline_cyclone import Block, state_block

X0, X1, Y0, Z0, Z1 = -96, 95, -1, 8, 151
BRICK = 'polished_blackstone_bricks'
DARK = 'blackstone'
TRIM = 'polished_blackstone'
OB = 'obsidian'
GOLD = 'gold_block'
LIGHT = 'shroomlight'
HOT = 'glowstone'
WINE = 'nether_brick'
RED = 'red_nether_brick'
FIRE = 'red_concrete'
SUN = 'yellow_concrete'
AMBER = 'orange_concrete'
LAMP = 'redstone_lamp'
LAVA = state_block('minecraft:lava', liquid_depth=0)
ROCKETS = [(x, 12, 67) for i in (15, 19, 23, 27) for x in (i, -1-i)]


class Temple:
    def __init__(self):
        self.a = np.full((192, 142, 144), -1, dtype=np.int16)
        self.blocks = []
        self.ids = {}
        self.cues = {}
        self.wing = set()

    def material(self, name):
        b = Block('minecraft:'+name) if isinstance(name, str) else name
        if b not in self.ids:
            self.ids[b] = len(self.blocks)
            self.blocks.append(b)
        return self.ids[b]

    def box(self, x, y, z, u, v, w, name):
        assert X0 <= x <= u <= X1 and Y0 <= y <= v <= 140 and Z0 <= z <= w <= Z1, (x,y,z,u,v,w)
        self.a[x-X0:u-X0+1, y-Y0:v-Y0+1, z-Z0:w-Z0+1] = self.material(name)

    def put(self, x, y, z, name):
        self.box(x,y,z,x,y,z,name)

    def get(self, x, y, z):
        return int(self.a[x-X0,y-Y0,z-Z0])

    def power(self, key, x, y, z):
        self.put(x, y, z, OB)
        self.cues.setdefault(key, set()).add((x, y, z))

    def lamp(self, key, x, y, z):
        self.put(x, y, z, LAMP)
        self.power(key, x, y, z+1)

    def ball(self, center, radii, material):
        x,y,z = center
        rx,ry,rz = radii
        for i in range(ceil(x-rx), int(x+rx)+1):
            for j in range(ceil(y-ry), int(y+ry)+1):
                f = 1-((i-x)/rx)**2-((j-y)/ry)**2
                if f < 0:
                    continue
                d = rz*sqrt(f)
                self.box(i, j, ceil(z-d), i, j, int(z+d), material)


def plume(t, start, bend, tip, width, depth, palette, mirror=False, wing=False):
    """Sweep a lens along a quadratic curve. Outer vanes taper to a sharp quill."""
    a,b,c = (np.array(p, float) for p in (start,bend,tip))
    samples = ceil(2.5*(np.linalg.norm(b-a)+np.linalg.norm(c-b)))
    cells = {}
    for u in np.linspace(0, 1, samples+1):
        p = a*(1-u)**2 + 2*b*u*(1-u) + c*u*u
        dx,dy,_ = (b-a)*(1-u)+(c-b)*u
        length = hypot(dx,dy)
        r = max(.32, width*sin(pi*(.08+.92*u))**.74)
        for d in np.arange(-r, r+.25, .42):
            x = round(p[0]-dy*d/length)
            y = round(p[1]+dx*d/length)
            if wing:
                x = min(79,max(0,x))
            v = min(1,abs(d)/r)
            span = max(.45, depth*sqrt(1-v*v)*sqrt(r/width))
            z = round(p[2]-span)
            far = round(p[2]+span)
            col = 0 if v>.83 else 1 if v>.57 else 2 if v>.19 else 3
            if u>.87 and col:
                col = min(3,col+1)
            old = cells.get((x,y))
            if old is None or (z,-col) < (old[0],-old[2]):
                cells[x,y] = z,far,col
    for (x,y),(z,far,col) in cells.items():
        for i in (x,-1-x) if mirror else (x,):
            t.box(i,y,z,i,y,far,palette[col])
            if wing:
                t.wing.add((i,y))


def phoenix(t):
    # Solar disc, open spokes and the broken outer ring behind the crown.
    for i in range(96):
        theta = i*pi/48
        for r in np.arange(25, 34 if i%4==0 else 28, .4):
            x,y = round(-.5+r*cos(theta)),round(104+r*sin(theta))
            t.box(x,y,134,x,y,135, GOLD if i%4 else HOT)
    for r,mat in [(23,GOLD),(25,HOT),(27,GOLD),(30,AMBER)]:
        for i in range(768):
            if r==30 and i%96>62:
                continue
            t.put(round(-.5+r*cos(i*pi/384)),round(104+r*sin(i*pi/384)),133,mat)

    # Seven flight feathers per side. Layer shorter coverts over the root of each fan.
    flame = (WINE,RED,FIRE,AMBER)
    gold = (RED,FIRE,AMBER,SUN)
    white = (FIRE,AMBER,GOLD,HOT)
    for j,(end,high) in enumerate([(49,37),(60,44),(69,53),(76,64),(79,78),(77,92),(69,108)]):
        plume(t,(7,56+2*j,127),(34+j*2,39+5*j,134-j),(end,high,122-j),
              6.3,4.0, flame if j%2==0 else gold,True,True)
    for j,(end,high) in enumerate([(32,40),(44,46),(54,53),(61,63),(65,75),(64,87),(55,99)]):
        plume(t,(6,54+2*j,123),(25+j*2,43+5*j,127-j),(end,high,118-j),
              5.2,3.8, gold if j%2==0 else flame,True,True)
    for j in range(6):
        plume(t,(5,57+2*j,120),(20+2*j,50+4*j,118),(29+3*j,50+j*7,113),
              4.1,3.3,white if j==5 else gold,True,True)
    assert min(x for x,y in t.wing)==-80 and max(x for x,y in t.wing)==79

    # Inlaid rows follow the actual rounded front surface, including the swept tips.
    lamp_sites = []
    for x in range(12,80):
        ys = sorted(y for i,y in t.wing if i==x)
        bands = [0.18,0.44,0.74,0.91] if x<65 else [0.22,0.64]
        for r in bands:
            y = ys[round((len(ys)-1)*r)]
            for j in range(y-1,y+2):
                if (x,j) not in t.wing:
                    continue
                for i in (x,-1-x):
                    lamp_sites.append((f'wing{(x-12)//4}',i,j))

    # Separate curling tail streamers spill over the top of the sanctuary.
    for j in range(4):
        plume(t,(3,54,125),(44-8*j,35,119),(35-10*j,25-j*2,104-j),
              4.8-j*.3,3.5,flame if j%2==0 else gold,True)
    t.ball((-.5,59,122),(13,19,10),RED)
    for j in range(4):
        plume(t,(5,72-j*4,117),(18,66-j*4,115),(6,55-j*4,112),
              4.2,3,gold if j%2==0 else flame,True)
    # S-curved neck, swept crown, brow and downturned eagle bill, seen in profile.
    for j in range(16):
        t.ball((-.5-2*sin(j*pi/13),68+j,120-j*.28),(8-j*.17,6,6),FIRE)
    for j in range(5):
        plume(t,(1,81,117),(-12,82+j*3,111),(-24+j*4,90+j*4,111),
              3.2,2.4,gold if j%2 else flame)
    t.ball((2,81,114),(9,8,7),AMBER)
    plume(t,(4,82,111),(17,82,108),(17,74,108),3.7,3.4,(WINE,AMBER,SUN,GOLD))
    plume(t,(7,78,111),(12,75,108),(16,76,108),1.6,2,(WINE,RED,AMBER,SUN))
    for j in range(3):
        plume(t,(4,80-j*2,110),(-6,78-j*3,111),(-12+j*2,72-j*4,111),
              3,2.3,white if j==2 else gold)
    t.ball((4,82,107),(4,2.6,2),OB)
    t.ball((4,82,105),(2.6,1.8,1),SUN)
    plume(t,(9,84,105),(1,84,104),(-9,92,105),1.7,1.3,white)
    for x in range(3,6):
        for y in range(81,84):
            t.lamp('eye',x,y,104)
    t.put(5,83,103,HOT)
    for key,x,y in lamp_sites:
        row = t.a[x-X0,y-Y0,:138-Z0]
        t.lamp(key,x,y,int(np.flatnonzero(row>=0)[0])+Z0)

    # Faceted breastplate with paired sticky piston shutters. Each moves one tile.
    for x in range(-10,10):
        for y in range(46,71):
            r = abs(x+.5)+abs(y-58)*.76
            if r<=9.7:
                t.box(x,y,108,x,y,115,OB)
                t.put(x,y,107, GOLD if r>8 else AMBER if r>6 else WINE)
                if 5.2<r<=7.2 and not (abs(x+.5)<3 and 53<=y<=63):
                    t.lamp('heart',x,y,106)
    for y in range(53,64):
        for x,s in [(-1,-1),(0,1)]:
            t.put(x,y,106,'air')
            t.put(x,y,107,HOT if y%3 else LIGHT)
            t.put(x+s,y,106,GOLD if y in (53,58,63) else 'chiseled_polished_blackstone')
            t.put(x+2*s,y,106,state_block('minecraft:sticky_piston',facing_direction=4 if s<0 else 5))
            t.power('shutters',x+2*s,y,107)
            t.put(x+2*s,y,105,GOLD)
            t.put(x+s,y,105,RED)


def grounds(t):
    # A basalt caldera with a jagged lip, gold border and incandescent fissures.
    for x in range(X0,X1+1):
        for z in range(Z0,Z1+1):
            u = abs(x+.5)
            if z<32 and u>22+(z-8)*2.8:
                continue
            r = hypot(u,(z-82)*1.3)
            edge = max(u-68, z-133, 31-z)
            h = max(0, round(edge*.69+2*sin(x*.4)+1.2*sin(z*.56)+2*cos(x*.17+z*.3)))
            if edge<0 or z<32:
                h = 0
            t.box(x,-1,z,x,h-1,z,DARK)
            if h:
                t.put(x,h-1,z,TRIM if (x*z)%5 else OB)
            elif min(abs(r-47),abs(r-50),abs(r-66))<.67:
                t.put(x,-1,z,GOLD if r<49 else RED)
            elif u>13 and abs(8*sin(.12*x+.04*z)+5*cos(.17*z-.07*x))<1.6:
                t.put(x,-1,z,'magma')
            elif (x+z)%6==0:
                t.put(x,-1,z,BRICK)

    # Terrace stair, altar, and the central path to the two reload galleries.
    for z in range(8,81):
        h = min(z-8,7) if z<56 else min(11,7+(z-55)//2)
        w = 9 if z<17 else 17 if z<=31 else 6
        t.box(-w,0,z,w-1,h,z,BRICK)
        for x in range(-w,w):
            u=abs(x+.5)
            top = TRIM if u<w-2 else GOLD if u<w-1 else RED
            if u<4 and z%6 in (0,1):
                top = WINE
            t.put(x,h,z,top)
        if z>=32 and z%3==0:
            for x in (-5,4):
                t.put(x,h,z,LAMP)
                t.power(f'path{(z-32)//6}',x,h-1,z)
    for x in (-2,2):
        t.put(x,8,26,GOLD if x==2 else 'emerald_block')
    t.put(2,9,26,state_block('minecraft:stone_button',button_pressed_bit=False,facing_direction=1))
    t.put(-2,9,26,state_block('minecraft:lever',lever_direction='up_north_south',open_bit=False))

    for s in (-1,1):
        def slab(a,y,z,b,v,w,mat):
            t.box(a if s==1 else -b-1,y,z,b if s==1 else -a-1,v,w,mat)

        # Side galleries, tiered cornices, and recessed launch mouths.
        slab(6,0,63,31,11,71,BRICK)
        for y in (2,8,10):
            slab(6,y,62,32,y,72,GOLD if y==8 else TRIM)
        for z in (63,71):
            slab(6,11,z,31,11,z,GOLD)
        for x in (15,19,23,27):
            slab(x-1,12,66,x+1,12,68,RED)
            slab(x,12,66,x,12,66,GOLD)
            slab(x,11,67,x,11,67,OB)
            slab(x,12,67,x,12,67,state_block('minecraft:dispenser',facing_direction=1,triggered_bit=False))
            t.power(f'rocket{(x-15)//4}',x if s==1 else -x-1,11,67)

        # Twin shrines either side of the processional stair.
        for j in range(9):
            slab(0,0,83+3*j,64-j*3,11+2*j,141-j,BRICK)
            slab(0,10+2*j,82+3*j,65-j*3,10+2*j,142-j,TRIM)
            slab(0,11+2*j,83+3*j,64-j*3,11+2*j,83+3*j,GOLD if j%2==0 else RED)
        slab(0,0,81,12,11,83,BRICK)
        for j in range(17):
            h = 11+j
            z = 82+j
            slab(0,h,z,11,h,108,TRIM)
            slab(8,h,z,9,h,z,GOLD)
            for x in (5,6):
                i = x if s==1 else -x-1
                t.put(i,h,z,LAMP)
                t.power(f'stair{j//2}',i,h-1,z)
        for u,z,height in [(15,22,12),(10,40,15),(10,55,17),(34,68,22),
                           (47,82,28),(61,87,33),(72,108,38),(85,126,42)]:
            # Faceted obelisks with inset vertical slits, collars and crystal tips.
            for j in range(height):
                width = 3 if j<4 or j in (height-6,height-5) else 2 if j<height-3 else 1
                mat = GOLD if j in (3,height-5,height-2) else TRIM if width==3 else BRICK
                slab(u-width,j,z-width,u+width,j,z+width,mat)
                if 4<=j<height-6:
                    slab(u,j,z-width,u,j,z-width,HOT if j%4 else AMBER)
                    slab(u-width,j,z,u-width,j,z,LIGHT)
            slab(u,height,z,u,height+1,z,LIGHT)

        # Each lava cascade and its glass, cap, sill and jambs share one structure.
        for u,z,base,top in [(24,79,1,25),(54,78,1,31),(80,99,1,42)]:
            slab(u-6,0,z,u+6,top+1,z+9,BRICK)
            for y in (base,top,top+2):
                slab(u-7,y,z-1,u+7,y,z+10,TRIM if y!=top else GOLD)
            slab(u-4,base+1,z,u+4,top-1,z,'glass')
            slab(u-4,base+1,z+1,u+4,top-1,z+1,LAVA)
            for x in (u-5,u+5):
                slab(x,base+1,z-1,x,top-1,z-1,RED)
                slab(x,top+3,z,x,top+5,z+2,GOLD)

        # Spires along the sanctuary and braziers at the top landing.
        for u in (13,20,27,34):
            slab(u-2,27,108,u+2,28,113,GOLD)
            slab(u-1,29,109,u+1,35,112,RED)
            slab(u-2,36,108,u+2,36,113,TRIM)
            slab(u-1,37,109,u+1,38,112,LIGHT)
            slab(u,39,110,u,40,111,HOT)
