"""Generate the blimp's public blueprint and controller lookup from one block map."""
from itertools import product
from pathlib import Path
import argparse
import json
import re

from cardinal_snap import REANCHOR_PREFIX, SNAP_COMMANDS, transform_public_lines, validate_public_lines

ROOT = Path(__file__).resolve().parents[1]
NAME = "26_steampunk_blimp"
HONEY, SLIME = "honey_block", "slime"
PUSH, PULL = "piston", "sticky_piston"
COPPER, BRASS = "waxed_cut_copper", "gold_block"
DARK, WOOD = "dark_oak_planks", "spruce_planks"
CANVAS, TRIM = "smooth_sandstone", "waxed_oxidized_cut_copper"
LIGHT = "sea_lantern"
HEADINGS = [(-1, 1, 2, 3), (89, 91, 5, 4), (179, 180, 3, 2),
            (-180, -179, 3, 2), (-91, -89, 4, 5)]


class Engine:
    """Local U runs between the pistons, V out to the skin, Z along the flight path."""

    def __init__(self, x, y, z, u=(1, 0), v=(0, 1)):
        self.origin, self.u, self.v = (x, y, z), u, v
        self.parts = [{}, {}]
        self.add(0, 0, 0, 0, PUSH)
        self.add(0, 1, 0, 0, HONEY)
        self.add(1, 0, 0, 1, SLIME)
        self.add(1, 1, 0, 1, PULL)

    def add(self, half, u, v, z, material):
        x0, y0, z0 = self.origin
        p = x0 + u*self.u[0] + v*self.v[0], y0 + u*self.u[1] + v*self.v[1], z0 + z
        assert p not in self.parts[half], p
        self.parts[half][p] = material


def radial(turn, offset, radius, z):
    # Rotate round the half-block center of the envelope (0.5, 18.5).
    x, y = offset, radius
    u, v = (1, 0), (0, 1)
    for _ in range(turn):
        x, y = y, 1-x
        u, v = (u[1], -u[0]), (v[1], -v[0])
    return Engine(x, 18+y, z, u, v)


def panel(turn, offset, radius, z):
    engine = radial(turn, offset, radius, z)
    for half, adhesive in enumerate((HONEY, SLIME)):
        edge = 2 if half else -1
        for u, w in product((0, 1), (half, edge)):
            engine.add(half, u, 1, w, adhesive)
            fabric = CANVAS
            if w == edge and ((z == 13 and not half) or (z == 30 and half)):
                fabric = COPPER
            elif w == edge and z == 36 and half:
                fabric = BRASS
            elif offset == 0 and turn % 2 and z in (19, 24):
                fabric = TRIM if w == edge else LIGHT
            engine.add(half, u, 2, w, fabric)
        if (z, half) in ((13, 1), (19, 0), (24, 1), (30, 0), (30, 1), (36, 0)) and radius > 2:
            for u in (0, 1):
                engine.add(half, u, 1, 3 if half else -2, COPPER)
        else:
            for u in (-1, 2):
                engine.add(half, u, 1, edge, COPPER if z != 36 else TRIM)
    return engine


def vane(turn):
    engine = radial(turn, 0, 2, 7)
    for half, adhesive in enumerate((HONEY, SLIME)):
        u = 1-half
        for v in range(1, 5):
            engine.add(half, u, v, half, adhesive)
            engine.add(half, u, v, 2 if half else -1, TRIM if half else COPPER)
        engine.add(half, u, 5, half, BRASS)
        engine.add(half, 2 if u else -1, 3, half, DARK)
    return engine


def hub(z):
    engine = Engine(0, 18, z)
    for half, adhesive in enumerate((HONEY, SLIME)):
        engine.add(half, 1-half, 0, 2 if half else -1, adhesive)
        engine.add(half, 1-half, 0, 3 if half else -2, LIGHT)
    return engine


def pilot():
    # Keep 23's floor and both guards on the honey side. Begin with the gap closed.
    engine = Engine(0, 3, 20)
    engine.add(0, 1, 0, -1, HONEY)
    for z in (-1, 0, 1):
        engine.add(0, 2, 1, z, HONEY)
        engine.add(0, 1, 1, z, COPPER if z == 0 else HONEY)
        if z:
            engine.add(0, 1, 2, z, COPPER if z > 0 else DARK)
    engine.add(0, 2, 2, 0, DARK)  # port guard, twelfth block on this pull
    for z in (1, 2, 3):
        if z > 1:
            engine.add(1, 0, 0, z, SLIME)
        engine.add(1, 0, -1, z, DARK)
        engine.add(1, 0, 1, z, WOOD if z < 3 else LIGHT)
    engine.add(1, 1, 0, 3, BRASS)
    return engine


