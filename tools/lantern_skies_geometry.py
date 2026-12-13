"""Lantern Skies. Coordinates are left, height, forward before the +1 Classic Flat lift."""
from math import cos, pi, sin, sqrt, tau
import random

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter

from generate_skyline_cyclone import rail_state
from tidal_kingdom_geometry import Park, X0, X1, Y0, Z0, Z1

RED, INK, GOLD = 'red_concrete', 'deepslate_tiles', 'gold_block'
WOOD, DARK, JADE = 'spruce_planks', 'dark_oak_planks', 'oxidized_copper'
LIGHT, PAPER, STONE = 'sea_lantern', 'smooth_sandstone', 'stone_bricks'
PINK, ROSE, TEAL = 'pink_concrete', 'magenta_concrete', 'dark_prismarine'
SIDES = (-1, 1)
RIDES = {
    'Cloud Serpent': [(144,231,5),(238,231,5),(238,370,116),(118,370,14),
                      (118,453,64),(288,453,24),(288,296,49),(189,296,13),
                      (189,404,76),(80,404,39),(80,187,12),(144,187,37)],
    'Foxfire': [(-144,231,5),(-262,231,5),(-262,321,58),(-167,321,11),
                (-167,455,96),(-293,455,8),(-293,388,37),(-72,388,21),
                (-72,296,56),(-215,296,12),(-215,435,49),(-112,435,10),
                (-112,190,20),(-144,190,27)]
}


def add_segment(track,end,include_final=True):
    """Keep slopes off tile seams, where Bedrock can flatten a rotated rail."""
    x,z,y = track[-1]
    a,c,h = end
    length = abs(a-x)+abs(c-z)
    dx,dz = (a-x)//length,(c-z)//length
    assert abs(dx)+abs(dz)==1
    # Reserve two flat approaches at each corner and three blocks either
    # side of a tile boundary. Center the remaining climb or descent.
    available = []
    for i in range(3,length-2):
        tile = (x+i*dx-X0 if dx else z+i*dz-Z0)%64
        if 3<=tile<=60:
            available.append(i)
    assert len(available)>=abs(h-y),(track[-1],end)
    start = (len(available)-abs(h-y))//2
    steps = set(available[start:start+abs(h-y)])
    sign = 1 if h>y else -1
    for i in range(1,length+int(include_final)):
        if i in steps:
            y += sign
        track.append((x+i*dx,z+i*dz,y))
    assert y==h


