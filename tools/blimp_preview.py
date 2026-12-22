"""Orthographic preview of the docked voxel map with approximate colors and light."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import generate_blimp as g


def render():
    cells = {p: m for _, group in g.sections() for e in group for part in e.parts for p, m in part.items()}
    colors = {
        g.DARK: '553525', g.WOOD: 'af7149', g.SLIME: '95bd57', g.HONEY: 'fda52b',
        g.LIGHT: 'f3ffff', g.CANVAS: 'ffe6b4', g.COPPER: 'd77846', g.TRIM: '419686',
        g.PUSH: '797069', g.PULL: '83765b', g.BRASS: 'ffbc32', g.GLASS: 'd6faff', g.HELM: '52ccff',
    }
    width, height = 2700, 2100
    im = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(im)
    for y in range(height):
        color = np.array([43, 109, 168]) + np.array([199, 127, 55])*y/height
        draw.line((0, y, width, y), tuple(color.astype(int)))
    eye = np.array([1., .22, .45])
    right = np.cross(eye, [0., 1., 0.])
    right /= np.linalg.norm(right)
    down = np.cross(eye, right)/np.linalg.norm(eye)
    proj = np.stack([right, down], axis=1)*60

    def project(p):
        return tuple((np.array(p)-[1., 14., 23.]) @ proj+[width/2, height/2])

    light = np.array([.56, 1., -.47])
    for p in sorted(cells, key=lambda p: eye @ p):
        color = np.array(list(bytes.fromhex(colors[cells[p]])))
        for i, mul in enumerate((.97, 1.12, .73)):
            a, b, c = np.roll(np.eye(3), -i, axis=0)
            if tuple(p+a) in cells:
                continue
            pts = [project(p+a+b*u+c*v) for u, v in [(0, 0), (1, 0), (1, 1), (0, 1)]]
            if cells[p] == g.LIGHT:
                mul = 1.05
            elif any(tuple(np.round(p+a*.51+j*light)) in cells for j in range(1, 16)):
                mul *= .69
            rgb = np.clip(color*mul, 0, 255)
            draw.polygon(pts, tuple(rgb.astype(int)), tuple((rgb*.78).astype(int)), width=2)
            draw.line(pts[:2], tuple(np.minimum(rgb*1.15, 255).astype(int)), width=2)
    folder = Path(__file__).resolve().parents[1]/"docs/blimp"
    folder.mkdir(exist_ok=True)
    im.resize((1080, 840), Image.Resampling.LANCZOS).save(folder/"overview.png")


if __name__ == "__main__":
    render()