def guard():
    # Ride the same pull as the floor. The extra pair keeps the pilot's rear
    # piston within budget and lets the backrest push at torso height too.
    engine = Engine(-2, 6, 20)
    engine.add(0, 2, -1, 0, DARK)
    engine.add(0, 2, 0, 0, HONEY)
    engine.add(0, 2, 0, -1, HONEY)
    engine.add(0, 3, 0, -1, DARK)
    return engine


def spar(side, z):
    # The outer columns carry the suspension ropes and wooden gunwales.
    engine = Engine(5 if side > 0 else -4, 5, z, (-side, 0))
    for half, adhesive in enumerate((HONEY, SLIME)):
        u = 1-half
        for v in range(-1, 4):
            if v:
                engine.add(half, u, v, half, adhesive)
            engine.add(half, u, v, 2 if half else -1, (DARK, WOOD, COPPER, DARK, BRASS)[v+1])
    return engine


def keel(x):
    engine = Engine(x, 2, 20)
    for half, adhesive in enumerate((HONEY, SLIME)):
        u = 1-half
        for i in range(3):
            z = 1+i if half else -i
            if i:
                engine.add(half, u, 0, z, adhesive)
            if i == 0:
                engine.add(half, u, 1, z, WOOD)
            engine.add(half, u, -1, z, DARK)
        engine.add(half, u, 0, 4 if half else -3, LIGHT)
    return engine


def sections():
    yield "Tail vanes", [vane(i) for i in range(4)]
    for z in (13, 19, 24, 30, 36):
        if z == 36:
            ribs = [(0, 3)]
        elif z in (13, 30):
            ribs = [(-2, 5), (2, 5)]
        else:
            ribs = [(-3, 6), (0, 7), (3, 6)]
        engines = [panel(i, x, y, z) for i in range(4) for x, y in ribs]
        if z == 36:
            engines.append(hub(z))
        yield f"Balloon ring at {z}", engines
    yield "Inner gas cells", [panel(i, 0, 2, z) for z in (13, 19, 25, 30) for i in range(4)]
    yield "Suspension", [spar(side, z) for side in (-1, 1) for z in (18, 24)]
    yield "Keel", [keel(-3), keel(3)]
    yield "Gondola and copper helm", [pilot(), guard()]


def shifted(p, dz):
    return p[0], p[1], p[2]+dz


def validate(engines, stairs):
    for offsets in ((0, 0), (0, 1), (1, 1)):
        cells = {}
        for index, engine in enumerate(engines):
            for half, blocks in enumerate(engine.parts):
                assert len(blocks) <= 12
                for pos, material in blocks.items():
                    p = shifted(pos, offsets[half])
                    assert p not in cells and p not in stairs, (p, index, cells.get(p))
                    cells[p] = index, half, material
        # Both side walls and the two-block backrest must travel with the
        # floor even while the bow is a block ahead of the rear assemblies.
        cockpit = {(1, 4, 20): COPPER, (1, 5, 21): COPPER, (0, 5, 20): DARK,
                   (2, 5, 20): DARK, (1, 5, 19): DARK, (1, 6, 19): DARK}
        for p, expected in cockpit.items():
            assert cells[shifted(p, offsets[0])][1:] == (0, expected)
        assert all((1, y, 20+offsets[0]) not in cells for y in range(5, 9))
        if offsets == (0, 0):
            for z in range(11, 20):
                foot = min(z-10, 7)
                assert all((1, y, z) not in cells for y in range(foot, foot+3))

        for (x, y, z), (index, half, material) in cells.items():
            if material in (PUSH, PULL):
                assert (x, y, z + (1 if half else -1)) not in cells
            if material not in (HONEY, SLIME):
                continue
            for neighbor in ((x+1,y,z), (x-1,y,z), (x,y+1,z), (x,y-1,z), (x,y,z-1), (x,y,z+1)):
                assert neighbor not in stairs
                if neighbor in cells:
                    other, _, block = cells[neighbor]
                    if index != other:
                        assert {material, block} == {HONEY, SLIME}, (offsets, (x,y,z), neighbor, index, other, block)


def coords(p):
    return " ".join(f"^{a}" for a in p)


def draw(blocks):
    pending = dict(blocks)
    while pending:
        p = min(pending)
        m = pending.pop(p)
        if m in (PUSH, PULL):
            for low, high, push, pull in HEADINGS:
                direction = push if m == PUSH else pull
                yield (f'execute if entity @s[rym={low},ry={high}] run setblock {coords(p)} '
                       f'minecraft:{m}["facing_direction"={direction}]')
            continue
        def run(axis):
            q = list(p)
            while True:
                q[axis] += 1
                if pending.get(tuple(q)) != m:
                    return
                yield tuple(q)
        line = max((list(run(a)) for a in range(3)), key=len)
        if line:
            for q in line:
                del pending[q]
            yield f"fill {coords(p)} {coords(line[-1])} minecraft:{m}"
        else:
            yield f"setblock {coords(p)} minecraft:{m}"


