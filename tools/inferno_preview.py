"""Oblique voxel view of the installed, retracted bridge."""
import cv2
import numpy as np
from PIL import Image

COLORS = {
    'polished_blackstone_bricks':'4c4557','polished_blackstone':'5b5364',
    'blackstone':'382e3d','iron_block':'bcc0ca','deepslate_tiles':'242432',
    'waxed_cut_copper':'c86438','gold_block':'ffbe34','shroomlight':'ff8930',
    'ochre_froglight':'fff6b8','red_nether_brick':'771423','lava':'ff5315',
    'lime_stained_glass':'6cb543','orange_stained_glass':'ff6b15',
    'glass':'758393','sticky_piston':'8b6653','redstone_lamp':'ab5931',
    'emerald_block':'30cc89','stone_button':'aba399','red_concrete':'ba2323',
    'polished_blackstone_brick_stairs':'534867','redstone_wire':'8f111b',
    'lightning_rod':'e78143','warped_fence_gate':'247571','noteblock':'724022',
    'unpowered_repeater':'8d8580','unpowered_comparator':'766770',
}


def render(t, filename, cutaway=False):
    a = t.a.copy()
    a[a == t.material('air')] = -1
    scale = 19
    w,h = 192*scale,154*scale
    if cutaway:
        # Illustration after six quartets, with the near gatehouse cut away.
        # Move the actual tile palette entries and expose the piston arms.
        for side in (-1,1):
            for z in range(-20,4):
                k = 64+(z if side==1 else -1-z)
                for x,d in ((12,1),(15,-1)):
                    src,dst = 64+side*x,64+side*(x+d)
                    a[dst,18,k] = a[src,18,k]
                    a[src,18,k] = a[64+side*(x-d),18,k]
        a[:,:,:44] = -1
        a[:,:,91:] = -1
        a[:37,:,:] = -1
        a[91:,:,:] = -1
        a[:,19:,:] = -1
        scale = 47
        w,h = 78*scale,72*scale
    sky = np.interp(np.arange(h), [0,h*.52,h*.78,h], [0,.45,1,.25])
    rgb = np.array([14,11,34]) + sky[:,None]*[136,47,37]
    img = np.broadcast_to(rgb[:,None,:], (h,w,3)).copy().astype('uint8')
    rng = np.random.default_rng(25)
    for x,y in rng.uniform([0,0],[w,.69*h],(780,2)):
        cv2.circle(img,(int(x),int(y)),int(rng.integers(1,3)),(255,215,166),-1)
    lit = np.zeros_like(img)
    pal = np.array([list(bytes.fromhex(COLORS.get(b.name[10:], '000000'))) for b in t.blocks])
    glowing = [i for i,b in enumerate(t.blocks) if b.name[10:] in ['shroomlight','ochre_froglight','lava','orange_stained_glass']]
    faces = []
    sides = [(0,1,.67),(1,1,1.18),(2,-1,.92)]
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
    projection = np.array([[-.87,.31],[0,-.8],[-.50,-.53]])*scale
    if cutaway:
        projection = np.array([[-.955,.26],[0,-.50],[-.3,-.83]])*scale
    vertices, shades, depth, ids = [],[],[],[]
    for pts, corners, shade in faces:
        coords = pts+[-63.5,-25,-63.5]
        if cutaway:
            coords = pts+[-64,-9,-67]
        verts = coords[:,None,:]+corners
        if cutaway:
            thin = np.isin(a[tuple(pts.T)], [i for i,b in enumerate(t.blocks) if b.name.endswith(
                ('redstone_wire','unpowered_comparator','unpowered_repeater'))])
            verts[thin,:,1] -= .76*(corners[None,:,1]+.5)
        vertices.append(np.rint(verts@projection+[w/2,h*.468]).astype('int32'))
        depth.append((coords+corners.mean(0))@([.30,1.73,-.955] if cutaway else [.50,.75,-.87]))
        shades.append(shade*rng.uniform(.91,1.08,len(pts)))
        ids.append(a[tuple(pts.T)])
    if cutaway:
        projection = np.array([[-.955,.26],[0,-.50],[-.3,-.83]])*scale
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
