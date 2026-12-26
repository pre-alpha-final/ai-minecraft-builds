'''First-person views of generated voxels, with approximate block lighting.

Requires NumPy, Numba, SciPy and Pillow. No Minecraft textures or client captures.
'''
from pathlib import Path
import numpy as np
from numba import njit, prange
from PIL import Image
from scipy.ndimage import maximum_filter1d, gaussian_filter
from mountain_preview import COLORS
from king_geometry import build, X0, Y0, Z0, FIRE, TORCH, LEVER, SEA, FINAL

OUT = Path(__file__).resolve().parents[1]/'docs/mountain_king_scripted'


@njit(parallel=True)
def cast(grid, eye, pitch, yaw, torch, lever, width=1440, height=864):
    # Return nearest surface and the adjacent cell.
    view = np.zeros((height,width,5),np.int32)
    for row in prange(height):
        for col in range(width):
            f = width*(.55 if eye[2]<0 else .37)
            u,v = (width/2-col)/f,(height/2-row)/f
            dx = u*np.cos(yaw)+(1-v*pitch)*np.sin(yaw)
            dy = v+pitch
            dz = (1-v*pitch)*np.cos(yaw)-u*np.sin(yaw)
            start = max(0.,-eye[2]/dz+.0001)
            x,y,z = eye[0]+dx*start,eye[1]+dy*start,eye[2]+dz*start
            a,b,c = int(np.floor(x)),int(np.floor(y)),int(np.floor(z))
            i,j,k = (1 if dx>0 else -1),(1 if dy>0 else -1),(1 if dz>0 else -1)
            U,V,W = 1/(abs(dx)+1e-12),1/(abs(dy)+1e-12),1/(abs(dz)+1e-12)
            X,Y,Z = abs(a+(i>0)-x)*U,abs(b+(j>0)-y)*V,abs(c+(k>0)-z)*W
            normal = -3
            while 0<=a<384 and 0<=b<240 and 0<=c<320:
                material = grid[a,b,c]
                hit = material>0
                # Thin controls would otherwise fill a whole cubic metre.
                if material == torch or material == lever:
                    hit = False
                    for part in range(2):
                        if material == torch:
                            r, low, high, offset = .07, 0., .64, 0.
                        elif part == 0:
                            r, low, high, offset = .22, 0., .18, 0.
                        else:
                            r, low, high, offset = .065, .18, .64, .07
                        left = (a+.5-r-x)/(dx+1e-12)
                        right = (a+.5+r-x)/(dx+1e-12)
                        top = (b+high-y)/(dy+1e-12)
                        bottom = (b+low-y)/(dy+1e-12)
                        near = (c+.5+offset-r-z)/dz
                        far = (c+.5+offset+r-z)/dz
                        if max(min(left,right),min(top,bottom),near)<=min(max(left,right),max(top,bottom),far):
                            hit = True
                            break
                if hit:
                    view[row,col,0] = a
                    view[row,col,1] = b
                    view[row,col,2] = c
                    view[row,col,3] = normal
                    view[row,col,4] = grid[a,b,c]
                    break
                if X<Y and X<Z:
                    a += i
                    X += U
                    normal = -i
                elif Y<Z:
                    b += j
                    Y += V
                    normal = -2*j
                else:
                    c += k
                    Z += W
                    normal = -3*k
    return view


def render(t, view, name, time=None):
    colors = dict(COLORS, blue_terracotta='554366',dark_prismarine='24554f',
                  smooth_quartz='fff3e6',red_nether_brick='721e27',redstone_lamp='543628',
                  sea_lantern='cfffff')
    palette = np.array([list(bytes.fromhex(colors[b.name[10:]])) for b in t.blocks],float)
    a,b,c,n,m = view.transpose(2,0,1)
    shade = np.select([n==2, n==-2, n==1, n==-1],[1,.54,.88,.71],.94)
    shade *= 1+((a*17+b*23+c*29)%17-8)*.009
    image = palette[m]*shade[:,:,None]
    if time is not None:
        # A light loses one level per block of taxicab distance in open air.
        light = np.zeros(t.a.shape,np.uint8)
        light[np.isin(t.a,[t.material(FIRE),t.material(TORCH)])] = 15
        cold = np.zeros_like(light,bool)
        for (x,y,z),(when,kind) in t.lights.items():
            if when<=time:
                light[x-X0,y-Y0,z-Z0] = 15
                cold[x-X0,y-Y0,z-Z0] = kind==SEA
        region = np.s_[85:300,:178,75:265]
        layer = light[region]
        air = t.a[region]==0
        for _ in range(14):
            more = np.maximum.reduce([maximum_filter1d(layer,3,axis=i) for i in range(3)])
            np.maximum(layer,np.maximum(more,1)-1,out=layer,where=air)
        intensity = light[a+(n==1)-(n==-1),b+(n==2)-(n==-2),c+(n==3)-(n==-3)]/15
        image *= .043+intensity[:,:,None]**1.35*np.array([1.13,1.0,.84])
        image += [3,4,9]
        emit = light[a,b,c]==15
        image[emit] = [255,188,77]
        image[cold[a,b,c]] = [178,253,255]
        image += gaussian_filter(image*emit[:,:,None],(5,5,0))*.44
    else:
        image[m==0] = palette[0]
        rows = np.arange(len(image))[:,None]
        image[(m==0)&(rows>len(image)/2+.21*image.shape[1]*.55)] = palette[t.material('grass_block')]
    Image.fromarray(image.clip(0,255).astype(np.uint8)).save(OUT/(name+'.png'))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    t = build()
    origin = np.array([X0,Y0,Z0])
    def camera(pos, pitch, yaw=0.):
        return cast(t.a,np.array(pos)-origin,pitch,yaw,t.material(TORCH),t.material(LEVER))
    render(t,camera([.5,60.62,122.5],.04),'hall',FINAL)
    # Include the undisturbed Classic Flat ground around the approach.
    grass = t.a[:,-1-Y0,:]
    grass[grass==0] = t.material('grass_block')
    render(t,camera([.5,1.62,-60.],.36),'gate')
