#!/usr/bin/env python3
"""Headless checks in a NEW disposable copy of a supplied Classic Flat world.

Usage: python tools/validate_lantern_skies_bedrock.py --server PATH/bedrock_server.exe
       --flat-world PATH/TO/CLASSIC_FLAT_WORLD

The source server and world are read only. An isolated server copy, new world using only the supplied level.dat,
and test-only entity entry point are kept under the system temporary directory.
The production loader, timers, callbacks and structures are otherwise retained.
No interactive client or real-player behavior is established by this test.
"""

import argparse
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
OBJECTIVE = 'ls24_install'
ENTRY = '_lantern_skies_test_entity'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server',type=Path,required=True)
    parser.add_argument('--flat-world',type=Path,required=True)
    args = parser.parse_args()
    source = args.server.resolve().parent
    runtime = Path(tempfile.mkdtemp(prefix='lantern_skies-bedrock-'))
    print('Disposable server:',runtime,flush=True)
    os.link(args.server.resolve(),runtime/'bedrock_server.exe')
    for name in ('definitions','data','resource_packs','behavior_packs','config'):
        if (source/name).exists():shutil.copytree(source/name,runtime/name)
    world = runtime/'worlds/lantern_skies_validation'
    world.mkdir(parents=True)
    shutil.copyfile(args.flat_world/'level.dat',world/'level.dat')
    pack = world/'behavior_packs/lantern_skies'
    with zipfile.ZipFile(ROOT/'packs/24_theme_park_lantern_skies.mcpack') as archive:
        archive.extractall(pack)
        manifest = json.loads(archive.read('manifest.json'))
    (world/'world_behavior_packs.json').write_text(json.dumps([dict(pack_id=manifest['header']['uuid'],version=manifest['header']['version'])]))
    (world/'world_resource_packs.json').write_text('[]')
    properties = ('server-name=Lantern Skies validation\ngamemode=creative\nallow-cheats=true\nonline-mode=false\n'
                  'transport=nethernet\nserver-port=49220\nserver-portv6=49221\nmax-players=1\nview-distance=8\ntick-distance=4\n'
                  'level-name=lantern_skies_validation\ncontent-log-file-enabled=true\ncontent-log-console-output-enabled=true\n')
    (runtime/'server.properties').write_text(properties)
    (runtime/'allowlist.json').write_text('[]')
    (runtime/'permissions.json').write_text('[]')
    functions = pack/'functions'
    public = (functions/'24_theme_park_lantern_skies.mcfunction').read_text()
    # The only harness change to the entry point is replacing the player type
    # by armor_stand in both its dimension query and executor guard.
    (functions/f'{ENTRY}.mcfunction').write_text(public.replace('type=minecraft:player','type=minecraft:armor_stand'),newline='\n')

    from lantern_skies_geometry import Gardens, rail_state
    from lantern_skies_loading import DISPATCH
    tracks = list(reversed(Gardens().routes.values()))
    for turn in range(4):
        for stage,track in enumerate(tracks):
            world_track = track
            for _ in range(turn):
                world_track = [(-z,x,y) for x,z,y in world_track]
            checks = [f'scoreboard players set ls_track {OBJECTIVE} 0']
            for i,(x,z,y) in enumerate(track):
                rail,_ = rail_state(world_track,i)
                state = dict(rail.states)['rail_direction']
                checks.append(f'execute if block ^{x} ^{y+2} ^{z} {rail.name} ["rail_direction"={state}] '
                              f'run scoreboard players add ls_track {OBJECTIVE} 1')
            (functions/f'_audit_{turn}_{stage}.mcfunction').write_text('\n'.join(checks)+'\n',newline='\n')
    proc = subprocess.Popen([str(runtime/'bedrock_server.exe')],cwd=runtime,stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',
                            errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
    lines = []
    lock = threading.Condition()

    def reader():
        for line in proc.stdout:
            with lock:lines.append(line);lock.notify_all()
            if any(x in line for x in ('Version:','Server started.','ERROR','failed to parse')):print(line,end='',flush=True)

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
        match,_=command('scoreboard players list '+key,rf'(?:{OBJECTIVE}: (-?\d+)|has no scores recorded)')
        return int(match.group(1)) if match.group(1) is not None else None

    def call(name,entity=False):
        prefix='execute as @e[name=ls_test_driver] at @s run ' if entity else ''
        command(prefix+'function '+name,'Successfully executed')

    def until(predicate,timeout=50):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if predicate():return
            time.sleep(.2)
        raise TimeoutError('Installer state did not arrive')

    def clear_evidence():
        _,areas=command('tickingarea list all-dimensions',r'(?:ticking areas in use|No ticking areas exist|No ticking areas have been added)')
        assert 'ls24_' not in areas,areas
        _,marker=command('testfor @e[tag=ls24_origin]',r'(?:No targets matched selector|Found .+)')
        assert 'No targets matched selector' in marker,marker
        assert score('ls_active')==0
        return dict(areas_removed=True,marker_removed_with_origin_loaded=True,inactive=True)

    results=[]
    try:
        wait('Server started.',timeout=60)
        assert not any('failed to parse' in line for line in lines)
        command(f'scoreboard objectives add {OBJECTIVE} dummy')
        for index,yaw in enumerate((0,90,180,-90)):
            x,z=4096+1024*index,4096
            command(f'tickingarea add circle {x} -60 {z} 1 ls_test_origin true','Added ticking area')
            time.sleep(1)
            command('kill @e[name=ls_test_driver]')
            command(f'summon minecraft:armor_stand "ls_test_driver" {x+.5} -60 {z+.5}','successfully summoned')
            command(f'execute as @e[name=ls_test_driver] at @s run tp @s ~ ~ ~ {yaw} 0','Teleported')
            if index==0:
                command('scoreboard players set ls_active ls24_install 1')
                command('scoreboard players set ls_revision ls24_install 0')
                for area in ['ls24_origin']+[f'ls24_plot_{i}' for i in range(8)]:
                    command(f'tickingarea add circle {x} -60 {z} 1 {area} true','Added ticking area')
            _,ground = command(f'testforblock {x} -61 {z} minecraft:grass_block')
            assert 'ERROR' not in ground,ground
            call(ENTRY,True)
            time.sleep(.5)
            print('Start',yaw,score('ls_active'),score('ls_phase'),flush=True)
            until(lambda:score('ls_phase')==3,timeout=90)
            generation = score('ls_generation')
            call(ENTRY,True)
            assert score('ls_generation')==generation
            command('execute as @e[name=ls_test_driver] at @s run tp @s ~12 ~ ~12 -45 0','Teleported')
            command('tickingarea remove ls_test_origin','Removed ticking area')
            counts = []
            for stage,track in enumerate(tracks):
                until(lambda:score('ls_phase')==3+stage*3,timeout=110)
                assert score('ls_ready')==8
                if stage==1:
                    assert score('ls_verified')==40
                time.sleep(3)
                command(f'execute as @e[tag=ls24_origin] at @s rotated as @s run function _audit_{index}_{stage}',
                        'Successfully executed')
                counts.append(score('ls_track'))
                assert counts[-1]==len(track),(yaw,stage,counts)
                print(yaw,'stage',stage+1,'rail checks',counts[-1],len(track),flush=True)
            until(lambda:score('ls_active')==0,timeout=80)
            assert score('ls_action')==6 and score('ls_verified')==40
            command(f'tickingarea add circle {x} -60 {z} 1 ls_test_origin true','Added ticking area')
            time.sleep(.5)
            cleanup = clear_evidence()
            command('tickingarea remove ls_test_origin','Removed ticking area')
            results.append(dict(yaw=yaw,feet_y=-60,samples=[40,40],rail_matches=counts,
                                busy_reentry=True,driver_moved_and_turned=True,**cleanup))
            print('Cardinal installation passed',results[-1],flush=True)

        x,z = 10000,4096
        command(f'tickingarea add circle {x} -60 {z} 1 ls_test_origin true','Added ticking area')
        time.sleep(1)
        command('kill @e[name=ls_test_driver]')
        command(f'summon minecraft:armor_stand "ls_test_driver" {x+.5} -60 {z+.5}','successfully summoned')
        for mode in ('missing','generation','slots'):
            command(f'tickingarea add circle {x} -60 {z} 1 ls_test_extra true','Added ticking area')
            call(ENTRY,True)
            time.sleep(2)
            assert score('ls_phase')==2 and score('ls_ready')<8
            if mode=='missing':
                command('kill @e[tag=ls24_origin]')
            if mode=='generation':
                command('scoreboard players add @e[tag=ls24_origin] ls24_install 1')
            call(DISPATCH)
            assert score('ls_action')==0
            clear_evidence()
            command('tickingarea remove ls_test_extra','Removed ticking area')
        report = dict(engine=next(line.split('Version: ',1)[1].strip() for line in lines if 'Version:' in line),
            pack_version=manifest['header']['version'],
            pack_sha256=hashlib.sha256((ROOT/'packs/24_theme_park_lantern_skies.mcpack').read_bytes()).hexdigest(),
            functions={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in functions.glob('*theme_park*.mcfunction')},
            harness='Separate entry replaces player type with armor stand. Unchanged production timers, callbacks and assets. '
                    'Each stage checks one block per region. Additional rail audits test type and direction in route order.',
            expected_rails=list(map(len,tracks)),installations=results,stale_recovery=True,
            aborts='Called watchdog dispatcher early after partial readiness, also with absent and wrong-generation marker.',
            interactive_riding=False)
        (ROOT/'docs/lantern_skies/bedrock_runtime_check.json').write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    finally:
        if proc.poll() is None:
            proc.stdin.write('stop\n');proc.stdin.flush()
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:proc.kill()
        thread.join(timeout=2)
        (runtime/'validation.log').write_text(''.join(lines),encoding='utf-8')


if __name__=='__main__':main()
