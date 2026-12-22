"""The King's Deep. Coordinates are left, up and forward from the installer."""
from functools import lru_cache
from math import hypot, sin, cos, pi
import numpy as np
from inferno_circuit import block, DUST, LAMP
from mountain_music import orchestra
from mountain_lights import lights, BANKS

X0,X1,Y0,Y1,Z0,Z1 = -192,191,-4,235,24,343
AIR='air'
ROCK='stone'
GRANITE='andesite'
DARK='polished_blackstone_bricks'
BLACK='blackstone'
TRIM='polished_blackstone'
TILE='deepslate_tiles'
BRICK='deepslate_bricks'
GOLD='gold_block'
BRONZE='waxed_cut_copper'
GEM='diamond_block'
STEEL='polished_andesite'
LIGHT='smooth_stone'
SILVER='iron_block'
GLASS='orange_stained_glass'
FIRE='shroomlight'
TORCH=block('torch',torch_facing_direction='top')


class Mountain:
    def __init__(self):
        self.a=np.zeros((384,240,320),dtype=np.int16)
        self.blocks=[]
        self.material(AIR)
        self.parts={}
        self.notes={}

    @lru_cache(None)
    def material(self,m):
        b=block(m) if isinstance(m,str) else m
        if b not in self.blocks:
            self.blocks.append(b)
        return self.blocks.index(b)

    def get(self,x,y,z):
        return self.a[x-X0,y-Y0,z-Z0]

    def box(self,x,y,z,X,Y,Z,m):
        a,b=sorted((x-X0,X-X0))
        c,d=sorted((y-Y0,Y-Y0))
        e,f=sorted((z-Z0,Z-Z0))
        assert 0<=a<=b<384 and 0<=c<=d<240 and 0<=e<=f<320,(x,y,z,X,Y,Z)
        self.a[a:b+1,c:d+1,e:f+1]=self.material(m)

    def set(self,x,y,z,m):
        self.box(x,y,z,x,y,z,m)

    def part(self,x,y,z,m):
        p=x,y,z
        i=self.material(m)
        assert p not in self.parts or self.parts[p]==i,(p,m,self.blocks[self.parts[p]])
        self.parts[p]=i

    def wire(self,x,y,z,item=DUST,base=TRIM):
        self.part(x,y-1,z,base)
        self.part(x,y,z,item)
        self.part(x,y+1,z,AIR)

    def gem(self,x,y,z,r,edge=GOLD,core=GEM):
        for i in range(-r,r+1):
            h=r-abs(i)
            self.box(x+i,y-h,z,x+i,y+h,z,edge)
            if h:
                self.box(x+i,y-h+1,z-1,x+i,y+h-1,z-1,core)


