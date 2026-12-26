#!/usr/bin/env python3
"""Headless checks in a NEW disposable copy of a supplied Classic Flat world.

Usage: python tools/validate_king_bedrock.py --server PATH/bedrock_server.exe
       --flat-world PATH/TO/CLASSIC_FLAT_WORLD

The source server and world are read only. An isolated server copy, new world using only the supplied level.dat,
and test-only entity entry point are kept under the system temporary directory.
The production loader, timers, callbacks and structures are otherwise retained.
No interactive client or real-player behavior is established by this test.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OBJECTIVE = 'mk30_install'
ENTRY = '_king_test_entity'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--server',type=Path,required=True)
    parser.add_argument('--flat-world',type=Path,required=True)
    args = parser.parse_args()
    # Two independent worlds let the real-time performance run in parallel
    # with placement and interrupted-show coverage on the other headings.
    if args.quick:
        exercise(args, True)
        return
    with ThreadPoolExecutor(max_workers=2) as pool:
        south, rest = pool.map(lambda flag: exercise(args, flag), [True, False])
    assert south['production_sha256']==rest['production_sha256']
    south['installations'].extend(rest['installations'])
    out = ROOT/'docs/mountain_king_scripted/bedrock_runtime_check.json'
    if out.exists():
        assert b'\r' not in out.read_bytes()
    out.write_text(json.dumps(south,indent=2)+'\n',newline='\n')


def exercise(args, south):
    source = args.server.resolve().parent
    runtime = Path(tempfile.mkdtemp(prefix='king-bedrock-'))
    print('Disposable server:',runtime,flush=True)
    os.link(args.server.resolve(),runtime/'bedrock_server.exe')
    for name in ('definitions','data','resource_packs','behavior_packs','config'):
        if (source/name).exists():shutil.copytree(source/name,runtime/name)
    world = runtime/'worlds/king_validation'
    world.mkdir(parents=True)
    shutil.copyfile(args.flat_world/'level.dat',world/'level.dat')
    pack = world/'behavior_packs/king'
    with zipfile.ZipFile(ROOT/'packs/30_mountain_king_scripted.mcpack') as archive:
        archive.extractall(pack)
        manifest = json.loads(archive.read('manifest.json'))
        hashes = {p:hashlib.sha256(archive.read(p)).hexdigest() for p in archive.namelist()}
    (world/'world_behavior_packs.json').write_text(json.dumps([dict(pack_id=manifest['header']['uuid'],version=manifest['header']['version'])]))
    (world/'world_resource_packs.json').write_text('[]')
    properties = ('server-name=King validation\ngamemode=creative\nallow-cheats=true\nonline-mode=false\n'
                  'transport=nethernet\nserver-port=49736\nserver-portv6=49737\nmax-players=1\nview-distance=12\ntick-distance=4\n'
                  'level-name=king_validation\ncontent-log-file-enabled=true\ncontent-log-console-output-enabled=true\n')
    if not south:
        properties = properties.replace('49736','49738').replace('49737','49739')
    (runtime/'server.properties').write_text(properties)
    (runtime/'allowlist.json').write_text('[]')
    (runtime/'permissions.json').write_text('[]')
    functions = pack/'functions'
    public = (functions/'30_mountain_king_scripted.mcfunction').read_text()
    # The only harness change to the entry point is replacing the player type
    # by armor_stand in both its dimension query and executor guard.
    (functions/f'{ENTRY}.mcfunction').write_text(public.replace('type=minecraft:player','type=minecraft:armor_stand'),newline='\n')

    with (pack/'scripts/king.js').open('a',encoding='utf-8',newline='\n') as f:
        f.write((ROOT/'tools/king_audit.js').read_text())
    from king_loading import CLEANUP
    proc = subprocess.Popen([str(runtime/'bedrock_server.exe')],cwd=runtime,stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',
                            errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
    lines = []
    lock = threading.Condition()

    def reader():
        for line in proc.stdout:
            with lock:lines.append(line);lock.notify_all()
            if any(x in line for x in ('Version:','Server started.','ERROR','failed to parse','Scripting','AUDIT')):print(line,end='',flush=True)

    thread = threading.Thread(target=reader,daemon=True)
    thread.start()

    def wait(pattern,start=0,timeout=30):
        deadline=time.monotonic()+timeout
        with lock:
            while time.monotonic()<deadline:
                output=''.join(lines[start:]);match=re.search(pattern,output)
                if match:return match,output
                if proc.poll() is not None:raise RuntimeError('Server exited: '+output)
                lock.wait(min(.2,max(0,deadline-time.monotonic())))
        raise TimeoutError((pattern,''.join(lines[start:])))

    def command(text,pattern=r'.+',timeout=30):
        with lock:start=len(lines)
        proc.stdin.write(text+'\n');proc.stdin.flush()
        return wait(pattern,start,timeout)

    def score(key):
        match,_=command('scoreboard players list '+key,rf'(?:{OBJECTIVE}: (-?\d+)|has no scores recorded)',timeout=120)
        return int(match.group(1)) if match.group(1) is not None else None

    def call(name,entity=False):
        prefix='execute as @e[name=mk30_test_driver] at @s run ' if entity else ''
        command(prefix+'function '+name,'Successfully executed')

    def until(predicate,timeout=50):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if predicate():return
            time.sleep(.2)
        raise TimeoutError('Installer state did not arrive')

    def clear_evidence():
        _,areas=command('tickingarea list all-dimensions',r'(?:ticking areas in use|No ticking areas exist|No ticking areas have been added)')
        assert 'mk30_' not in areas,areas
        _,marker=command('testfor @e[tag=mk30_origin]',r'(?:No targets matched selector|Found .+)')
        assert 'No targets matched selector' in marker,marker
        assert score('mk30_phase')==0
        return dict(areas_removed=True,marker_removed_with_origin_loaded=True,inactive=True)

    results = []
    try:
        wait('Server started.',timeout=75)
        assert not any('failed to parse' in line for line in lines)
        command(f'scoreboard objectives add {OBJECTIVE} dummy')
        for index,yaw in enumerate((0,90,180,-90)):
            if (index==0) != south: continue
            x,z = 4096+900*index+index*3,4096+index*3
            command(f'tickingarea add circle {x} -60 {z} 2 driver_area true','Added ticking area')
            time.sleep(1)
            command('kill @e[name=mk30_test_driver]')
            command(f'summon minecraft:armor_stand "mk30_test_driver" {x+.5} -60 {z+.5}','successfully summoned')
            command(f'execute as @e[name=mk30_test_driver] at @s run tp @s ~ ~ ~ {yaw} 0','Teleported')
            if index==0:
                command('scoreboard players set mk30_phase mk30_install 3')
                command('scoreboard players set mk30_revision mk30_install 0')
                for area in ('mk30_origin','mk30_plot_1','mk30_plot_2'):
                    command(f'tickingarea add circle {x} -60 {z} 1 {area} true','Added ticking area')
            _,ground=command(f'testforblock {x} -61 {z} minecraft:grass_block')
            assert 'ERROR' not in ground,ground
            call(ENTRY,True)
            generation = score('mk30_generation')
            call(ENTRY,True)
            assert score('mk30_generation')==generation
            command('execute as @e[name=mk30_test_driver] at @s run tp @s ~5 ~ ~5 -45 0','Teleported')
            until(lambda:score('mk30_phase')==0,timeout=170)
            verified = score('mk30_verified')
            print('Install',yaw,generation,verified,score('mk30_registered'),flush=True)
            assert verified==60 and score('mk30_registered')==1
            cleanup = clear_evidence()
            dx,dz = [(0,1),(-1,0),(0,-1),(1,0)][index]
            command(f'tickingarea add circle {x+121*dx} 0 {z+121*dz} 1 viewer true','Added ticking area')
            time.sleep(2)
            with lock:start=len(lines)
            command('scriptevent test:mk30 start','has been sent')
            _,output = wait('FINISHED done true',start,timeout=195 if not index else 45)
            records = [json.loads(v) for v in re.findall(r'AUDIT (\{.*\})',output)]
            assert records[0]['lit']==0 and records[-1]['lit']==2103, records
            if index==0:
                assert records[-3]['king']==0 and records[-2]['king']==599
            clear_evidence()
            command('tickingarea remove viewer','Removed ticking area')
            results.append(dict(yaw=yaw,feet_y=-60,samples=verified,busy_reentry=True,
                                driver_moved_and_turned=True,**cleanup,observations=records))
            command('tickingarea remove driver_area','Removed ticking area')
        if not south:
            # Occupy enough slots to keep the last plot area from loading. Invoke
            # the same watchdog early to avoid a 180-second wait for each failure.
            command('tickingarea add circle 9000 -60 4096 1 driver_area true','Added ticking area')
            time.sleep(1)
            command('kill @e[name=mk30_test_driver]')
            command('summon minecraft:armor_stand "mk30_test_driver" 9000.5 -60 4096.5','successfully summoned')
            for i in range(3):
                command(f'tickingarea add circle 9000 -60 4096 1 fixture_{i} true','Added ticking area')
            for reason in ('slots','missing','wrong_generation'):
                call(ENTRY,True)
                time.sleep(2)
                assert score('mk30_phase')==2 and score('mk30_ready')<8
                if reason=='missing':
                    command('kill @e[tag=mk30_origin]')
                elif reason=='wrong_generation':
                    command('scoreboard players add @e[tag=mk30_origin] mk30_install 1')
                call(CLEANUP)
                time.sleep(.5)
                clear_evidence()
        report = dict(engine=next(line.split('Version: ',1)[1].strip() for line in lines if 'Version:' in line),
            pack_version=manifest['header']['version'],production_sha256=hashes,
            harness='Two disposable Classic Flat worlds, tick distance 4, server view 12. Duplicate public entry accepts an armor stand. '
                    'Production callbacks, timing and assets. Test script toggles the lever and counts actual changed '
                    'blocks. Full show south. Other headings simulate a reload after tick one by reconstructing the '
                    'site from its saved property. Test origin and viewer loaded externally. No client audio or player.',
            stale_recovery=True,aborts='Early watchdog with insufficient slots, missing marker and wrong generation.',
            installations=results)
        return report
    finally:
        if proc.poll() is None:
            proc.stdin.write('stop\n');proc.stdin.flush()
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:proc.kill()
        thread.join(timeout=2)
        (runtime/'validation.log').write_text(''.join(lines),encoding='utf-8')


if __name__=='__main__':main()
