"""Draw the exact generated blocks with illustrative materials and sunlight."""
import numpy as np
from PIL import Image, ImageDraw

import generate_galleon as g


COLORS = {
    g.WOOD: '985933', g.DARK: '603921', g.RED: 'bd2034', g.WINE: '941d32', g.SHADE: '751728',
    g.RIM: '482436', g.BLACK: '302331', g.COPPER: 'ce723e', g.GOLD: 'ffbf35', g.GLOW: 'ffde83',
    g.HONEY: 'fda52b', g.PUSH: '797069',
}


def overview(cells, direction=(1., .09, .36), scale=38):
    eye = np.array(direction)
    side = np.cross(eye, [0., 1., 0.])
    side /= np.linalg.norm(side)
    down = np.cross(eye, side)/np.linalg.norm(eye)
    proj = np.stack([side, down], axis=1)*scale
    centers = np.array(list(cells)) @ proj
    offset = 123-centers.min(axis=0)
    width, height = np.ceil(centers.max(axis=0)+offset+123).astype(int)
    im = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(im)
    for y in range(height):
        rgb = np.array([45, 98, 159]) + np.array([192, 130, 58])*y/height
        draw.line((0, y, width, y), tuple(rgb.astype(int)))
    light = np.array([.59, 1., .42])
    samples = [tuple(np.round([.49, .49, .49] * np.sign(eye) + j*light).astype(int)) for j in range(1, 21)]
    for p in sorted(cells, key=lambda p: eye @ p):
        color = np.array(list(bytes.fromhex(COLORS[cells[p]])))
        shade = any(g.add(p, d) in cells for d in samples)
        for i, mul in enumerate((1., .57, .81)):
            a, b, c = np.roll(np.eye(3), -i, axis=0)
            a *= np.sign(eye[i])
            if tuple(p+a) in cells:
                continue
            pts = [tuple((p+a*.5+b*u+c*v) @ proj+offset) for u, v in
                   [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]]
            if cells[p] == g.GLOW:
                mul = 1.13
            elif shade:
                mul *= .72
            rgb = np.clip(color*mul, 0, 255)
            draw.polygon(pts, tuple(rgb.astype(int)), tuple((rgb*.81).astype(int)), width=2)
            draw.line(pts[:2], tuple(np.minimum(rgb*1.1, 255).astype(int)), width=2)
    return im.resize((width//2, height//2), Image.Resampling.LANCZOS)


def model():
    cells = {p: m for _, group in g.layout() for p, m in group.items()}
    cells.update(g.DRIVE)
    return cells


if __name__ == "__main__":
    folder = g.ROOT/"docs/galleon"
    folder.mkdir(exist_ok=True)
    overview(model()).save(folder/"overview.png")
