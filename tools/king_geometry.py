'''The King's Deep, second excavation. All positions are left, up, forward.'''
from math import cos, sin, pi, atan2, hypot
import numpy as np
from mountain_geometry import (
    Mountain, terrain, approach, column, block, X0, Y0, Z0, AIR, BRICK, TILE, DARK, BLACK,
    TRIM, GRANITE, STEEL, GOLD, GEM, SILVER, BRONZE, LIGHT, FIRE, TORCH,
)
from king_score import FINAL, tick, STRIKES

BLUE = 'blue_terracotta'
TEAL = 'dark_prismarine'
IVORY = 'smooth_quartz'
RUBY = 'red_nether_brick'
LAMP = 'redstone_lamp'
BULB = 'light_block_15'
SEA = 'sea_lantern'
LEVER = block('lever', lever_direction='up_north_south', open_bit=False)


class Hall(Mountain):
    def __init__(self):
        super().__init__()
        self.lights = {}

    def socket(self, x, y, z, time, target=FIRE):
        self.set(x, y, z, LAMP)
        self.lights[x,y,z] = (time, target)

    def wash(self, x, y, z, time):
        # Invisible lights pick out the carving without replacing its material.
        p = x,y,z
        if not self.get(*p) and p not in self.lights:
            self.lights[p] = time, BULB