def terrain(t):
    # Warped ridges and eroded spurs around a minimum rock cover over the vault.
    x,z=np.mgrid[X0:X1+1,Z0:Z1+1]
    rng=np.random.default_rng(28046)
    def noise(scale):
        # Bilinear value noise at independent frequencies.
        u,v=(x-X0)/scale,(z-Z0)/scale
        a,b=u.astype(int),v.astype(int)
        h=rng.uniform(-1,1,(a.max()+2,b.max()+2))
        u,v=u-a,v-b
        return (1-u)*((1-v)*h[a,b]+v*h[a,b+1])+u*((1-v)*h[a+1,b]+v*h[a+1,b+1])
    warp=noise(21)*12+noise(7)*3
    h=np.zeros_like(x,float)
    for dx,dz,height,r,q in [(0,185,248,167,151),(59,201,222,128,134),
            (-63,156,215,112,118),(-41,239,210,121,102),(76,125,179,93,91),
            (-110,211,154,80,123),(121,220,137,69,105),(-92,93,103,71,69),
            (32,270,169,116,69),(-14,110,184,139,73),(96,78,87,75,48)]:
        radius=np.hypot((x-dx+warp)/r,(z-dz+warp*.45)/q)
        h=np.maximum(h,height*(1-radius**1.25))
    h+=noise(32)*20+noise(11)*10+noise(4)*4+noise(2)*2
    cover=np.minimum(178-np.maximum(0,abs(x)-58)*.81,185-1.6*np.maximum(0,abs(z-191)-78))
    edge=np.maximum(abs(x)-99,abs(z-191)-88)
    h=np.maximum(h,cover-2.65*np.maximum(0,edge)+noise(15)*8)
    # Continuous cap covers all four shoulders of the rectangular excavation.
    slope=np.hypot(np.maximum(0,abs(x)-103),np.maximum(0,abs(z-191)-90))
    cap=178-2.85*slope+np.minimum(slope,30)*(noise(19)*.8+noise(6)*.32)
    h=np.maximum(h,cap+noise(17)*7+noise(5)*3)
    for dx,dz,r in [(-76,139,220),(23,159,253),(90,224,219),(-41,254,233)]:
        h=np.maximum(h,r-1.23*np.hypot(x-dx+warp,z-dz)+noise(9)*10)
    margin=np.minimum.reduce([x-X0,X1-x,z-Z0,Z1-z])
    h=np.minimum(h,margin*(2.85+noise(16)*1.02+noise(5)*.24))
    h=np.clip(h.astype(int),-1,235)
    h[abs(x)<=24]=np.where(z[abs(x)<=24]<62,-1,h[abs(x)<=24])
    # Thin buried shell outside the hall reduces the work of placing rock.
    t.box(-105,-4,78,105,1,285,TILE)
    snow=noise(8)*16+noise(27)*18
    for i,j in zip(*np.where(h>=0)):
        a,b,c=int(x[i,j]),int(h[i,j]),int(z[i,j])
        top=next((m for limit,m in [(170,'snow'),(142,GRANITE),(74,ROCK),(55,'cobblestone')]
                  if b+snow[i,j]>=limit),'grass_block')
        # Snow blocks use the legacy Bedrock identifier minecraft:snow.
        bottom=max(-1,min(b-7,int(h[max(i-1,0):i+2,max(j-1,0):j+2].min())-3))
        if abs(a)<111 and 60<=c<=289:
            bottom=min(bottom,126 if 105<=c<=276 else -1)
        if c<105 and abs(a)<60:
            bottom=-1
        t.box(a,bottom,c,a,b,c,GRANITE if (a+2*c)%23<4 else ROCK)
        t.box(a,max(-1,b-2),c,a,b,c,top)
        if (b<48 and abs(a)>58 and rng.random()<.018 and 29<c<338 and abs(a)<186):
            height=int(rng.integers(7,15))
            for k in range(3,height+1):
                r=min(3,(height-k+1)//2,1+k%3)
                for u in range(-r,r+1):
                    v=r-max(0,abs(u)-1)
                    t.box(a+u,b+k,c-v,a+u,b+k,c+v,block('spruce_leaves',persistent_bit=True,update_bit=False))
            t.box(a,b,c,a,b+height-2,c,block('spruce_log',pillar_axis='y'))


def dwarf(t,x,y,z,size,royal=False):
    """Frontal sculpture. Unit carving is 41 courses high, scaled without holes."""
    def b(i,j,k,I,J,K,m):
        t.box(x+round(i*size),y+round(j*size),z+round(k*size),
              x+round((I+1)*size)-1,y+round((J+1)*size)-1,z+round((K+1)*size)-1,m)
    def wing(a,h,d,A,H,D,m):
        for s in (-1,1):
            i,I=sorted((s*a,s*A))
            b(i,h,d,I,H,D,m)
    # Throne, boots, split mail skirt, belt and arched chest.
    if royal:
        b(-16,0,9,16,34,12,DARK)
        wing(13,0,7,16,36,10,TRIM)
        wing(14,0,6,14,39,7,GOLD)
        b(-14,0,0,14,9,10,BRICK)
    wing(2,0,-6,9,3,3,TRIM)
    wing(3,3,-4,8,12,4,STEEL)
    wing(3,1,-7,8,2,-6,GRANITE)
    wing(4,2,-8,7,2,-7,GOLD)
    wing(3,5,-5,8,5,-5,BRONZE)
    wing(4,6,-5,7,8,-4,GRANITE)
    b(-8,9,-2,8,15,5,BRICK)
    for i in range(-8,9,2):
        b(i,9+abs(i)//4,-3,i,14,-3,GOLD if abs(i)==8 else STEEL)
    b(-9,14,-4,9,15,5,TRIM)
    b(-8,15,-5,8,15,-5,GOLD)
    b(-9,16,-3,9,24,6,STEEL)
    b(-10,22,-3,10,26,6,GRANITE)
    for i in range(8):
        wing(i,17+i,-4,i,18+i,-4,GOLD)
    # Pauldrons, overlapping armour and clenched gauntlets.
    wing(9,14,-2,12,24,4,STEEL)
    wing(8,22,-4,13,26,5,TRIM)
    wing(9,26,-3,12,27,4,BRONZE)
    for j in range(3):
        wing(9+j,25-j,-5,11+j,25-j,-5,GOLD)
    wing(10,21,-4,13,21,4,GOLD)
    wing(9,18,-4,12,18,3,BRONZE)
    wing(5,14,-7,11,17,0,GRANITE)
    wing(6,14,-8,7,18,-4,GOLD)
    wing(1,14,-9,5,17,-6,LIGHT)
    for i in (2,4):
        wing(i,14,-10,i,16,-9,STEEL)
    wing(1,17,-10,3,18,-8,STEEL)
    # Helmet, shadowed eyes, cheekpieces and a projecting nose.
    b(-6,25,-4,6,35,5,STEEL)
    b(-6,30,-5,6,31,-5,BLACK)
    wing(2,30,-6,3,30,-6,GEM if royal else LIGHT)
    wing(5,27,-6,6,32,1,TRIM)
    b(-1,28,-8,1,31,-5,LIGHT)
    wing(1,31,-7,4,31,-6,GRANITE)
    wing(4,32,-7,6,32,-5,GRANITE)
    b(-7,33,-6,7,35,5,GOLD if royal else TRIM)
    b(-6,36,-5,6,37,4,BRONZE if royal else STEEL)
    b(-4,38,-4,4,38,3,GOLD if royal else TRIM)
    b(-7,33,-7,7,33,-7,GOLD)
    for i in (-6,-3,0,3,6):
        b(i,34,-7,i,40-abs(i)//3 if royal else 35,-5,GOLD)
    b(-1,34,-8,1,36,-7,GEM)
    if not royal:
        wing(7,33,-3,8,37,0,GOLD)
        wing(9,36,-3,9,39,-1,LIGHT)
    # Banded braids and moustache.
    for i in range(-5,6):
        h=19+abs(i)
        d=-7+abs(i)//3
        b(i,h,d,i,27,-3,LIGHT if (i%3==0) else GRANITE)
        b(i,h+1,d-1,i,h+1,d-1,GOLD)
        if abs(i)==4:
            b(i,21,d-1,i,27,d,STEEL)
            b(i,22,d-2,i,22,d-1,BRONZE)
        b(i,28-abs(i)//2,-8,i,29-abs(i)//2,-7,LIGHT)
    # Ceremonial weapon. The king rests a hammer on the dais.
    b(-1,2,-9,1,17,-8,BRONZE)
    b(0,2,-10,0,16,-10,GOLD)
    b(-1,17,-10,1,18,-9,GOLD)
    if royal:
        b(-6,0,-11,6,5,-7,TRIM)
        wing(5,0,-12,6,5,-7,GOLD)
        for j in range(6):
            w=min(j,5-j)+1
            b(-w,j,-12,w,j,-11,GOLD)
            if w>1:
                b(1-w,j,-13,w-1,j,-12,GEM)
    else:
        for i in range(1,6):
            wing(i,7-i, -10,i,8+i//2,-8,STEEL if i<5 else SILVER)
            wing(i,7-i,-11,i,7-i,-10,GOLD)
        b(-1,6,-11,1,8,-10,GEM)

def column(t,x,z,r,bottom,top):
    for i in range(-r-3,r+4):
        for j in range(-r-3,r+4):
            a,c=sorted((abs(i),abs(j)))
            d=max(c,a+c-r//2)
            X,Z=x+i,z+j
            if d<=r:
                t.box(X,bottom,Z,X,top,Z,BRICK if d<r else (TILE if a%3 else TRIM))
            for h in (bottom+5,bottom+17,top-12,top-4):
                if d<=r+2:
                    t.box(X,h-2,Z,X,h+2,Z,TRIM)
                    t.set(X,h,Z,GOLD if a%5 else GEM)
                if d<=r+3:
                    for k in (-3,3):
                        t.set(X,h+k,Z,BRONZE if h==bottom+5 else BRICK)
            if d<=r+3:
                f=r+3-d
                t.box(X,bottom,Z,X,bottom+f,Z,DARK)
                t.box(X,top-f,Z,X,top,Z,DARK)
            if d==r+1 and a==0:
                t.box(X,bottom+21,Z,X,top-16,Z,BRONZE)


def approach(t):
    b=t.box
    # Cut the apron first, then build the gate and the turned vestibule.
    for i in range(-56,57):
        b(i,0,24,i,130-abs(i)//2,63,AIR)
    b(-53,0,56,53,24,83,BRICK)
    b(-55,24,64,55,88,82,DARK)
    for i in range(-54,55):
        h=110-max(0,abs(i)-12)//2
        b(i,87,63,i,h,70,BRICK)
        if abs(i)%7<2:
            b(i,88,62,i,h-1,62,TRIM)
        b(i,h,62,i,h+1,65,GOLD)
    for s in (-1,1):
        for x in (21,51):
            column(t,s*x,62,4,22,89)
        b(s*24,20,37,s*49,28,63,DARK)
        for y in (22,26,28):
            b(s*24,y,36,s*49,y,60,GOLD if y==26 else BRONZE)
        dwarf(t,s*36,29,54,1.55)
        for x in (26,36,46):
            t.gem(s*x,24,35,3,GOLD,FIRE)
        for y in range(35,81,12):
            t.gem(s*21,y,56,3,BRONZE,FIRE)
    # Nested corbel arch with a lapis and gold lintel.
    b(-13,0,28,13,91,98,AIR)
    b(-23,48,88,23,70,107,AIR)
    b(-8,48,94,8,73,99,BRICK)
    b(-21,49,108,21,65,123,AIR)
    for i in range(-18,19):
        h=79-max(0,abs(i)-4)
        for y in range(28,h+8):
            k=min(abs(i)-11,y-h+1) if abs(i)>11 and y>=h else max(abs(i)-11,y-h+1)
            if k>=0:
                b(i,y,60-k//2,i,y,66,[GOLD,TRIM,STEEL,TRIM,BRONZE,BRICK,GOLD,DARK][min(k,7)])
    t.gem(0,88,57,9,GOLD,'lapis_block')
    t.gem(0,88,55,4,GEM,FIRE)
    for z in range(24,111):
        h=min(48,(z-24)*3//4)
        w=20 if z>=88 else 11
        b(-w,-1,z,w,h-1,z,BRICK)
        for x in range(-w,w+1):
            m=TILE if abs(x)<7 else TRIM
            if abs(x) in (7,w-1) or (abs(x)<=4 and (abs(x)+z)%9==0):
                m=GOLD
            if abs(x)==8 and z%6==0:
                m=FIRE
            t.set(x,h-1,z,m)
        if z%10==0 and z<86:
            for s in (-1,1):
                b(s*9,h,z-1,s*11,h+3,z+1,DARK)
                b(s*9,h+3,z-1,s*11,h+3,z+1,GOLD)
                b(s*10,h+4,z,s*10,h+5,z,FIRE)
    # The stone screen interrupts the line from daylight to the seats.
    for s in (-1,1):
        b(8*s,48,94,8*s,70,99,BRONZE)
        b(17*s,47,94,17*s,47,99,FIRE)
    t.gem(0,58,93,7,GOLD,TRIM)
    t.gem(0,58,91,3,GEM,FIRE)


def warden(t,side,axis,z,base,scale):
    # Turn each guardian towards the audience. Inverse mapping keeps the
    # weapon, eyebrows and one-block mail bands continuous across rotations.
    class Carving:
        voxels=np.zeros((53,73,53),np.int16)
        def box(self,x,y,z,X,Y,Z,m):
            self.voxels[x+26:X+27,y:Y+1,z+26:Z+27]=t.material(m)
    statue=Carving()
    dwarf(statue,0,0,0,scale)
    angle=side*(.56 if axis==50 else .36)
    x,y,v=np.mgrid[-34:35,0:73,-34:35]
    u=np.rint(x*cos(angle)-v*sin(angle)).astype(int)+26
    w=np.rint(v*cos(angle)+x*sin(angle)).astype(int)+26
    m=statue.voxels[u.clip(0,52),y,w.clip(0,52)]
    ok=m>0
    cx=axis*side+round(sin(angle)*10*scale)
    cz=z+round(cos(angle)*10*scale)
    t.a[x[ok]+cx-X0,y[ok]+base-Y0,v[ok]+cz-Z0]=m[ok]


def halls(t):
    b=t.box
    # Sealed vault, articulated side walls and deep coffered ceiling.
    b(-101,0,102,101,166,280,BLACK)
    b(-96,1,108,96,160,274,AIR)
    for x in range(-96,97):
        a=abs(x)
        h=159-max(0,a-33)//2-max(0,a-65)//2
        b(x,h,108,x,162,274,TILE if a%12 else BRONZE)
        for z in (119,157,196,231,261):
            b(x,h-4,z-3,x,h,z+3,BRICK)
            b(x,h-5,z,x,h-5,z,GOLD if a%8 else GEM)
        if a%16==0:
            b(x,h-4,109,x,h,274,TRIM)
            b(x,h-5,109,x,h-5,274,BRONZE)
    for s in (-1,1):
        for z in range(112,273,16):
            column(t,s*92,z,4,1,114)
        for y in (9,21,33,45,75,99):
            b(s*66,y-3,124,s*95,y,270,BRICK)
            b(s*65,y-1,124,s*66,y-1,270,GOLD)
            for z in range(124,269,8):
                b(s*66,y+1,z,s*66,y+2,z+2,TRIM)
                t.set(s*66,y+2,z+1,GEM)
        # Treasure doors at the vanishing points between statues.
        b(s*53,43,239,s*91,119,244,BRICK)
        for i in range(-17,18):
            X=s*(70+i)
            h=110-max(0,abs(i)-6)
            b(X,48,237,X,h,239,'dark_oak_planks' if i%4 else TRIM)
            b(X,h,235,X,h+2,238,GOLD)
            if abs(i) in (0,1,15,16):
                b(X,48,235,X,h,236,GOLD if abs(i)%2 else BRONZE)
            for j in range(50,h):
                if (abs(i)+j)%16==0 or (abs(i)-j)%16==0:
                    t.set(X,j,236,BRONZE)
        for y in (65,88):
            t.gem(s*70,y,234,7,GOLD,GEM)
        for a,z in ((30,147),(60,200)):
            column(t,s*a,z,5 if a==30 else 7,1,148)
        for a,z,base,scale in [(50,180,51,1.5),(40,213,54,1.65)]:
            x=a*s
            b(x-20,1,z-1,x+20,base-1,z+30,DARK)
            for y in (3,15,27,42,base-2):
                b(x-20,y,z-2,x+20,y+1,z+30,BRONZE if y<40 else GOLD)
            for dx in (-15,-10,10,15):
                b(x+dx,4,z-2,x+dx,base-5,z,BRICK)
                t.gem(x+dx,35,z-3,2,GOLD,GEM)
            warden(t,s,a,z,base,scale)
            column(t,x-s*16,z-5,3,1,46)
            for h in (9,27,45,51):
                b(x-19,h-2,z-3,x+19,h-1,z+2,TRIM)
                for k in range(-18,19,4):
                    t.gem(x+k,h-2,z-4,1,BRONZE,GOLD)
    # Three tiers of bridges cut through the well below the royal road.
    for z,y in ((162,9),(185,21),(213,33)):
        b(-90,y-2,z-2,90,y,z+2,BRICK)
        for x in range(-89,90):
            d=abs((x+10)%20-10)
            bottom=y-3-max(0,d-4)
            b(x,max(1,bottom),z-3,x,y-2,z+3,TRIM)
            t.set(x,max(1,bottom),z-4,GOLD)
            if d>=9:
                b(x,1,z-3,x,y,z+3,DARK)
    # Bridge and the orchestra's enclosing platform.
    b(-27,1,103,27,48,124,DARK)
    b(-24,22,88,24,46,122,AIR)
    b(-24,49,108,24,68,124,AIR)
    b(-3,43,124,3,48,228,BRICK)
    for z in range(125,227):
        for s in (-1,1):
            b(3*s,45,z,3*s,46,z,GOLD)
            t.set(s*3,48,z,BRONZE)
            x=abs((z+3)%6-3)
            t.set(x*s,48,z,GOLD if x else GEM)
            if z%12==0:
                b(3*s,48,z,3*s,49,z,TRIM)
                t.set(3*s,49,z,GOLD)
    # Sun disc. A stepped octagonal mosaic surrounds the crown.
    b(-96,1,267,96,159,274,DARK)
    for i in range(-94,95):
        for j in range(50,158):
            x,y=abs(i),abs(j-107)
            radius=max(x,y,round((x+y)*.71))
            spoke=min(x,y,abs(x-y))<=1 or abs(max(x,y)-2*min(x,y))<=1
            if radius<=47 or spoke:
                t.box(i,j,266,i,j,267,BRONZE if radius%9>2 else TRIM)
                if radius in (25,29,30,39,43,45,46) or spoke:
                    t.set(i,j,264,GOLD)
    for a in range(0,360,45):
        t.gem(round(41*cos(a*pi/180)),107+round(41*sin(a*pi/180)),263,4,GOLD,GEM)
    b(-37,1,227,37,50,268,DARK)
    for h in (3,15,27,43,48):
        b(-37,h,226,37,h+1,268,BRONZE if h<43 else GOLD)
    for j in range(3):
        b(-17,48+j,221+j*2,17,48+j,229,STEEL)
    dwarf(t,0,51,250,2,True)
    # Overlook inlay, low edge and two torches framing the only control.
    for x in range(-26,27):
        for z in range(108,125):
            i=(abs(x)+abs(z-121))%9
            t.set(x,48,z,GOLD if i==4 else GEM if i==0 and x%3==0 else TILE)
    for s in (-1,1):
        b(s*10,49,124,s*26,49,124,TRIM)
        b(s*6,49,122,s*6,49,122,BRONZE)
        t.set(s*6,50,122,TORCH)
    b(0,49,121,0,49,124,TRIM)
    t.set(0,49,123,GOLD)


def build():
    t=Mountain()
    terrain(t)
    halls(t)
    approach(t)
    # The approach meets the balcony at equal floor height.
    t.box(-20,48,101,20,48,110,TILE)
    t.box(-20,49,100,20,64,112,AIR)
    orchestra(t)
    lights(t)
    for (x,y,z),i in t.parts.items():
        t.a[x-X0,y-Y0,z-Z0]=i
    # Solid caps hide the branches below the lip of the platform. These are
    # flat lines only. No dust slope or note-block clearance is consumed.
    for s in (-1,1):
        t.box(s,48,124,s*21,48,124,BRONZE)
        t.box(s,48,194,s*3,48,194,BRONZE)
    for z in range(125,225,2):
        t.set(0,48,z,GOLD)
    # Close exposed cable slots with translucent amber glass.
    for (x,y,z),i in t.parts.items():
        if y>0 and t.blocks[i].name.endswith(('repeater','redstone_wire')):
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                p=x+dx,y,z+dz
                if p not in t.parts and t.get(*p)==0:
                    t.set(*p,GLASS)
    return t
