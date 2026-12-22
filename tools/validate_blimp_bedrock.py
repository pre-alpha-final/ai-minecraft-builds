"""Headless blimp test. Use --server PATH/bedrock_server.exe --flat-world PATH.

The test reads only the server distribution and Classic Flat level.dat. The
disposable world, console logs and instrumented behavior pack stay in TEMP.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "26_steampunk_blimp"


class Server:
    def __init__(self, path):
        self.path = path
        self.lines = []
        self.proc = subprocess.Popen(
            [str(path/"bedrock_server.exe")], cwd=path, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW)
        self.thread = threading.Thread(target=self.read, daemon=True)
        self.thread.start()

    def read(self):
        for line in self.proc.stdout:
            self.lines.append(line)
            if any(k in line for k in ("Version:", "BLIMP", "ERROR", "failed to parse")):
                print(line.strip(), flush=True)

    def send(self, command):
        self.proc.stdin.write(command+"\n")
        self.proc.stdin.flush()

    def wait(self, message, timeout=110):
        end = time.monotonic() + timeout
        while time.monotonic() < end and self.proc.poll() is None:
            if any("ERROR" in s or "failed to parse" in s for s in self.lines):
                break
            if any(message in s for s in self.lines):
                return
            time.sleep(.025)
        raise RuntimeError(message + "\n" + "".join(self.lines[-20:]))

    def stop(self):
        if self.proc.poll() is None:
            self.send("stop")
            try:
                self.proc.wait(timeout=25)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.thread.join(timeout=3)
        with (self.path/"validation.log").open("a", encoding="utf-8") as log:
            log.writelines(self.lines)


def install(args, name=NAME, controller="blimp"):
    runtime = Path(tempfile.mkdtemp(prefix="blimp-bedrock-"))
    print("Disposable server:", runtime, flush=True)
    source = args.server.resolve()
    try:
        os.link(source, runtime/source.name)
    except OSError:
        shutil.copyfile(source, runtime/source.name)
    for folder in ("config", "data", "definitions", "behavior_packs", "resource_packs"):
        shutil.copytree(source.parent/folder, runtime/folder)
    world = runtime/"worlds/blimp"
    world.mkdir(parents=True)
    shutil.copyfile(args.flat_world/"level.dat", world/"level.dat")
    pack = world/"behavior_packs/blimp"
    with zipfile.ZipFile(ROOT/f"packs/{name}.mcpack") as archive:
        archive.extractall(pack)
        header = json.loads(archive.read("manifest.json").decode("utf-8-sig"))["header"]
        hashes = {p: hashlib.sha256(archive.read(p)).hexdigest() for p in archive.namelist()}
    (world/"world_behavior_packs.json").write_text(json.dumps([dict(pack_id=header["uuid"], version=header["version"])]))
    (world/"world_resource_packs.json").write_text("[]")
    for filename in ("allowlist", "permissions"):
        (runtime/f"{filename}.json").write_text("[]")
    (runtime/"server.properties").write_text(
        "server-name=Blimp test\ngamemode=creative\nallow-cheats=true\nonline-mode=true\nallow-list=true\n"
        "transport=nethernet\nserver-port=49762\nserver-portv6=49763\nmax-players=1\nview-distance=12\n"
        "tick-distance=4\nlevel-name=blimp\ncontent-log-file-enabled=true\ncontent-log-console-output-enabled=true\n")
    with (pack/f"scripts/{controller}.js").open("a", encoding="utf-8", newline="\n") as script:
        script.write("\n"+(ROOT/f"tools/{controller}_audit.js").read_text())
    return runtime, header["version"], hashes


def run(args):
    path, version, hashes = install(args)
    server = Server(path)
    headings = [(0, 0, 1), (90, -1, 0), (180, 0, -1), (-90, 1, 0)]
    try:
        server.wait("Server started.")
        for i, (yaw, dx, dz) in enumerate(headings):
            x, z = 8192+256*i, 8192
            server.send(f"tickingarea add {x-16+min(dx*105,0)} -60 {z-16+min(dz*105,0)} {x+16+max(dx*105,0)} -60 {z+16+max(dz*105,0)} btest{i} true")
        time.sleep(2)
        for i, (yaw, dx, dz) in enumerate(headings):
            x, z = 8192+256*i, 8192
            server.send(f"testforblock {x} -61 {z} minecraft:grass_block")
            server.send(f'summon armor_stand "driver{i}" {x+.5} -60 {z+.5}')
            prefix = f"execute as @e[name=driver{i}] at @s run "
            server.send(prefix + f"tp @s ~ ~ ~ {yaw} 0")
            server.send(prefix + f"function {NAME}")
            server.send(f'summon armor_stand "passenger{i}" {x+.5+dz+20*dx} -55 {z+.5-dx+20*dz}')
        time.sleep(1)
        for i in range(4):
            server.send(f"scriptevent test:blimp flight {i}")
            time.sleep(.35)
        for i in range(4):
            server.wait(f"BLIMP PASS {i}")
        server.wait("BLIMP LATE SAMPLE")
        server.send("scriptevent test:blimp jam 1")
        server.wait("BLIMP JAM LOCKED")
        server.send("scriptevent test:blimp interrupt 0")
        server.wait("BLIMP INTERRUPT gap")
    finally:
        server.stop()
    first = server.lines
    server = Server(path)
    try:
        server.wait("Server started.")
        time.sleep(3)
        server.send("scriptevent test:blimp recover 0")
        server.wait("BLIMP RECOVERED")
    finally:
        server.stop()
    report = dict(
        engine=next(s.split("Version: ")[1].strip() for s in first if "Version: " in s),
        version=version, production_sha256=hashes,
        harness="Disposable Classic Flat, feet Y -60. Test-only ticking areas, separate armor stands for "
                "executor and passenger. Appended blimp_audit.js simulates first, duplicate and held interactions, "
                "a transient location miss and a three-tick rider update delay on the south flight. "
                "No client input or live player tested.",
        flights="Blocked fin, manual launch, park after 3 blocks, resume for 47 more. Each inspection "
                "checks every moving block, pistons, sockets, side guards, backrest and passenger position.",
        placement="Verified the former stair and landing footprint was empty before launch.",
        tunnel="A 20 x 29 x 16 obsidian wall per heading. Checked initial five slices, untouched sixth "
               "slice, exterior markers, parking, full passages, blocked fin, reload, missing trim and pilot exit.",
        results=[json.loads(line.split("BLIMP PARK ")[1]) for line in first if "BLIMP PARK " in line],
        columns=["forward x", "forward z", "blocks traveled", "passenger position"],
        fault="A deliberately unpowered engine during push inhibited the pull, including on retry.",
        reload_phase=next(s.split("BLIMP RELOAD ")[1].strip() for s in server.lines if "BLIMP RELOAD " in s),
        recovery="Restarted server before the pull finished. Required a fresh press. Tested missing trim "
                 "and a passenger leaving mid-step after repair.")
    out = ROOT/"docs/blimp/bedrock_runtime_check.json"
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        assert b"\r" not in out.read_bytes()
    out.write_text(json.dumps(report, indent=2)+"\n", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", required=True, type=Path)
    parser.add_argument("--flat-world", required=True, type=Path)
    run(parser.parse_args())
