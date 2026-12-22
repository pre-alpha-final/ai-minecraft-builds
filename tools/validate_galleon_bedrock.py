"""Run against an isolated copy of BDS and a Classic Flat level.dat."""
import argparse
import json
from pathlib import Path
import time

from generate_galleon import NAME, ROOT
from validate_blimp_bedrock import Server, install


def run(args):
    path, version, hashes = install(args, NAME, "galleon")
    server = Server(path)
    distance = args.distance
    headings = [(0, 0, 1), (90, -1, 0), (180, 0, -1), (-90, 1, 0)]
    try:
        server.wait("Server started.")
        for i, (yaw, dx, dz) in enumerate(headings):
            x, z = 8192+512*i, 8192
            a, b = 40, distance + 48
            sx, sz = 16*abs(dz), 16*abs(dx)
            server.send(f"tickingarea add {x-sx-a*dx} -60 {z-sz-a*dz} "
                        f"{x+sx+b*dx} -60 {z+sz+b*dz} gt{i} true")
        time.sleep(3)
        for i, (yaw, dx, dz) in enumerate(headings):
            x, z = 8192+512*i, 8192
            server.send(f"testforblock {x} -61 {z} minecraft:grass_block")
            server.send(f'summon armor_stand "driver{i}" {x+.5} -60 {z+.5}')
            prefix = f"execute as @e[name=driver{i}] at @s run "
            server.send(prefix + f"tp @s ~ ~ ~ {yaw} 0")
            server.send(prefix + f"function {NAME}")
        time.sleep(1)
        for i in range(4):
            server.send(f"scriptevent test:galleon flight {i} {distance}")
            time.sleep(.31)
        for i in range(4):
            server.wait(f"BLIMP PASS {i}", timeout=distance*3+30)
        server.send(f"scriptevent test:galleon jam 1 {distance}")
        server.wait("BLIMP JAM LOCKED")
        server.send(f"scriptevent test:galleon interrupt 0 {distance}")
        server.wait("BLIMP PENDING")
    finally:
        server.stop()
    first = server.lines
    server = Server(path)
    try:
        server.wait("Server started.")
        time.sleep(3)
        server.send(f"scriptevent test:galleon recover 0 {distance}")
        server.wait("BLIMP RECOVERED", timeout=15)
    finally:
        server.stop()
    report = dict(
        engine=next(s.split("Version: ")[1].strip() for s in first if "Version: " in s),
        version=version, production_sha256=hashes,
        harness="Disposable Classic Flat, feet Y -60, tick distance 4, test ticking areas. "
                "Stationary armor stand for placement. Appended galleon_audit.js "
                "simulates pilot presence, helm events and two unavailable route probes per flight. "
                "No rider retention, camera or natural chunk loading tested.",
        tests="Missing nose and solid obstruction prevent launch. Place snow layers before launch, on resume and at every shell shift. Cross an obsidian wall, park after 3, resume. "
              "Check bow and keel offsets, front footplate, raised rear honey, boarding position and piston placement, full shell, cleared wake, ten-block cut depth and all four tunnel edges.",
        cruise="Measured between first and last rear pulses after resuming, excluding startup and parking.",
        timing=[json.loads(line.split("BLIMP RATE ")[1]) for line in first if "BLIMP RATE " in line],
        columns=["forward x", "forward z", "blocks traveled"],
        stops=[json.loads(line.split("BLIMP PARK ")[1]) for line in first if "BLIMP PARK " in line],
        jam="Removing power early inhibited further movement, including on retry.",
        recovery="Server stopped after a piston reset with half the shell edits applied. "
                 "Verified settle phase, fresh helm press, completion and parking on executor removal.")
    out = ROOT/"docs/galleon/bedrock_runtime_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        assert b"\r" not in out.read_bytes()
    out.write_text(json.dumps(report, indent=2)+"\n", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=Path)
    parser.add_argument("--flat-world", required=True, type=Path)
    parser.add_argument("--distance", type=int, default=128, choices=range(80, 401))
    run(parser.parse_args())
