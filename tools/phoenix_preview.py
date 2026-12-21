"""Render the generated blocks from the front with a simulated peak lamp cue."""
import cv2
import numpy as np
from PIL import Image

import phoenix_geometry as g

COLORS = {
    g.BRICK:'372f42', g.TRIM:'514354', g.OB:'1e1728', g.DARK:'241e2e',
    g.GOLD:'ffbe34', g.WINE:'4b1529', g.RED:'8c1426', g.FIRE:'e02c1d',
    g.AMBER:'ff7119', g.SUN:'ffe050', g.HOT:'ffde82', g.LIGHT:'ff9641',
    g.LAMP:'fff0ae', 'glass':'ff6320', 'lava':'ff5315', 'magma':'b44517',
    'chiseled_polished_blackstone':'5b4040','sticky_piston':'8b6653',
    'emerald_block':'30cc89','stone_button':'aba399','lever':'886849','dispenser':'65504b',
}


def render(t, filename, terrace=False):
    # Painter's algorithm. An oblique view keeps the complete 160-block span visible.
    a = t.a.copy()
    a[a == t.material('air')] = -1
    # Hide the two sub-block controls beside the camera rather than drawing cubes.
    if terrace:
        for x in (-2,2):
            a[x-g.X0,9-g.Y0,26-g.Z0] = -1
    scale = 12
    w,h = 226*scale,182*scale
    if terrace:
        w,h = 2880,1620
    sky = np.interp(np.arange(h), [0,h*.52,h*.78,h], [0,.45,1,.25])
    rgb = np.array([14,11,34]) + sky[:,None]*[136,47,37]
    img = np.broadcast_to(rgb[:,None,:], (h,w,3)).copy().astype('uint8')
    rng = np.random.default_rng(25)
    for x,y in rng.uniform([0,0],[w,.69*h],(780,2)):
        cv2.circle(img,(int(x),int(y)),int(rng.integers(1,3)),(255,215,166),-1)
    lit = np.zeros_like(img)
    pal = np.array([list(bytes.fromhex(COLORS.get(b.name[10:], '000000'))) for b in t.blocks])
    glowing = [i for i,b in enumerate(t.blocks) if b.name[10:] in [g.HOT,g.LIGHT,g.LAMP,'glass','lava','magma']]
    faces = []
    sides = [(0,1,.67),(1,1,1.18),(2,-1,.92)]
    if terrace:
        sides += [(0,-1,.73),(1,-1,.68)]
    for axis,step,shade in sides:
        other = np.roll(a,-step,axis=axis)
        idx = [slice(None)]*3
        idx[axis] = -1 if step>0 else 0
        other[tuple(idx)] = -1
        points = np.column_stack(np.where((a>=0)&(other<0)))
        v = np.eye(3)[axis]*step
        b,c = np.delete(np.eye(3),axis,axis=0)
        corners = np.array([v-b-c,v+b-c,v+b+c,v-b+c])*.5
        faces.append((points,corners,shade))
    projection = np.array([[-.99,-.025],[0,-.98],[-.14,-.18]])*scale
    vertices, shades, depth, ids = [],[],[],[]
    for pts, corners, shade in faces:
        coords = pts+[g.X0+.5,g.Y0-76,g.Z0-96]
        if terrace:
            # From the center of the terrace, looking up 22 degrees at 65 degrees vertical FOV.
            coords = pts+[g.X0+.5,g.Y0+.5-9.62,g.Z0-24]
            visible = (coords[:,2]>1) & (coords@corners.mean(0)<0) & (coords@[0,.3746,.9272]>1)
            coords,pts = coords[visible],pts[visible]
            x,y,z = (coords[:,None,:]+corners).transpose((2,0,1))
            tilt = np.deg2rad(22)
            size = h/2/np.tan(np.deg2rad(32.5))/(y*np.sin(tilt)+z*np.cos(tilt))
            xy = np.stack((w/2-x*size,h/2-(y*np.cos(tilt)-z*np.sin(tilt))*size),axis=-1)
            vertices.append(np.rint(xy).astype('int32'))
            depth.append(-np.linalg.norm(coords+corners.mean(0),axis=1))
        else:
            vertices.append(np.rint((coords[:,None,:]+corners)@projection+[w/2,h*.468]).astype('int32'))
            depth.append((coords+corners.mean(0))@[.14,.18,-1])
        shades.append(shade*rng.uniform(.91,1.08,len(pts)))
        ids.append(a[tuple(pts.T)])
    vertices, shades, depth, ids = map(np.concatenate,(vertices,shades,depth,ids))
    colors = np.clip(pal[ids]*shades[:,None],0,255).astype('uint8').tolist()
    glow = np.isin(ids,glowing)
    for i in np.argsort(depth):
        cv2.fillConvexPoly(img,vertices[i],colors[i])
        cv2.fillConvexPoly(lit,vertices[i],colors[i] if glow[i] else (0,0,0))
    small = cv2.resize(lit,(w//4,h//4),interpolation=cv2.INTER_AREA)
    bloom = sum(cv2.GaussianBlur(small.astype('float32'),(0,0),s)*k for s,k in [(3,.23),(11,.27),(31,.29)])
    frame = np.clip(img+cv2.resize(bloom,(w,h)),0,255).astype('uint8')
    Image.fromarray(frame).resize((w//2,h//2),Image.Resampling.LANCZOS).save(filename)
