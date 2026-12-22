"""Generate and validate the Bedrock sky galleon and its scripted shell runs."""
import argparse
import json
from itertools import groupby, product
from pathlib import Path

from cardinal_snap import transform_public_lines, line_ending
from generate_blimp import draw, audit_commands, HONEY, PUSH, DARK, WOOD, BRASS, COPPER

ROOT = Path(__file__).resolve().parents[1]
NAME = "29_fantasy_sky_galleon"
# Model-space keel y=9, tail z=-35 and nose z=29. Export in player coordinates.
OFFSET = (0, -6, 3)
FLOOR = (0, 20, 24)
RED, WINE, SHADE = "red_wool", "red_concrete", "red_nether_brick"
RIM, BLACK, GLOW = "nether_brick", "polished_blackstone", "shroomlight"
GOLD = BRASS
AXES = list(product((-1, 0, 1), repeat=3))
FACES = [d for d in AXES if sum(map(abs, d)) == 1]


def add(p, d):
    return tuple(a+b for a, b in zip(p, d))


def shift(p, dz):
    x, y, z = p
    return x, y, z+dz


DECK_LENGTH = 2
BACKSTOP = (FLOOR[0], FLOOR[1] + 1, FLOOR[2])
DRIVE = {shift(FLOOR, i): HONEY for i in range(DECK_LENGTH)}
DRIVE[BACKSTOP] = HONEY
DRIVE[shift(FLOOR, -1)] = PUSH