def vault(t):
    b = t.box
    b(-102,0,102,102,167,281,BLACK)
    b(-97,1,108,97,162,274,AIR)
    for x in range(-97,98):
        a = abs(x)
        h = 162-max(0,a-32)//2-max(0,a-68)//2
        b(x,h,108,x,164,274,TILE if a%9 else BRICK)
        for z in range(129,270,32):
            # Stepped transverse arches and diagonal ribs between them.
            b(x,h-5,z-3,x,h,z+3,BRICK)
            b(x,h-6,z-1,x,h-5,z+1,BRONZE)
            b(x,h-7,z,x,h-6,z,GOLD)
            for s in (-1,1):
                k = z+s*min(a%32,32-a%32)
                b(x,h-2,k,x,h,k,TRIM)
                t.set(x,h-3,k,BRONZE)
            if a%6 == 0:
                t.socket(x,h-7,z,tick(84)+(96-a)//2, SEA if a%24 == 0 else FIRE)
    for s in (-1,1):
        for z in range(116,273,16):
            column(t,s*93,z,4,1,116)
        for x,z,r,h in [(51,155,5,148),(37,236,4,158),(88,213,5,125),(68,259,5,145)]:
            column(t,s*x,z,r,1,h)
            for y in range(6,h-2,5):
                t.socket(s*(x-r),y,z-r//2,tick(26)+round(y*3.1), SEA if y%20==1 else FIRE)
            for y in (28,60,92,124):
                if y+5 >= h: break
                t.gem(s*x,y,z-r-1,4,BRONZE,GOLD)
                t.socket(s*x,y,z-r-3,tick(26)+round(y*3.1),SEA)
        # Recessed treasury doors under stepped lintels with crossing copper straps.
        for i in range(-15,16):
            x = s*(80+i)
            h = 113-max(0,abs(i)-3)
            b(x,1,232,x,h+5,249,DARK)
            b(x,40,230,x,h,232,'dark_oak_planks' if i%4 else TRIM)
            b(x,h,228,x,h+2,231,GOLD)
            if abs(i) in (0,1,13,14):
                b(x,40,228,x,h,229,GOLD if abs(i)%2 else BRONZE)
            for y in range(41,h):
                if (y-abs(i))%14==0 or (y+abs(i))%14==0:
                    t.set(x,y,229,BRONZE)
            for y in range(44,h+1,6):
                if abs(i) in (2,8,14):
                    t.wash(x,y,226,tick(STRIKES[(y-44)//24],1))
        for y in (61,87):
            t.gem(s*80,y,226,7,GOLD,TEAL)
            t.gem(s*80,y,224,4,GEM,TRIM)
            t.socket(s*80,y,222,tick(78 if y==61 else 79,1),SEA)


def abyss(t):
    # Three nested horseshoe balconies. Each terrace includes a colonnade below.
    for tier in range(3):
        h = 12+tier*12
        r = 34+13*tier
        for s in (-1,1):
            for i in range(151):
                a = pi/2*i/150
                x,z = s*round(r*cos(a)), 145+round((r+19)*sin(a))
                t.box(x-2,h-2,z-2,x+2,h,z+2,BRICK)
                t.box(x-2,h-1,z-2,x+2,h-1,z+2,GOLD)
                if i%15==0:
                    t.box(x-1,1,z-1,x+1,h+2,z+1,TRIM)
                    t.set(x,h+2,z,BRONZE)
            for i in range(0,151,5):
                a = pi/2*i/150
                x,z = s*round(r*cos(a)),145+round((r+19)*sin(a))
                t.socket(x,h+(2 if i%15==0 else 0),z,tick(12+tier*4)+i*4//5,SEA if i%15 else FIRE)
    for z,h in [(156,6),(183,16),(206,25)]:
        for x in range(-76,77):
            d = abs((x+10)%20-10)
            bottom = max(1,h-2-max(0,d-4))
            t.box(x,bottom,z-2,x,h,z+2,BRICK)
            if d>=9:
                t.box(x,1,z-1,x,h+1,z+1,TRIM)
            t.set(x,bottom,z-3,GOLD)
            if x%5==0:
                t.socket(x,h,z-2,tick(10)+abs(x)*3+z-156)
    # A thin unsupported span over the well. Stepped abutments at either end.
    for z in range(124,230):
        d = min(z-124,229-z)
        t.box(-3,44-max(0,12-d),z,3,48,z,BRICK)
        for s in (-1,1):
            t.set(3*s,48,z,BRONZE)
            t.set(3*s,46,z,GOLD)
            t.set(s*abs(z%6-3),48,z,GOLD if z%6 else GEM)
            if z%3==0:
                t.socket(3*s,48,z,tick(2)+round((z-126)*2.65),SEA if z%12 else FIRE)
            if z%12==0:
                t.set(s*3,49,z,GOLD)
    for x in range(-28,29):
        z = 124-max(0,abs(x)-5)//3
        t.box(x,1,106,x,58,z,DARK)
        for k in range(108,z+1):
            t.set(x,58,k,GOLD if (abs(x)+k)%11==0 else TILE)
        if abs(x)>6:
            t.set(x,59,z,TRIM)
            if x%4==0:
                t.socket(x,59,z,tick(1)+abs(x),FIRE)
    for s in (-1,1):
        t.set(6*s,59,122,BRONZE)
        t.set(6*s,60,122,TORCH)
    t.set(0,59,121,TRIM)
    t.set(0,60,121,LEVER)
    for z in range(125,135):
        t.box(-3,48,z,3,182-z,z,BRICK)
        for s in (-1,1):
            t.set(3*s,182-z,z,GOLD)
            if z%3==0:
                t.socket(3*s,182-z,z,tick(2)+(z-126)*3,SEA)


def sun(t):
    # Twenty-four rays in relief and two concentric brass rings.
    for x in range(-61,62):
        for y in range(54,162):
            v = y-108
            r = hypot(x,v)
            angle = atan2(v,x)
            ray = cos(24*angle)
            if r>50 and r>54+6*cos(12*angle): continue
            t.box(x,y,270,x,y,274,BLUE)
            if 26<r<39 or 44<r<47 or (ray>.25 and r>38):
                t.box(x,y,268,x,y,270,GOLD if ray>-.45 or r>44 else BRONZE)
            if 39<=r<=40 or 48<=r<=49:
                t.box(x,y,267,x,y,270,GOLD)
            if x%6==0 and v%6==0 and 24<r<55:
                t.wash(x,y,265,FINAL)
    for i in range(24):
        a = pi*i/12
        x,y = round(43*cos(a)),108+round(43*sin(a))
        t.gem(x,y,266,3 if i%3==0 else 2,GOLD,GEM)
        t.socket(x,y,264,FINAL,SEA if i%3==0 else FIRE)
    for j in range(7):
        t.box(-31+j,42+j,222+j,31-j,48+j,273,STEEL if j%2==0 else TRIM)
        for s in (-1,1):
            t.box(s*(22-j),48+j,222+j,s*(24-j),48+j,270,GOLD)
            t.socket(s*(22-j),48+j,222+j,tick(82+j//4,1)+j%4)
    t.box(-32,1,229,32,47,273,DARK)
    for x in range(-32,33,4):
        t.box(x,2,228,x,44,229,BRONZE)
        t.socket(x,42,228,tick(80)+abs(x)//2)

def idol(t, cx, base, cz, style):
    '''Sculpt at full block resolution, then turn the entire carving towards the lever.'''
    king = style == 'king'
    metal = GOLD if king else BRONZE
    cloth = RUBY if king else (BLUE if style=='axe' else TEAL)
    stone = IVORY if king else LIGHT
    voxels = np.zeros((71,83,65),dtype=np.int16)

    def cut(x,y,z,X,Y,Z,m):
        assert -35<=x<=X<=35 and 0<=y<=Y<83 and -36<=z<=Z<=28
        voxels[x+35:X+36,y:Y+1,z+36:Z+37] = t.material(m)

    def pair(x,y,z,X,Y,Z,m):
        cut(x,y,z,X,Y,Z,m)
        cut(-X,y,z,-x,Y,Z,m)

    if king:
        cut(-30,0,9,30,58,18,TRIM)
        cut(-26,0,0,26,21,15,TILE)
        for i in range(-27,28):
            h = 68-abs(i)//2
            cut(i,40,8,i,h,17,GOLD if i%6==0 else RUBY)
        for i in (21,27):
            pair(i,0,-15,i+3,33,12,TRIM)
            pair(i,28,-16,i+3,30,10,GOLD)
            pair(i+1,3,-16,i+2,27,-15,BRONZE)
        pair(17,21,-17,30,25,11,STEEL)
        pair(18,25,-17,29,25,11,GOLD)
    # Feet planted well forward of bent knees. Chased bronze shinguards.
    k = 8 if king else 0
    pair(3,0,-11-k,15,5,6,TRIM)
    pair(4,1,-12-k,14,4,-9-k,STEEL)
    pair(5,3,-13-k,13,3,-12-k,GOLD)
    pair(5,5,-8-k,13,20,5,STEEL)
    pair(4,16,-9-k,14,22,6,TRIM)
    for h in (6,14,20):
        pair(5,h,-10-k,13,h,-6-k,metal)
    for i in range(5):
        pair(9-i,8+i,-10-k,9-i,9+i,-8-k,GOLD)
        pair(9+i,8+i,-10-k,9+i,9+i,-8-k,GOLD)
    cut(-14,21,-6,14,31,9,cloth)
    for x in range(-14,15,3):
        cut(x,20+abs(x)//5,-7,x,29,-6,metal)
    cut(-16,28,-8,16,31,9,TRIM)
    cut(-15,30,-9,15,30,-8,GOLD)
    cut(-16,32,-6,16,47,10,STEEL)
    for j in range(13):
        pair(j,32+j,-8,j,33+j,-6,GOLD if j%3 else metal)
    # Layered pauldrons, upper arms and wrists.
    pair(15,27,-4,21,46,7,cloth)
    for j in range(11):
        w = min(j//2, (10-j)//2)
        pair(14,41+j,-7-w,22+w,41+j,8,metal if j in (0,5,9) else TRIM)
        pair(16+j%3,41+j,-8-w,18+j%3,41+j,-7-w,GOLD)
    pair(15,33,-7,22,35,5,metal)
    if king:
        pair(16,26,-15,23,32,1,STEEL)
        pair(16,26,-12,23,33,-10,GOLD)
        pair(17,26,-19,23,31,-13,stone)
        for i in (18,20,22):
            pair(i,26,-20,i,29,-18,GRANITE)
    else:
        pair(4,27,-14,21,33,-1,STEEL)
        pair(9,26,-15,12,34,-6,metal)
        pair(1,27,-17,8,33,-11,stone)
        for i in (2,4,6):
            pair(i,27,-18,i,31,-16,GRANITE)
    # Eyes in deep sockets under slanting brows, nose, moustache.
    cut(-10,45,-8,10,62,8,GRANITE)
    cut(-9,53,-10,9,57,-8,BLACK)
    pair(4,54,-11,6,55,-10,GEM if king else SILVER)
    for i in range(2,10):
        pair(i,55+i//4,-12,i,56+i//4,-10,stone)
        pair(i,50-i//3,-16+i//4,i,52-i//3,-9,stone)
    cut(-2,51,-15,2,57,-9,STEEL)
    cut(-2,51,-16,2,53,-15,stone)
    pair(9,48,-10,11,60,4,metal)
    # Five interwoven locks. Cuffs follow the different lengths of the braids.
    for j in range(-2,3):
        bottom = (21 if king else 35)+abs(j)*(6 if king else 3)
        for y in range(bottom,51):
            x = j*4
            z = -12+abs(j)-min(3,(50-y)//5)
            d = (y+j*2)%6
            cut(x-2,y,z,x+2,y,-6,STEEL)
            cut(x-1,y,z-1,x+1,y,z,stone)
            u = x+abs(3-d)-1
            cut(u-1,y,z-2,u,y,z,GRANITE if d<3 else LIGHT)
            if y-bottom in (1,2,9):
                cut(x-2,y,z-3,x+2,y,z,metal)
                if y==bottom+2:
                    cut(x,y,z-4,x,y,z-3,GEM)
    # Crown of seven unequal blades or sweeping helmet horns.
    cut(-12,59,-11,12,63,8,metal if king else TRIM)
    cut(-12,59,-12,12,59,-10,GOLD)
    cut(-10,64,-8,10,65,6,metal)
    if king:
        for i in range(-3,4):
            x = i*4
            h = 80-abs(i)*3
            cut(x-1,61,-12,x+1,h-2,1,GOLD)
            cut(x,64,-13,x,h,-12,GOLD)
            cut(x,63,-14,x,h-5,-13,GEM if i%2==0 else RUBY)
    else:
        for j in range(8):
            pair(11+j,60+j,-6,13+j,63+j+j//2,-2,stone if j>1 else GOLD)
        cut(-6,66,-6,6,67,5,TRIM)
        cut(-1,60,-12,1,68,1,GOLD)
    for j in range(-3,4):
        h = 3-abs(j)
        cut(j,62-h,-14,j,62+h,-12,GEM if h else GOLD)
    if not king:
        cut(-1,3,-16,1,35,-14,BRONZE)
        cut(0,3,-17,0,35,-16,GOLD)
        for i in range(13):
            lo = 7-i//2 if style=='axe' else 3+int(i==12)
            hi = 13+i//3 if style=='axe' else 12-int(i==12)
            pair(i,lo,-19,i,hi,-13,STEEL if style=='axe' else TRIM)
            pair(i,lo,-20,i,lo+1,-19,SILVER if style=='axe' else GOLD)
            pair(i,hi,-20,i,hi,-19,GOLD)
            if i in (8,10) and style=='hammer':
                pair(i,lo,-20,i,hi,-19,GOLD)
        cut(-2,8,-21,2,11,-19,GEM)

    angle = atan2(cx,cz-120)
    x,z = np.mgrid[-41:42,-41:42]
    width = 1.0 if king else .72
    u = np.rint((x*cos(angle)-z*sin(angle))/width).astype(int)
    w = np.rint(z*cos(angle)+x*sin(angle)).astype(int)
    for a,c,i,j in zip(x.flat,z.flat,u.flat,w.flat):
        if not (-35<=i<=35 and -36<=j<=28): continue
        row = voxels[i+35,:,j+36]
        ys = np.flatnonzero(row)
        if not len(ys): continue
        t.a[cx+a-X0,base+ys-Y0,cz+c-Z0] = row[ys]
    # Cast light onto the foremost surface of each carving in its own frame.
    for i in range(-30,31,3 if king else 4):
        for y in range(1,82,3 if king else 4):
            surface = np.flatnonzero(voxels[i+35,y])
            if not len(surface): continue
            j = int(surface[0])-36-2
            X = cx+round(i*width*cos(angle)+j*sin(angle))
            Z = cz+round(j*cos(angle)-i*width*sin(angle))
            time = FINAL if king else tick(42 if style=='axe' else 57)+6*y
            t.wash(X,base+y,Z,time)


def gate_plinths(t):
    # The shared gate starts the statue platforms at y=20. Carry both the
    # platforms and the wider boot prints down into the Classic Flat ground.
    for s in (-1,1):
        t.box(s*21,-1,36,s*52,19,60,BRICK)
        for x in (21,50):
            t.box(s*x,20,37,s*(x+2),28,55,DARK)
        for h in (22,26,28):
            t.box(s*21,h,36,s*52,h,55,GOLD if h==26 else BRONZE)
        # Broad stepped foot, corner piers, and a recessed panel under each gem.
        for h in range(4):
            t.box(s*(18+h),-1,32+h,s*(55-h),h,56,TRIM if h%2 else TILE)
        for x in (21,30,40,49):
            t.box(s*x,4,34,s*(x+2),19,36,TRIM)
            t.box(s*(x+1),5,33,s*(x+1),18,34,BRONZE)
        for h in (4,19):
            t.box(s*20,h,33,s*53,h,37,TILE)
            t.box(s*21,h,33,s*52,h,33,BRONZE)
        for x in (26,36,46):
            t.gem(s*x,12,35,3,GOLD,TEAL)
            t.set(s*x,12,33,FIRE)


def build():
    t = Hall()
    terrain(t)
    vault(t)
    approach(t)
    gate_plinths(t)
    abyss(t)
    sun(t)
    for s in (-1,1):
        for a,z,h,style in [(69,180,36,'axe'),(50,227,41,'hammer')]:
            x = a*s
            for i in range(-25,26):
                r = min(24,36-abs(i))
                t.box(x+i,1,z-r,x+i,h-1,z+r,DARK)
                for j in (6,17,h-4):
                    t.box(x+i,j,z-r-1,x+i,j+1,z+r,BRONZE if j<h-4 else GOLD)
                    if i%5==0:
                        t.socket(x+i,j,z-r-1,tick(18)+j*6+abs(i)*2)
            idol(t,x,h,z,style)
    idol(t,0,55,248,'king')
    for z in range(100,117):
        h = 48+max(0,z-106)
        t.box(-20,48,z,20,h,z,TILE)
        t.box(-20,h+1,z,20,69,z,AIR)
        for s in (-1,1):
            t.set(8*s,h,z,GOLD)
            if z in (105,111):
                t.set(8*s,h,z,FIRE)
    # The outer gate gets two stepped buttresses and a fan of gilded rays.
    for s in (-1,1):
        for i in range(1,8):
            x = s*(55+i*3)
            h = 88-i*9
            t.box(x-1,0,40-i,x+1,h,75,BRICK)
            t.box(x-1,h-2,39-i,x+1,h,60,BRONZE)
            t.box(x,3,39-i,x,h-2,39-i,TRIM)
            t.gem(x,h-5,38-i,2,GOLD,FIRE)
        for i in range(12,34):
            for k in (0,6,12):
                h = 84+i//2-k
                t.box(i*s,h,60,i*s,h,63,GOLD if i%6 else GEM)
    # A later carving can bury an earlier light. Never change carved stone at runtime.
    t.lights = {p:(when,m) for p,(when,m) in t.lights.items()
                if t.get(*p)==t.material(AIR if m==BULB else LAMP)}
    return t
