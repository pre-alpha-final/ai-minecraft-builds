"""Orthographic projections of the placed blocks, including cast shadows."""
from math import sin, cos, radians

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lantern_skies_geometry import X0, Y0, Z0, X1, Z1

COLORS = dict(
    stone='878789',grass_block='78a452',air='000000',smooth_sandstone='eddaac',
    prismarine='5e9992',water='3587bd',deepslate_tiles='343343',smooth_quartz='fff5e3',
    birch_planks='e6c989',spruce_planks='ae7a50',sea_lantern='fff7cf',red_concrete='c63425',
    smooth_quartz_slab='fdf6e3',gold_block='ffcb42',dark_oak_planks='533331',andesite='aba6a0',
    moss_block='688849',spruce_leaves='255c48',cherry_leaves='ffaaba',green_concrete='567637',
    pink_concrete='ff799f',magenta_concrete='b83990',yellow_stained_glass='ffab37',
    oxidized_copper='49b09b',spruce_slab='ae7a50',dark_prismarine='1e605b',stone_bricks='999397',
    oak_leaves='458343',blue_ice='83bcff',prismarine_bricks='7ac1ac',orange_concrete='ef6b15',
    black_concrete='201928',redstone_block='ca2819',rail='8d8887',golden_rail='ffbb38')


def palette(b):
    return np.array([list(bytes.fromhex(COLORS[m.name[10:]])) for m in b.blocks]+[[0,0,0]])


def render(b,path,angle=19,elevation=35,focus=None):
    a,e = radians(angle),radians(elevation)
    # From the entrance, positive X is on the left.
    matrix = np.array([[-cos(a),0,-sin(a)],[sin(a)*sin(e),-cos(e),-cos(a)*sin(e)],
                       [sin(a)*cos(e),sin(e),-cos(a)*cos(e)]])
    solid = (b.a>=0)&(b.a!=b.material('air'))
    rgb = palette(b)
    bright = b.material('sea_lantern')
    corners = np.array([[x,y,z] for x in (0,640) for z in (0,450) for y in (0,155)])
    xy = corners@matrix[:2].T
    scale = 6
    origin = 90-xy.min(axis=0)*scale
    size = (np.ptp(xy,axis=0)*scale+180).astype(int)
    if focus:
        x,y,z,scale = focus
        size = np.array([3600,2400])
        origin = size/2-matrix[:2]@np.array([x-X0,y-Y0,z-Z0])*scale
    image = Image.new('RGB',tuple(size),'#e2efe9')
    draw = ImageDraw.Draw(image)
    # Project blockers down along the sunlight vector.
    shadow = np.zeros_like(solid)
    for h in range(solid.shape[1]-2,-1,-1):
        layer = solid[:,h+1,:]|shadow[:,h+1,:]
        dx,dz = (h%3!=0)*1,(h%3==0)*1
        shadow[:640-dx,h,dz:] = layer[dx:,:(450-dz)]
    surfaces = []
    for axis,step in [(0,1),(1,1),(2,-1)]:
        visible = solid&~np.roll(solid,-step,axis=axis)
        idx = np.nonzero(visible)
        pts = np.stack(idx,axis=1).astype(np.int32)
        coords = pts@matrix.T
        coords[:,:2] = coords[:,:2]*scale+origin
        block = b.a[idx]
        shade = np.where(shadow[idx],.69,1.)*[.91,1.08,.79][axis]
        shade *= .97+((pts[:,0]*13+pts[:,1]*3+pts[:,2]*7)%11)*.006
        shade[block==bright] = 1.1
        colors = np.clip(rgb[block]*shade[:,None],0,255).astype('uint8')
        surfaces.append(np.column_stack((coords,colors,np.full(len(block),axis),block)))
    faces = np.vstack(surfaces)
    faces = faces[(faces[:,0]>-2*scale)&(faces[:,0]<size[0]+2*scale)&
                  (faces[:,1]>-2*scale)&(faces[:,1]<size[1]+2*scale)]
    shapes = {}
    for i,block in enumerate(b.blocks):
        h = .12 if block.name.endswith('rail') else .5 if block.name.endswith('_slab') else 1
        for axis,verts in enumerate([[(1,0,0),(1,h,0),(1,h,1),(1,0,1)],
                                     [(0,h,0),(1,h,0),(1,h,1),(0,h,1)],
                                     [(0,0,0),(1,0,0),(1,h,0),(0,h,0)]]):
            shapes[axis,i] = (np.array(verts)@matrix[:2].T*scale).tolist()
    for x,y,_,r,g,blue,axis,i in faces[np.argsort(faces[:,2])].tolist():
        draw.polygon([(x+u,y+v) for u,v in shapes[axis,i]],fill=(int(r),int(g),int(blue)))
    image.resize(tuple(size//2),Image.Resampling.LANCZOS).save(path)


def plan(b,path):
    solid = (b.a>=0)&(b.a!=b.material('air'))
    top = solid.shape[1]-1-np.argmax(solid[:,::-1,:],axis=1)
    x,z = np.indices(top.shape)
    rgb = palette(b)[b.a[x,top,z]]*(.56+.002*top[:,:,None])
    base = Image.fromarray(rgb[::-1,::-1].transpose(1,0,2).astype('uint8'))
    image = Image.new('RGB',(1400,1120),'#112432')
    image.paste(base.resize((1280,900),Image.Resampling.NEAREST),(60,84))
    d = ImageDraw.Draw(image)
    def point(x,z):
        return 61+2*(X1-x),85+2*(Z1-z)
    font = ImageFont.truetype('arialbd.ttf',21)
    title = ImageFont.truetype('arialbd.ttf',33)
    d.text((60,22),'Lantern Skies',font=title,fill='white')
    d.text((1340,42),'640 × 450    /    Entrance at bottom',font=font,fill='#c0d5df',anchor='rm')
    for j,(name,track) in enumerate(b.routes.items()):
        color = ['#7dfff1','#ff9061'][j]
        d.text((440+250*j,42),name,font=font,fill=color,anchor='lm')
        pts = [point(x,z) for x,z,y in track]
        for c,w in [('#172739',10),(color,5)]:
            d.line(pts+[pts[0]],fill=c,width=w)
        for i in range(25,len(track),49):
            a,c = pts[i]
            u,v = pts[i+1][0]-a,pts[i+1][1]-c
            d.polygon([(a+5*u,c+5*v),(a-3*u+3*v,c-3*v),(a-3*u-3*v,c-3*v)],fill='white')
    d.line([point(x,z) for x,z in b.ice],fill='#a8d7ff',width=4)
    for i,(name,x,z) in enumerate([('Market',56,107),('Hedge maze',177,83),('Sun wheel',202,155),
                                    ('Ice boats',-129,105),('Cloud Serpent',186,226),('Foxfire',-186,226),
                                    ('Seven-storey pagoda',0,266),('Jade dragon',-62,209)],1):
        a,c = point(x,z)
        d.ellipse((a-16,c-16,a+16,c+16),fill='#142537',outline='white',width=2)
        d.text((a,c),str(i),font=font,anchor='mm',fill='white')
        d.text((60+325*((i-1)%4),1007+43*((i-1)//4)),f'{i}    {name}',font=font,fill='#f7edcc')
    image.save(path)