def audit_commands(lines, expected):
    """Expand the actual function for both north yaw values and all other headings."""
    validate_public_lines(lines)
    commands = [s for s in lines if s and not s.startswith("#")]
    assert commands[:5] == list(SNAP_COMMANDS)
    assert commands[-1] == REANCHOR_PREFIX + "scriptevent ai_minecraft_builds:blimp register"
    for low, high, push, pull in HEADINGS:
        chosen = f"execute if entity @s[rym={low},ry={high}] run "
        blocks = {}
        for command in commands[5:-1]:
            body = command.removeprefix(REANCHOR_PREFIX)
            if body.startswith("execute "):
                assert re.fullmatch(r'execute if entity @s\[rym=-?\d+,ry=-?\d+\] run setblock .*', body)
                if not body.startswith(chosen):
                    continue
                body = body.removeprefix(chosen)
            verb, *positions, name = body.split()
            assert (verb, len(positions)) in (("fill", 6), ("setblock", 3))
            assert all(re.fullmatch(r"\^-?\d+", p) for p in positions)
            points = [int(p[1:]) for p in positions]
            x, y, z = [range(i, j+1) for i, j in zip(points[:3], points[-3:])]
            assert 0 < len(x)*len(y)*len(z) <= 32768
            for point in product(x, y, z):
                assert point not in blocks
                m = expected[point]
                state = f'["facing_direction"={push if m == PUSH else pull}]' if m in (PUSH, PULL) else ""
                assert name == f"minecraft:{m}{state}"
                blocks[point] = m
        assert blocks == expected


def generate():
    groups = list(sections())
    engines = [e for _, group in groups for e in group]
    stairs = {(1, y, 11+i): WOOD for i in range(7) for y in range(i+1)}
    stairs[1, 6, 18] = WOOD  # overhang clears the flight deck adhesive below
    validate(engines, stairs)
    parts = [{p: m for e in engines for p, m in e.parts[h].items()} for h in (0, 1)]
    n = sum(map(len, parts))
    bounds = [(min(axis), max(axis)) for axis in zip(*parts[0], *parts[1])]
    print(len(engines), "engines,", n, "moving blocks,", bounds)
    body = ["# === Stationary boarding stair ===", *draw(stairs)]
    for title, group in groups:
        body.extend(["", f"# === {title} ==="])
        body.extend(draw({p: m for e in group for part in e.parts for p, m in part.items()}))
    body.extend(["", "# === Register the docked blimp ===", "scriptevent ai_minecraft_builds:blimp register"])
    total = sum(bool(line) and not line.startswith("#") for line in body) + 5
    assert total < 10000 and bounds == [(-8, 9), (1, 27), (6, 39)]
    header = [
        "# STEAMPUNK BLIMP - Minecraft Bedrock Edition 1.21.50+",
        f"# Run /function {NAME} once in an empty Overworld site. Back up or use a disposable world.",
        "# Stand on level ground behind the tail, face a cardinal direction and look horizontally.",
        "# Moving ship 18 wide x 34 long x 27 high: ^-8 ^1 ^6 to ^9 ^27 ^39. Feet Y -60 to 291.",
        "# Keep ^-9 ^0 ^5 to ^10 ^28 ^41 and the route ahead clear. Placement overwrites blocks.",
        "# Walk up the stairs and over the backrest. Drop onto the copper floor at ^1 ^4 ^20.",
        "# Use the front copper guard to start, stop or resume. Pistons carry the rider straight ahead.",
        f"# {n} moving blocks + {len(stairs)} stair blocks. {total} commands. Generated by tools/generate_blimp.py.",
        "",
    ]
    lines = transform_public_lines(header + body)
    audit_commands(lines, {**stairs, **parts[0], **parts[1]})
    print(total, "commands")
    data = ["// Generated by tools/generate_blimp.py. Local coordinates at rest, grouped by material."]
    for name, blocks in zip(("rear", "front"), parts):
        data.append(f"export const {name} = {{")
        for material in sorted(set(blocks.values())):
            positions = sorted(p for p, m in blocks.items() if m == material)
            data.append(f"    {material}: [")
            for i in range(0, len(positions), 8):
                data.append("        "+json.dumps(positions[i:i+8])[1:-1]+",")
            data.append("    ],")
        data.append("};")
    return {ROOT/f"src/functions/{NAME}.mcfunction": lines, ROOT/"src/scripts/blimp_parts.js": data}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, lines in generate().items():
        old = path.read_bytes() if path.exists() else b""
        ending = b"\r\n" if b"\r\n" in old else b"\n"
        assert old.count(b"\r\n") in (0, old.count(b"\n"))
        output = ending.join(line.encode() for line in lines) + ending
        if args.check:
            assert old == output, path
        elif old != output:
            path.write_bytes(output)
