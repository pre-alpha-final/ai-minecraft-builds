"""The forge, abutments and chain towers around the vanilla crossing."""
from math import atan2, cos, hypot

import numpy as np

from inferno_circuit import block, machine

X0, X1, Y0, Z0, Z1 = -64, 63, -1, 6, 133
DECK, MID = 17, 70
BRICK = 'polished_blackstone_bricks'
TRIM = 'polished_blackstone'
DARK = 'blackstone'
IRON = 'iron_block'
STEEL = 'deepslate_tiles'
COPPER = 'waxed_cut_copper'
GOLD = 'gold_block'
LIGHT = 'shroomlight'
HOT = block('ochre_froglight', pillar_axis='y')
RED = 'red_nether_brick'
GLASS = 'glass'
LAVA = block('lava',liquid_depth=0)


class Fortress:
    def __init__(self):
        self.blocks = []
        self.a = np.zeros((128,72,128),dtype=np.int16)
        self.material('air')

    def material(self,m):
        b = block(m) if isinstance(m,str) else m
        if b not in self.blocks:
            self.blocks.append(b)
        return self.blocks.index(b)

    def get(self,x,y,z):
        return self.a[x-X0,y-Y0,z-Z0]

    def box(self,x,y,z,X,Y,Z,m):
        a,b = sorted((x+64,X+64))
        c,d = sorted((y+18,Y+18))
        e,f = sorted((z+64,Z+64))
        assert 0<=a<=b<128 and 0<=c<=d<72 and 0<=e<=f<128,(x,y,z,X,Y,Z)
        self.a[a:b+1,c:d+1,e:f+1] = self.material(m)

    def set(self,x,y,z,m):
        self.box(x,y,z,x,y,z,m)