class Gardens(Park):
    def __init__(self):
        self.a = np.full((640,185,450),-1,dtype=np.int16)
        self.lookup, self.blocks, self.destinations = {}, [], []
        self.rng = random.Random(6324)
        self.routes = {}
        for name, points in RIDES.items():
            track = [points[0]]
            for p in points[1:]:
                add_segment(track,p)
            add_segment(track,points[0],include_final=False)
            self.routes[name] = track

    def box(self,x0,y0,z0,x1,y1,z1,name,**states):
        assert X0<=x0<=x1<=X1 and Y0<=y0<=y1<180 and Z0<=z0<=z1<=Z1,(x0,y0,z0,x1,y1,z1)
        self.a[x0-X0:x1-X0+1,y0-Y0:y1-Y0+1,z0-Z0:z1-Z0+1] = self.material(name,**states)

    def get(self,x,y,z):
        return int(self.a[x-X0,y-Y0,z-Z0])

    def ball(self,x,y,z,rx,ry,rz,name,**states):
        for h in range(-ry,ry+1):
            for d in range(-rz,rz+1):
                q = 1-(h/ry)**2-(d/rz)**2
                if q>=0:
                    w = int(rx*sqrt(q))
                    self.box(x-w,y+h,z+d,x+w,y+h,z+d,name,**states)

    def stroke(self,points,name,radius=0):
        for a,b in zip(points,points[1:]):
            if radius==0:
                self.line(a,b,name)
                continue
            n = max(abs(j-i) for i,j in zip(a,b))
            for k in range(n+1):
                p = [round(i+(j-i)*k/max(n,1)) for i,j in zip(a,b)]
                self.ball(*p,radius,radius,radius,name)

    def lantern(self,x,y,z,tint=RED):
        self.box(x,y-2,z,x,y+2,z,GOLD)
        self.box(x-1,y-1,z-1,x+1,y+1,z+1,tint)
        self.box(x-1,y,z-1,x+1,y,z+1,LIGHT)

    def roof(self,x,y,z,w,d,tile=INK):
        # Curved hips, lifted corners, gold seams, red soffit and illuminated pendants.
        for u in range(-w,w+1):
            for v in range(-d,d+1):
                k = min(w-abs(u),d-abs(v))
                h = y+round(min(5,.28*k+.024*k*k)+min(w,d)*.33*(abs(u*v)/(w*d))**4)
                rim = w-abs(u)==d-abs(v) or k==min(w,d)
                top = GOLD if rim else JADE if k==1 and tile==INK else tile
                self.put(x+u,h-2,z+v,RED if k<3 else DARK)
                self.box(x+u,h-1,z+v,x+u,h,z+v,top)
                if rim:
                    self.put(x+u,h+1,z+v,tile)
                if abs(u)==w and abs(v)==d:
                    self.put(x+u,h+2,z+v,GOLD)
                    self.box(x+u,y-2,z+v,x+u,h-2,z+v,DARK)
                    self.lantern(x+u,y-4,z+v)

    def gate(self,x,z,w,y=0):
        for s in SIDES:
            a = x+s*w
            self.box(a-1,y,z-1,a+1,y+w+6,z+1,RED)
            self.box(a-2,y,z-2,a+2,y+2,z+2,INK)
            self.box(a-2,y+3,z-2,a+2,y+3,z+2,GOLD)
            self.lantern(a+s*4,y+w-1,z)
        self.box(x-w-5,y+w+1,z-1,x+w+5,y+w+2,z+1,RED)
        self.box(x-2,y+w+1,z-2,x+2,y+w+6,z+2,GOLD)
        for u in range(-w-7,w+8):
            h = y+w+6+round(3*(abs(u)/(w+7))**5)
            self.box(x+u,h-1,z-2,x+u,h,z+2,RED)
            self.box(x+u,h+1,z-3,x+u,h+2,z+3,INK)

    def tree(self,x,y,z,scale,blossom):
        leaf = 'cherry_leaves' if blossom else 'spruce_leaves'
        states = dict(persistent_bit=True,update_bit=False)
        self.box(x-1,y,z-1,x+1,y+scale,z+1,DARK)
        if blossom:
            for i in range(7):
                t = i*2.4
                a,b = round(x+scale*.65*cos(t)),round(z+scale*.65*sin(t))
                h = y+scale+self.rng.randint(-3,3)
                self.stroke([(x,y+4,z),(a,h-3,b),(a,h,b)],DARK,1)
                self.ball(a,h,b,scale//2,3,scale//2,leaf,**states)
            self.ball(x,y+scale+4,z,scale//2,3,scale//2,leaf,**states)
        else:
            for j in range(4):
                r = 6-j
                self.ball(x,y+scale-7+4*j,z,r,3,r,leaf,**states)

    def grounds(self):
        xx,zz = np.mgrid[X0:X1+1,Z0:Z1+1]
        rng = np.random.default_rng(24)
        noise = gaussian_filter(rng.normal(size=xx.shape),4)*14
        r = np.hypot(xx/136,(zz-272)/125)+noise*.018+.038*np.sin(zz*.11)
        lake = (r<1)&(np.hypot(xx,zz-266)>50+noise*2)
        self.box(X0,-5,Z0,X1,-2,Z1,'stone')
        self.box(X0,-1,Z0,X1,-1,Z1,'grass_block')
        self.box(X0,0,Z0,X1,3,Z1,'air')
        self.a[:,4,:][r<1.035] = self.material(PAPER)
        self.a[:,1,:][lake] = self.material('prismarine')
        for h in (2,3):
            self.a[:,h,:][lake] = self.material('water',liquid_depth=0)
        self.a[:,4,:][lake] = self.material('air')
        # Broad loops with branching walks, wood causeways and a circular island.
        dist = np.minimum(abs(np.hypot(xx,zz-266)-44),abs(np.hypot(xx/157,(zz-273)/143)-1)*148)
        def walk(points):
            for (x,z),(a,b) in zip(points,points[1:]):
                t = np.clip(((xx-x)*(a-x)+(zz-z)*(b-z))/((a-x)**2+(b-z)**2),0,1)
                np.minimum(dist,np.hypot(xx-x-t*(a-x),zz-z-t*(b-z)),out=dist)
        walk([(0,32),(0,454)])
        walk([(-275,181),(-145,181),(-94,107),(94,107),(145,181),(275,181)])
        walk([(-258,266),(258,266)])
        for s in SIDES:
            walk([(s*186,145),(s*186,266),(s*221,350),(s*146,416),(0,416)])
            walk([(s*90,107),(s*130,88)])
            walk([(s*186,204),(s*96,204),(0,167)])
        dist = np.minimum(dist,np.hypot(xx,zz-107)-26)
        dist = np.minimum(dist,np.hypot(xx,zz-266)-32)
        for edge,mat in [(6.6,INK),(5.6,PAPER),(4.5,'smooth_quartz'),(3.5,'birch_planks')]:
            self.a[:,4,:][dist<edge] = self.material(mat)
        self.a[:,4,:][(dist<5.6)&lake] = self.material(WOOD)
        self.a[:,4,:][(dist<6.6)&(dist>5.6)&((xx+zz)%9==0)] = self.material(LIGHT)
        self.a[:,4,:][(abs(xx)<2)&(zz<219)] = self.material(RED)
        self.box(-8,-1,32,8,-1,32,'air')
        self.box(-8,-1,33,8,-1,33,'smooth_quartz_slab',minecraft__vertical_half='bottom')
        for s in SIDES:
            self.box(s*316,0,36,s*316,3,478,RED)
            self.box(s*316,4,36,s*316,4,478,INK)
            for z in (36,478):
                a,b = sorted((s*26,s*316))
                self.box(a,0,z,b,3,z,RED)
                self.box(a,4,z,b,4,z,INK)
            for z in range(42,478,22):
                self.box(s*316,0,z,s*316,5,z,INK)
                self.lantern(s*316,7,z)
        self.gate(0,51,17)
        for z in (142,167,192,387,410):
            self.gate(0,z,9)
        for z in range(68,446,12):
            if abs(z-266)<49 or min(abs(z-q) for q in (142,167,192,387,410))<4:
                continue
            for s in SIDES:
                self.box(7*s,-4,z,7*s,4,z,DARK)
                self.lantern(7*s,6,z)
        height = np.zeros_like(dist)
        for cx,cz,h,w in [(-249,370,65,41),(242,414,71,48),(164,345,51,32),
                           (-132,409,42,37),(51,448,65,30),(-53,451,54,30),
                           (-285,274,49,32),(281,333,61,36),(278,119,38,31),
                           (-295,201,30,18),(295,200,40,18)]:
            for j in range(7):
                a,b = cx+self.rng.randint(-21,21),cz+self.rng.randint(-18,18)
                q = np.hypot(xx-a,zz-b)/(w*self.rng.uniform(.36,.88))
                np.maximum(height,h*self.rng.uniform(.5,1.3)*np.clip(1-q**2,0,1)**.56,height)
        height = np.maximum(0,(height+noise*1.7*(height>0))*np.clip((dist-8)/11,0,1))
        height *= np.clip(np.minimum(311-abs(xx),471-zz)/8,0,1)
        height[zz<177] *= (xx[zz<177]>248)
        height = height.astype(int)
        for h in range(height.max()):
            layer = self.a[:,h-Y0,:]
            layer[height>h] = self.material('stone' if h%13>3 else 'andesite')
            layer[height==h+1] = self.material('moss_block')
        clear = np.ones_like(lake)
        for route in self.routes.values():
            for x,z,y in route:
                if y<36:
                    clear[x-X0,z-Z0] = False
        space = (distance_transform_edt(clear)>13)&(dist>14)&~lake
        space &= ((zz>251)|(abs(xx)<114)&(zz>138)|(abs(xx)>260)&(zz>183))
        for _ in range(2500):
            x,z = self.rng.randint(-298,298),self.rng.randint(59,458)
            i,j = x-X0,z-Z0
            if space[i,j] and not (abs(x)<49 and abs(z-266)<50):
                h = height[i,j]
                self.tree(x,int(h),z,self.rng.randint(9,14),h<4 and self.rng.random()<.54)
                space[i-15:i+16,j-15:j+16] = False
        for s in SIDES:
            for z in (79,112,144,177,362,396,427):
                self.tree(24*s,0,z,11,True)
        for x,z in [(-53,202),(55,219),(-63,307),(49,339),(49,185),(-41,360)]:
            self.ellipse(x,z,11,8,-1,-1,'green_concrete')
            for j in range(8):
                t = j*tau/8
                self.ball(x+round(5*cos(t)),1,z+round(4*sin(t)),3,2,3,PINK)
                self.ball(x+round(7*cos(t)),3,z+round(6*sin(t)),2,2,2,ROSE)
            self.ball(x,2,z,4,2,4,LIGHT)
            self.put(x,5,z,GOLD)

    def pagoda(self):
        z = 266
        for level in range(7):
            h,r = 20*level,23-2*level
            self.box(-r-3,h-1,z-r-3,r+3,h-1,z+r+3,WOOD)
            for s in SIDES:
                for i in range(-r-3,r+4):
                    for u,v in [(s*(r+3),i),(i,s*(r+3))]:
                        if level or abs(i)>4:
                            self.box(u,h,z+v,u,h+1,z+v,RED)
                            if i%5==0:
                                self.put(u,h+2,z+v,LIGHT)
                    if abs(i)>r:
                        continue
                    for u,v in [(s*r,i),(i,s*r)]:
                        if abs(i)==r or abs(i)==5 or i%7==0 and abs(i)>5:
                            self.box(u,h,z+v,u,h+16,z+v,RED)
                            self.put(u,h+1,z+v,GOLD)
                            self.put(u,h+11,z+v,GOLD)
                        elif abs(i)>5:
                            self.box(u,h,z+v,u,h+2,z+v,DARK)
                            self.box(u,h+3,z+v,u,h+8,z+v,
                                     LIGHT if i%3==0 else 'yellow_stained_glass')
                            self.box(u,h+9,z+v,u,h+13,z+v,PAPER)
                        self.box(u,h+12,z+v,u,h+14,z+v,RED)
                for t in SIDES:
                    self.lantern(s*4,h+8,z+t*(r+1))
                    self.lantern(s*(r+1),h+8,z+t*4)
                    self.box(s*8,h,z+t*8,s*8,h+18,z+t*8,RED)
                    self.box(s*8,h+2,z+t*8,s*8,h+3,z+t*8,GOLD)
            self.roof(0,h+13,z,r+6,r+6)
            self.destinations.append((f'Pagoda {level+1}',0,z-8,h))
        self.box(-6,0,z-6,6,129,z+6,'air')
        self.box(-3,0,z-3,3,129,z+3,DARK)
        for h in range(0,128,4):
            self.box(-3,h,z-3,3,h,z+3,LIGHT)
        # One turn climbs one floor. The front landing meets the stair at every turn.
        ring = [(i,-5) for i in range(5)]+[(5,i) for i in range(-5,5)]
        ring += [(i,5) for i in range(5,-5,-1)]+[(-5,i) for i in range(5,-5,-1)]
        ring += [(i,-5) for i in range(-5,0)]
        for n in range(241):
            u,v = ring[n%40]
            h = n//2
            for a,b in {(u,v),(round(u*.8),round(v*.8))}:
                self.box(a,h-2,z+b,a,h-1,z+b,WOOD)
                if n%2:
                    self.put(a,h,z+b,'spruce_slab',minecraft__vertical_half='bottom')
            if n%40==0:
                self.box(-2,h-1,z-6,2,h-1,z-6,GOLD)
        self.box(-1,138,z-1,1,160,z+1,GOLD)
        for h in range(146,160,4):
            self.ellipse(0,z,4,4,h,h,INK)
        self.ball(0,162,z,3,4,3,LIGHT)
        self.box(0,166,z,0,171,z,GOLD)

    def market(self):
        for s in SIDES:
            for j in range(3):
                x = s*(46+29*j)
                for k,z in enumerate((77,133)):
                    front = 1 if k==0 else -1
                    self.box(x-10,-1,z-10,x+10,-1,z+10,WOOD)
                    self.box(x-9,0,z-9,x+9,8,z+9,PAPER)
                    self.box(x-8,0,z-8,x+8,7,z+8,'air')
                    self.box(x-6,0,z+front*9,x+6,6,z+front*9,'air')
                    for t in SIDES:
                        self.box(x+t*9,3,z-5,x+t*9,6,z+5,'yellow_stained_glass')
                        for u in SIDES:
                            self.box(x+t*9,0,z+u*9,x+t*9,10,z+u*9,RED)
                        self.lantern(x+t*7,5,z+front*11)
                        self.box(x+t*6,0,z-3,x+t*6,0,z+3,DARK)
                        self.put(x+t*5,0,z,LIGHT)
                    self.box(x-4,0,z,x+4,1,z,DARK)
                    for i in range(-3,4,2):
                        self.put(x+i,2,z,[RED,GOLD,JADE,ROSE][(i+3)//2])
                    self.put(x,7,z,LIGHT)
                    self.roof(x,10,z,13,12,[TEAL,INK,JADE][(k+j)%3])
                    for u in range(-7,8):
                        self.put(x+u,6,z+front*10,RED if u%2 else PAPER)
                    self.destinations.append((f'Market {x} {z}',x,z+front*4,0))
            for z in (95,119):
                for i in range(35,114):
                    h = 9+round(4*((i%26-13)/13)**2)
                    self.put(i*s,h,z,DARK)
                    if i%26==0:
                        self.box(i*s,0,z,i*s,h,z,DARK)
                    elif i%4==0:
                        self.lantern(i*s,h-2,z)

    def dragon(self):
        # A tapered spine with separate belly, interrupted bands, crest and tail flame.
        pts = [(-62,88,209),(-63,99,243),(-80,71,285),(-44,60,331),
               (12,99,344),(62,114,311),(82,86,268),(71,66,213),
               (35,49,185),(-3,46,171),(-34,63,148),(-30,77,125)]
        curve = CubicSpline(np.arange(len(pts)),pts)
        for i in range(550,-1,-1):
            x,y,z = map(round,curve(i/50))
            r = min(10,2+(550-i)//42)
            self.ball(x,y,z,r,r,r,TEAL if i%23<3 else JADE)
            if r>2:
                self.ball(x,y-r//2,z,r-2,r//2+1,r-2,PAPER)
            if i%9==0:
                self.stroke([(x,y+r-2,z),(x,y+r+5,z+2),(x,y+r+8,z+5)],GOLD,1)
        for s in SIDES:
            self.stroke([(-30,77,125),(-29+s*6,84,119),(-31+s*9,94,123)],GOLD,2)
            for x,y,z in [(-69,82,268),(73,84,257)]:
                self.stroke([(x,y,z),(x+s*17,y-14,z+2),(x+s*21,y-20,z-9)],TEAL,3)
                for j in (-1,0,1):
                    self.stroke([(x+s*21,y-20,z-9),(x+s*21+j*5,y-23,z-16)],GOLD,1)
        x,y,z = pts[0]
        for j in range(18):
            t = j*tau/18
            a,b = round(15*cos(t)),round(15*sin(t))
            self.stroke([(x+a,y+b,z+5),(x+a*2,y+2*b,z+15),(x+round(2.2*a),y+2*b+6,z+25)],
                        'orange_concrete' if j%2 else GOLD,3)
        self.ball(x,y,z,18,16,19,JADE)
        self.ball(x,y-12,z-13,12,4,18,PAPER)
        self.ball(x,y-8,z-13,11,3,17,'black_concrete')
        self.ball(x,y-4,z-16,13,5,16,JADE)
        self.ball(x,y-2,z-28,12,5,6,TEAL)
        for s in SIDES:
            self.ball(x+s*6,y,z-32,3,2,2,INK)
            self.ball(x+s*11,y+4,z-13,6,6,5,TEAL)
            self.ball(x+s*11,y+4,z-16,5,5,4,LIGHT)
            self.ball(x+s*10,y+4,z-19,2,4,2,'black_concrete')
            self.put(x+s*10,y+6,z-21,LIGHT)
            self.stroke([(x+s*5,y+7,z-17),(x+s*16,y+12,z-14),(x+s*24,y+15,z-5)],GOLD,2)
            self.stroke([(x+s*9,y+10,z),(x+s*13,y+23,z+9),(x+s*19,y+34,z+12)],PAPER,2)
            self.stroke([(x+s*13,y+23,z+9),(x+s*22,y+26,z+6)],PAPER,2)
            self.stroke([(x+s*10,y-4,z-25),(x+s*24,y-6,z-33),(x+s*36,y+2,z-36),
                         (x+s*44,y+2,z-37),(x+s*52,y-8,z-35),(x+s*50,y-16,z-34)],GOLD,1)
            for j in (14,21,26):
                self.box(x+s*10,y-10,z-j,x+s*10,y-6,z-j+1,'smooth_quartz')
        self.ball(x,y-23,z-32,6,6,6,LIGHT)
        for j in range(0,360,5):
            t = j*pi/180
            self.ball(x+round(9*cos(t)),y-23+round(9*sin(t)),z-32,1,1,1,GOLD)

    def midway(self):
        # The wheel is a static 16-cabin lantern sculpture, with paired trusses.
        x,z = 202,155
        self.box(x-58,-1,z-14,x+58,-1,z+14,STONE)
        for t in SIDES:
            for s in SIDES:
                self.stroke([(x+s*29,0,z+t*8),(x,58,z+t*8)],INK,2)
            for radius,mat in [(48,RED),(43,GOLD),(21,JADE)]:
                ring = [(x+round(radius*cos(j*tau/360)),58+round(radius*sin(j*tau/360)),z+t*4)
                        for j in range(361)]
                self.stroke(ring,mat,1)
        for j in range(16):
            angle = j*tau/16
            u,v = round(48*cos(angle)),round(48*sin(angle))
            a,h = x+u,58+v
            for t in SIDES:
                self.line((x,58,z+t*4),(a,h,z+t*4),PAPER)
                self.line((a,h,z+t*4),(x+round(21*cos(angle+t*.39)),58+round(21*sin(angle+t*.39)),z+t*4),GOLD)
            self.box(a,h,z-6,a,h,z+6,DARK)
            self.box(a-3,h-6,z-3,a+3,h-1,z+3,RED if j%2 else TEAL)
            self.box(a-2,h-4,z-3,a+2,h-2,z+3,'yellow_stained_glass')
            self.box(a-4,h-1,z-4,a+4,h-1,z+4,GOLD)
            self.put(a,h-3,z-3,LIGHT)
        self.ball(x,58,z,10,10,10,GOLD)
        self.ball(x,58,z,7,7,12,RED)
        self.ball(x,58,z,4,4,13,LIGHT)
        self.destinations.append(('Sun wheel',x,170,0))

        # Seeded perfect maze. Remove exactly one hedge panel per tree edge.
        x,z,w,d = 124,51,21,13
        self.box(x,-1,z,x+5*w,-1,z+5*d,PAPER)
        hedge = dict(persistent_bit=True,update_bit=False)
        for i in range(w+1):
            self.box(x+5*i,0,z,x+5*i,3,z+5*d,'oak_leaves',**hedge)
        for j in range(d+1):
            self.box(x,0,z+j*5,x+5*w,3,z+j*5,'oak_leaves',**hedge)
        stack = [(0,7)]
        seen = set(stack)
        while stack:
            i,j = stack[-1]
            options = [(a,b) for a,b in [(i+1,j),(i-1,j),(i,j-1),(i,j+1)]
                       if 0<=a<w and 0<=b<d and (a,b) not in seen]
            if not options:
                stack.pop()
                continue
            a,b = self.rng.choice(options)
            stack.append((a,b))
            seen.add((a,b))
            u,v = x+5*max(i,a),z+5*max(j,b)
            self.box(u+(i==a),0,v+(j==b),u+4*(i==a),3,v+4*(j==b),'air')
            self.put(u+2*(i==a),-1,v+2*(j==b),LIGHT)
        assert len(seen)==w*d
        self.box(x,0,z+36,x,3,z+39,'air')
        self.box(x+61,0,z+d*5,x+64,3,z+d*5,'air')
        self.box(x+61,-1,z+d*5,x+64,-1,144,WOOD)
        self.gate(x+62,125,5)
        self.destinations.extend([('Maze entrance',126,88,0),('Maze heart',176,83,0),('Maze exit',186,114,0)])

        # A continuous blue-ice ribbon, raised sides, illuminated apex markers and start grid.
        xx,zz = np.mgrid[X0:X1+1,Z0:Z1+1]
        t = np.linspace(0,tau,1250)
        xs = np.rint(-209+80*np.cos(t)+6*np.sin(3*t)).astype(int)
        zs = np.rint(105+45*np.sin(t)+12*np.sin(2*t)).astype(int)
        mask = np.ones_like(xx,dtype=bool)
        mask[xs-X0,zs-Z0] = False
        dist = distance_transform_edt(mask)
        self.a[:,4,:][dist<12] = self.material(TEAL)
        self.a[:,4,:][dist<9] = self.material('blue_ice')
        walls = (dist>=9)&(dist<11)
        for h in (5,6):
            self.a[:,h,:][walls] = self.material('prismarine_bricks' if h==5 else JADE)
        self.a[:,6,:][walls&((xx+zz)%8==0)] = self.material(LIGHT)
        self.box(-140,0,102,-110,1,108,'air')
        self.box(-119,-1,102,-105,-1,108,WOOD)
        self.gate(-211,179,9)
        self.ice = list(zip(xs.tolist(),zs.tolist()))
        self.destinations.append(('Ice start',-129,105,0))
        for i in range(8):
            a,b = round(-213+37*cos(tau*i/8)),round(105+14*sin(tau*i/8))
            self.tree(a,0,b,10,True)
        self.gate(-214,103,10)

    def railway(self):
        for s in SIDES:
            x,z = s*186,231
            self.box(x-25,0,z-10,x+25,4,z+10,STONE)
            self.box(x-25,5,z-10,x+25,5,z+10,WOOD)
            for i in range(-24,25,8):
                for t in SIDES:
                    self.box(x+i,6,z+t*9,x+i,16,z+t*9,RED)
                    self.lantern(x+i,12,z+t*7)
            self.roof(x,17,z,28,13,TEAL if s==1 else INK)
            for i in range(12):
                a = 209+i
                self.box(x-5,-1,a,x+5,(i+1)//2-1,a,WOOD)
                if i%2==0:
                    self.box(x-5,i//2,a,x+5,i//2,a,'spruce_slab',minecraft__vertical_half='bottom')
            self.box(x-23,5,z-2,x+23,5,z-2,GOLD)
            self.destinations.append(('Station '+str(s),x,z-2,6))
        for n,route in enumerate(self.routes.values()):
            color = JADE if n==0 else RED
            for i,(x,z,y) in enumerate(route):
                px,pz,_ = route[i-1]
                ax,az = z-pz,x-px
                if i%12==0 and y>6:
                    for s in SIDES:
                        u,v = x+ax*s*2,z+az*s*2
                        self.box(u,-4,v,u,y-3,v,TEAL if not n else DARK)
                        for h in range(0,y-10,12):
                            self.line((u,h,v),(x-ax*s*2,h+10,z-az*s*2),color)
                        self.put(u,y-3,v,LIGHT)
                for k in range(-2,3):
                    self.put(x+ax*k,y-2,z+az*k,INK if abs(k)<2 else color)
                self.put(x,y-1,z,color)
                # Repeated lantern portals on the straight approaches.
                if (x==80 or x==-112) and 214<z<349 and z%17==0:
                    self.gate(x,z,5,y-2)
                    self.box(x-5,y-2,z,x+5,y-2,z,INK)
        # Cut every tunnel after the terrain, gates and trestles. Install rails last.
        for route in self.routes.values():
            for x,z,y in route:
                self.box(x-2,y,z-2,x+2,y+5,z+2,'air')
        for s in SIDES:
            x = s*186
            self.box(x-25,5,229,x+25,5,233,WOOD)
            self.box(x-23,5,229,x+23,5,229,GOLD)
        for route in self.routes.values():
            for i,(x,z,y) in enumerate(route):
                rail,_ = rail_state(route,i)
                self.put(x,y,z,'redstone_block')
                self.put(x,y+1,z,rail)


def build():
    park = Gardens()
    park.grounds()
    park.pagoda()
    park.market()
    park.midway()
    festival(park)
    park.dragon()
    park.railway()
    return park


def festival(b):
    for s in SIDES:
        # Seated foxes face visitors coming from the festival street.
        x,z = s*248,204
        b.ellipse(x,z,20,16,-1,0,INK)
        b.ellipse(x,z,19,15,1,1,GOLD)
        b.ellipse(x,z,18,14,2,2,INK)
        fur = 'orange_concrete'
        b.stroke([(x,9,z+8),(x+s*14,10,z+9),(x+s*22,22,z+12)],fur,5)
        b.stroke([(x+s*22,22,z+12),(x+s*21,30,z+13)],PAPER,4)
        b.ball(x,15,z,11,14,10,fur)
        b.ball(x,16,z-5,8,11,6,PAPER)
        for t in SIDES:
            b.ball(x+t*6,10,z-7,3,8,3,fur)
            b.ball(x+t*6,4,z-8,4,2,4,INK)
            for k in range(13):
                w = 6-k//2
                a = x+t*(9+k//3)
                b.box(a-w,35+k,z-5,a+w,35+k,z+2,INK if k>=9 else fur)
                if 2<k<9:
                    b.box(a-w+2,35+k,z-6,a+w-2,35+k,z-6,PINK)
        b.ellipse(x,z,11,12,22,24,RED)
        b.lantern(x,21,z-12,GOLD)
        b.ball(x,31,z-3,15,10,11,fur)
        for t in SIDES:
            b.ball(x+t*7,28,z-10,8,5,5,PAPER)
            b.stroke([(x+t*4,32,z-14),(x+t*8,33,z-14),(x+t*11,35,z-12)],INK,1)
        b.ball(x,29,z-14,6,4,5,PAPER)
        b.ball(x,31,z-18,3,2,2,INK)
        for i in range(7):
            b.tree(s*(33+13*i),0,49,9,i%3!=1)
        for a,c in [(293,55),(272,61),(304,161),(302,81),(293,174),(153,200),(213,192)]:
            if s==1 or (a,c) not in [(293,55),(272,61),(302,81)]:
                if b.get(s*a,0,c)==b.material('air'):
                    b.tree(s*a,0,c,10,True)
        for j in range(11):
            a,c = s*(134+14*j),189
            b.box(a,0,c,a,4,c,DARK)
            b.lantern(a,5,c)
        # Loose flights of paper lanterns mark the two high turns.
        for j in range(23):
            a = s*b.rng.randint(97,284)
            c = b.rng.randint(318,454)
            h = b.rng.randint(80,144)
            if any(abs(a-x)+abs(c-z)<12 and abs(h-y)<18
                   for track in b.routes.values() for x,z,y in track):
                continue
            b.ball(a,h,c,3,5,3,RED if j%3 else 'orange_concrete')
            b.ellipse(a,c,3,3,h,h,LIGHT)
            for t in SIDES:
                b.ellipse(a,c,2,2,h+t*4,h+t*4,GOLD)
            b.box(a,h-9,c,a,h-5,c,RED)
    for t in SIDES:
        for j in SIDES:
            b.box(14*t,0,448+12*j,14*t,15,448+12*j,RED)
            b.lantern(10*t,10,448+8*j)
    b.box(-17,-1,433,17,-1,463,WOOD)
    b.roof(0,16,448,21,17,TEAL)
    b.box(-2,10,448,2,19,448,DARK)
    b.ball(0,8,448,6,6,6,GOLD)
    b.ellipse(0,448,7,7,4,5,TEAL)
    b.destinations.append(('Bell shrine',0,438,0))