def balloon():
    # A thin, closed, ribbed silk envelope. The six-neighbour boundary preserves
    # the longitudinal facets and the tapered end caps without filling the gas cell.
    cells, inside = {}, set()
    for z in range(-28, 27):
        r = 9.35 * (1-abs((z+1)/27.5)**2.32)**.56
        for x, dy in product(range(-10, 11), repeat=2):
            if x*x+dy*dy <= r*r:
                inside.add((x, 34+dy, z))
    for p in sorted(inside):
        if all(add(p, d) in inside for d in FACES):
            continue
        x, y, z = p
        dy = abs(y-34)
        belt = abs(z+1)
        m = RED if dy not in (2, 6, 8) else WINE
        if belt in (11, 22) or belt >= 26:
            m = GOLD
        elif belt in (12, 23, 25):
            m = SHADE
        if belt < 22 and abs(x) > 3:
            # One large lozenge and two pairs of smaller ones on each broadside.
            for center, size in [(0, 5), (8, 1), (16, 2)]:
                dist = abs(belt-center)+dy
                if dist == size or (center == 0 and dist <= 1):
                    m = GOLD
                elif dist < size:
                    m = GLOW if dist == 0 else SHADE
            if dy == 0 and belt in (6, 13, 19, 20, 21):
                m = COPPER
        cells[p] = m
    for z, r in [(27, 2), (28, 1), (29, 0)]:
        for x, y in product(range(-r, r+1), repeat=2):
            if abs(x)+abs(y) <= r:
                cells[x, 34+y, z] = GLOW if z == 29 else GOLD
    # Four swept tail vanes. Edge piping continues around the hooked tips.
    vane = set()
    for h in range(13):
        for z in range(-31-h//3, -23-max(0, h-5)+1):
            vane.add((h, z))
    for h, z in sorted(vane):
        edge = any((h+dh, z+dz) not in vane for dh, dz in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        m = GOLD if edge or abs(h-8)+abs(z+30) <= 1 else WINE
        for side in [-1, 1]:
            for p in [(0, 34+side*h, z), (side*h, 34, z)]:
                if p not in inside:
                    cells[p] = m
    for z in range(-32, -26):
        for x, y in product(range(-2, 3), repeat=2):
            if x*x+y*y <= 4:
                cells[x, y+34, z] = GOLD if z in (-32, -29) else RIM
    return cells


def vessel():
    cells = {}

    def beam(x, y, a, b, m):
        for z in range(a, b+1):
            cells[x, y, z] = m

    # Hull planks curve upward at the ends. Successive strakes flare outward.
    for z in range(-23, 20):
        half = min(6, 3+(z+23)//2, 1+(21-z)//2)
        rise = max(0, (-13-z)//3, (z-11)//3)
        for layer in range(7):
            w = max(0, half-(5, 3, 2, 1, 0, 0, 0)[layer])
            y = 9+layer+rise
            for x in range(-w, w+1):
                if layer in (0, 6) or abs(x) >= w-1:
                    cells[x, y, z] = [RIM, DARK, WOOD, DARK, DARK, WOOD, DARK][layer]
            for side in (-1, 1):
                if layer in (2, 5):
                    cells[side*w, y, z] = GOLD if layer == 5 else COPPER
                if layer == 4 and z % 4 == 0:
                    cells[side*w, y, z] = GLOW
                if layer == 6:
                    cells[side*w, y+1, z] = DARK
                    if z % 4 == 0:
                        cells[side*w, y+2, z] = GOLD
        for x in range(-half+1, half):
            cells[x, 15+rise, z] = WOOD
    for s in (-1, 1):
        for i in range(7):
            cells[s*(5-i//2), 13+i//2, 13+i] = GOLD
        for z in (-9, 0, 9):
            for y in (17, 18):
                cells[6*s, y, z] = BLACK if y == 17 else GLOW
    # Stepped sterncastle with two rows of glowing gallery windows.
    for y, start, end, w in [(18, -23, -12, 5), (22, -22, -16, 4)]:
        for level in range(4):
            for x, z in product(range(-w, w+1), range(start, end+1)):
                if level in (0, 3) or abs(x) == w or z in (start, end):
                    m = DARK if level in (0, 3) else WOOD
                    if level in (1, 2) and (z-start+x) % 3 and (abs(x) < w or z not in (start, end)):
                        m = GLOW
                    cells[x, y+level, z] = m
        for s in (-1, 1):
            beam(s*(w+1), y+3, start, end, GOLD)
            for z in (start, end):
                for h in range(4):
                    cells[s*w, y+h, z] = RIM
                cells[s*w, y+4, z] = GLOW
        for x in range(-w, w+1):
            cells[x, y+3, start-1] = GOLD
    # Two pennants, curved suspension stays and golden anchor collars.
    for s in (-1, 1):
        for z in (-17, -8, 6, 15):
            for y in range(16, 32):
                x = 6+round(2*(y-16)/15)
                v = z+round((1 if z > 0 else -1)*(y-16)/5)
                for t in (y, y+1):
                    cells[x*s, t, v] = GOLD if y in (16, 29, 30) else DARK
            for x in range(4, 9):
                cells[x*s, 31, v] = GOLD if x >= 7 else DARK
            for x in range(4, 7):
                cells[x*s, 16, z] = GOLD
        for z in (-5, 3):
            for y in range(22, 29):
                cells[s*5, y, z] = GOLD if y == 22 else RIM
            for v in range(z-1, z+2):
                cells[s*5, 24, v] = RED
                cells[s*5, 23, v] = GOLD if v == z else RED
    return cells


def layout():
    hull = vessel()
    # Rake the stem forward three blocks above the existing keel. Carry the
    # gold band up the narrowing sides and stop one block short of the honey.
    for z, base in enumerate((12, 14, 16, 18), start=20):
        for y in range(base, 20):
            hull[0, y, z] = DARK if y == 19 else WOOD
        hull[0, base, z] = RIM if z == 20 else DARK
        if z < 22:
            hull[0, base+1, z] = COPPER
            hull[0, base+2, z] = COPPER
            for side in (-1, 1):
                for y in range(max(base+1, 15), 19):
                    hull[side, y, z] = GOLD if y == 17 else DARK
    hull[0, 17, 22] = DARK
    hull[0, 18, 22] = GOLD
    assert max(v for _, _, v in hull) == FLOOR[2]-1
    silk = {p: m for p, m in balloon().items() if p not in hull}
    return [("Galleon and rigging", hull), ("Crimson envelope and fins", silk)]


def validate(shell):
    # The piston pushes only the honey. The script resets it after extension,
    # then advances the shell. Check the full sweep and the power socket.
    assert not {HONEY, PUSH, "sticky_piston", "slime"} & set(shell.values())
    for step in (0, 1):
        assert all(add(shift(BACKSTOP, step), d) not in shell for d in FACES)
    for step in range(DECK_LENGTH + 1):
        floor = shift(FLOOR, step)
        assert all(add(floor, d) not in shell for d in FACES)
        assert all(shift(floor, dz) not in shell for dz in (-2, -1, 0))
        _, y, z = floor
        assert all((0, h, z) not in shell for h in range(9, y))
        assert all(h != y+2 or v < z for x, h, v in shell)
        assert all((x, h, z) not in shell for x in range(-5, 6) for h in (y+1, y+2, y+3))


def runs(cells):
    # A row [x,y,z0,z1] covers every block including both ends.
    for (x, y), points in groupby(sorted(cells), key=lambda p: p[:2]):
        first = last = None
        for _, _, z in points:
            if last is None or z != last+1:
                if last is not None:
                    yield [x, y, first, last]
                first = z
            last = z
        yield [x, y, first, last]


def generate():
    groups = layout()
    shell = {p: m for _, group in groups for p, m in group.items()}
    validate(shell)
    expected = {}
    body = []
    for title, group in groups + [("Single piston, honey deck and rear backstop", DRIVE)]:
        blocks = {add(p, OFFSET): m for p, m in group.items()}
        expected.update(blocks)
        body += ["# === "+title+" ===", *draw(blocks), ""]
    body.append("scriptevent ai_minecraft_builds:galleon register")
    count = 5+sum(bool(s) and not s.startswith("#") for s in body)
    bounds = [(min(axis), max(axis)) for axis in zip(*expected)]
    changes = {p for p in set(shell) | {shift(q, 1) for q in shell}
               if shell.get(p) != shell.get(shift(p, -1))}
    print(len(expected), "blocks,", count, "commands,", bounds, len(changes), "shell edits/step")
    assert count <= 10000 and bounds == [(-12, 12), (3, 40), (-32, 32)]
    assert (0, 3, 0) in expected and add(FLOOR, OFFSET) == (0, 14, 27)
    header = [
        "# FANTASY SKY GALLEON - Minecraft Bedrock Edition 1.21.50+",
        f"# Run /function {NAME} once in a clear Overworld. Back up or use a disposable world.",
        "# Stand on level ground under the midpoint. Face a cardinal direction and look horizontally.",
        "# Ship 25 wide x 65 long x 38 high. Center of keel ^0 ^3 ^0. Feet Y -60 to 278.",
        "# Reserve ^-13 ^2 ^-32 through ^13 ^41 ^32. In Creative, fly to the bow from either side.",
        "# Stand on the front honey at ^0 ^14 ^28 with the raised honey behind you. Use it empty-handed to cruise, park or resume. You may slip off.",
        "# The rear piston pushes once every six game ticks in steady flight. No front piston.",
        "# Flight permanently erases a 27 wide x 40 high tunnel up to ten blocks beyond the nose.",
        f"# {len(expected)} moving blocks. {count} commands. Generated by tools/generate_galleon.py.",
        "",
    ]
    lines = transform_public_lines(header+body)
    audit_commands(lines, expected, "galleon")
    data = ["// Generated by tools/generate_galleon.py. Coordinates relative to the centered builder.",
            "// Shell runs use [left, up, first forward, last forward], inclusive.",
            f"export const backstop = {list(add(BACKSTOP, OFFSET))};",
            f"export const deckLength = {DECK_LENGTH};",
            f"export const floor = {list(add(FLOOR, OFFSET))};"]
    cells = {add(p, OFFSET): m for p, m in shell.items()}
    data.append("export const shell = {")
    for material in sorted(set(cells.values())):
        points = list(runs(p for p, m in cells.items() if m == material))
        data.append("    "+material+": [")
        for i in range(0, len(points), 6):
            data.append("        "+json.dumps(points[i:i+6])[1:-1]+",")
        data.append("    ],")
    data.append("};")
    return {ROOT/f"src/functions/{NAME}.mcfunction": lines, ROOT/"src/scripts/galleon_parts.js": data}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, lines in generate().items():
        old = path.read_bytes() if path.exists() else b""
        ending = line_ending(old, path) if old else b"\n"
        assert all(s == s.rstrip() for s in lines) and lines[-1]
        new = ending.join(s.encode() for s in lines)+ending
        if args.check:
            assert old == new, path
        elif old != new:
            path.write_bytes(new)