def tower(t,x,z,r,h):
    # Octagonal blast furnaces with a recessed orange shaft between ribs.
    b = t.box
    for i in range(-r-1,r+2):
        for j in range(-r-1,r+2):
            a,c = sorted((abs(i),abs(j)))
            d = max(c,a+c-r//2)
            X,Z = x+i,z+j
            if d>r+1:
                continue
            if d<=r:
                b(X,-17,Z,X,h-3,Z,BRICK if d==r else DARK)
                if d==r and a<=2:
                    b(X,2,Z,X,h-6,Z,RED)
                    if a==0:
                        b(X,3,Z,X,h-7,Z,LIGHT)
                    for k in range(5,h-5,6):
                        b(X,k,Z,X,k+1,Z,STEEL if a!=1 else COPPER)
                if d==r-1:
                    b(X,h-2,Z,X,h,Z,COPPER)
                if d<=r-2:
                    t.set(X,h-2,Z,LAVA)
            if d==r+1 and a in (2,r//2):
                b(X,-16,Z,X,h+1,Z,TRIM)
                for k in range(-12,h,5):
                    t.set(X,k,Z,IRON if k%2 else COPPER)
            if d>=r:
                for k in (-2,0,1,h-6,h-4,h-3,h-2):
                    t.set(X,k,Z,COPPER if k in (0,h-4) else STEEL)
                if a%3!=1:
                    b(X,h-1,Z,X,h+1,Z,BRICK)
                    t.set(X,h+2,Z,COPPER if a else HOT)
    for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
        X,Z = x+dx*(r-1),z+dz*(r-1)
        b(X-1,h,Z-1,X+1,h+3,Z+1,STEEL)
        b(X,h+1,Z,X,h+6,Z,COPPER)
        t.set(X,h+4,Z,HOT)
        t.set(X,h+7,Z,block('lightning_rod',facing_direction=1))


def bank(t,s):
    def z(i):
        return i if s>0 else -i-1

    def b(x,y,i,X,Y,I,m):
        t.box(x,y,z(i),X,Y,z(I),m)

    def p(x,y,i,m):
        t.set(x,y,z(i),m)

    # Stepped escarpment, plaza and a continuous full-width stair.
    for i in range(20,64):
        h = max(-17,min(0,46-i))
        width = 60 if i<36 else 59-(i-36)
        b(-width,-17,i,width,h-1,i,DARK)
        b(-width,h,i,width,h,i,BRICK if i%4 else STEEL)
        b(-7,h,i,7,h,i,TRIM if i<=46 else block('polished_blackstone_brick_stairs',
          weirdo_direction=3 if s>0 else 2,upside_down_bit=False))
        for d in (-1,1):
            b(d*8,h,i,d*9,h+1,i,COPPER if i%5==1 else BRICK)
            p(d*8,h+1,i,HOT if i%5==1 else STEEL)
            p(d*6,h,i,COPPER if i%3 else LIGHT)
            if i>=35:
                for x in range(12,width-2,6):
                    b(d*x,h,i,d*(x+1),h+1,i,STEEL)
                    p(d*x,h+1,i,COPPER if i%4 else LIGHT)
    b(-21,0,20,21,0,39,TRIM)
    for d in (-1,1):
        for x in (8,9):
            b(d*x,1,20,d*x,1,39,'air')
        # Inlaid chevrons from each control court to the two lanes.
        for i in range(27,40):
            for x in range(1,21):
                if (x+i)%7==0:
                    p(d*x,0,i,BRICK)
        for x in range(1,16):
            p(d*x,0,30,COPPER if x%4 else HOT)
        for i in range(20,31):
            for x in (12,15):
                p(d*x,0,i,COPPER if i%3 else LIGHT)
            for x in (13,14):
                p(d*x,0,i,STEEL if i%2 else BRICK)
        tower(t,d*31,z(28),9,45)
        tower(t,d*51,z(26),6,25)
        tower(t,d*21,z(49),6,19)
        # Hanging vertical melt channels. The basin receives all falls.
        for x in (27,35,48,54):
            h = 21 if x<40 else 12
            b(d*(x-2),-16,16,d*(x+2),h,19,STEEL)
            b(d*(x-1),-16,16,d*(x+1),h-1,16,LAVA)
            for k in range(-12,h,7):
                b(d*(x-2),k,15,d*(x+2),k,15,COPPER)
                p(d*x,k,15,HOT)
        # Outboard gantries, angled shoes and hanging counterweights.
        for i in range(20):
            y = 10+round(22*(i/19)**2)
            b(d*24,y,i,d*25,y+1,i,TRIM)
            b(d*24,y+2,i,d*25,y+2,i,COPPER if i%4==0 else STEEL)
            if i%4==2:
                b(d*24,0,i,d*24,y-1,i,IRON)
                for k in range(1,y,4):
                    p(d*24,k,i,GOLD)
                b(d*21,-1,i,d*25,-2,i,STEEL)
                p(d*24,0,i,LIGHT)
            if i%5<3:
                b(d*26,y,i,d*26,y+1,i,COPPER)
        for i in (0,10,19):
            b(d*24,-8,i,d*24,-2,i,IRON)
            b(d*23,-10,i,d*25,-8,i,BRICK)
            b(d*23,-9,i,d*25,-9,i,COPPER)

    # Portal trusses and gear faces, visible from both courts.
    for d in (-1,1):
        b(d*18,1,19,d*21,23,24,BRICK)
        for y in range(2,24,4):
            b(d*18,y,19,d*21,y,24,COPPER)
            b(d*19,y,18,d*20,y,25,HOT)
        b(d*9,2,23,d*10,13,24,BRICK)
        b(d*9,3,25,d*10,10,25,COPPER)
        for k in range(4):
            b(d*(18-k),10+k,23,d*18,11+k,24,STEEL)
    b(-21,14,18,21,17,24,BRICK)
    for y in (14,17):
        b(-21,y,17,21,y,25,COPPER)
    for x in range(-20,21):
        if x%3!=0:
            b(x,18,18,x,19,24,TRIM)
            p(x,20,24,LIGHT if x%3==1 else COPPER)
        if x%4==0:
            b(x,15,17,x,16,25,HOT)
    for x in range(-10,11):
        for y in range(-10,11):
            a,r = atan2(y,x),hypot(x,y)
            if r<=7.9 or (r<10 and cos(12*a)>.15):
                m = GOLD if r<1.6 else STEEL if r<3 else HOT if r<4 else COPPER
                if 4<=r<6.4 and cos(8*a)<.35:
                    m = RED
                b(x,23+y,19,x,23+y,23,m)
                if r<3 or 6.4<=r<=7.7:
                    b(x,23+y,18,x,23+y,24,GOLD if r<2 else TRIM)
    for x,m in ((-4,'emerald_block'),(3,'red_concrete')):
        b(x-1,0,26,x+1,0,27,m)
        b(x-1,1,25,x+1,2,25,GLASS)
        p(x,2,25,m)
        p(x,3,25,HOT)

def build():
    t = Fortress()
    b = t.box
    b(-64,-18,-64,63,-18,63,STEEL)
    b(-63,-17,-22,62,-16,22,BRICK)
    b(-62,-17,-21,61,-16,21,LAVA)
    for s in (-1,1):
        bank(t,s)
        # Seal every stream against the front of the spillway.
        for d in (-1,1):
            for x in (27,35,48,54):
                for i in range(-15,21 if x<40 else 12):
                    if (i+12)%7:
                        b(d*(x-1),i,15 if s>0 else -16,d*(x+1),i,15 if s>0 else -16,'orange_stained_glass')
    for d in (-1,1):
        # The actual lateral repeaters are visible through glass covers.
        # The slider pockets have roofs but the two central cells are open.
        for x,X in [(7,12),(15,21)]:
            b(d*x,-2,-20,d*X,-1,19,STEEL)
            b(d*x,1,-20,d*X,1,19,GLASS)
        for x in (12,15):
            b(d*x,1,-22,d*x,4,21,GLASS)
            for z in range(-20,20):
                if z%4==0:
                    b(d*x,1,z,d*x,4,z,COPPER)
                    t.set(d*x,3,z,LIGHT)
                t.set(d*x,5,z,BRICK if z%4 else GOLD)
        for z in range(-20,20):
            b(d*21,-1,z,d*21,2,z,COPPER if z%4==0 else BRICK)
            t.set(d*21,1,z,LIGHT if z%4==2 else TRIM)
            if z%4==2:
                for x in (9,18):
                    b(d*x,-3,z,d*(x+1),-2,z,COPPER)
        # Keep the control and drive compartment sealed on both ends.
        end = 20 if d>0 else -21
        b(-11,1,end,11,5,end,GLASS)
        b(-6,1,25*d,6,1,end,GLASS)
        # Seal the service shelves behind the gatehouse, including the
        # glass lids above the piston banks. Only the two doors pass.
        for x,X in [(-23,-15),(-12,12),(15,23)]:
            b(x,1,22*d,X,7,22*d,GLASS)
            b(x,8,22*d,X,8,22*d,STEEL)
        for sign in (-1,1):
            b(7*sign,1,d*24,20*sign,1,d*25,GLASS)
            for z in (d*23,d*26):
                b(sign*12,1,z,sign*15,1,z,block('polished_blackstone_brick_stairs',
                  weirdo_direction=2 if (z==23 or z==-26) else 3,upside_down_bit=False))
            b(sign*15,2,d*22,sign*18,2,end,'orange_stained_glass')
            b(sign*13,10,d*18,sign*14,10,d*18,'lime_stained_glass')
            b(sign*13,10,d*22,sign*14,10,d*22,'lime_stained_glass')
        # Signal gallery, lamps and the timing column behind smoked glass.
        for x in range(0,13,4):
            t.set(x,10,d*18,'orange_stained_glass')
    b(-6,-2,-20,6,-1,19,BRICK)
    for d in (-1,1):
        b(d*6,1,-20,d*6,9,19,GLASS)
        b(d*7,8,-20,d*7,9,19,STEEL)
    for z in range(-20,20):
        if z%5==0:
            b(-6,9,z,6,9,z,COPPER)
            for x in (-6,6):
                b(x,1,z,x,9,z,TRIM)
                t.set(x,7,z,LIGHT)

    parts = machine()
    # Reserve headroom on every slope, and leave the note blocks audible.
    for (x,y,z),part in parts.items():
        if part.name in ('minecraft:redstone_wire','minecraft:noteblock') and (x,y+1,z) not in parts:
            if any((x+dx,y+1,z+dz) in parts for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))) or part.name.endswith('noteblock'):
                t.set(x,y+1,z,'air')
    # Close the apertures beside the launch feed inclines.
    for d in (-1,1):
        for x in (-6,6):
            b(x,4,22*d,x,7,22*d,GLASS)
    for pos,part in parts.items():
        t.set(*pos,part)
    return t
