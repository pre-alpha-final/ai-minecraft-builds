#!/usr/bin/env python3
"""Headless checks in a NEW disposable copy of a supplied Classic Flat world.

Usage: python tools/validate_inferno_bedrock.py --server PATH/bedrock_server.exe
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
OBJECTIVE = 'ic27_install'
ENTRY = '_inferno_test_entity'


def start(runtime):
    proc = subprocess.Popen([str(runtime/'bedrock_server.exe')],cwd=runtime,stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',
                            errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
    lines = []
    lock = threading.Condition()

    def reader():
        for line in proc.stdout:
            with lock:lines.append(line);lock.notify_all()
            if 'Version:' in line or 'failed to parse' in line:
                print(line,end='',flush=True)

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

    return proc,lines,wait,command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server',type=Path,required=True)
    parser.add_argument('--flat-world',type=Path,required=True)
    args = parser.parse_args()
    source = args.server.resolve().parent
    runtime = Path(tempfile.mkdtemp(prefix='inferno-bedrock-'))
    print('Disposable server:',runtime,flush=True)
    shutil.copyfile(args.server.resolve(),runtime/'bedrock_server.exe')
    for name in ('definitions','data','resource_packs','behavior_packs','config'):
        if (source/name).exists():shutil.copytree(source/name,runtime/name)
    world = runtime/'worlds/inferno_validation'
    world.mkdir(parents=True)
    shutil.copyfile(args.flat_world/'level.dat',world/'level.dat')
    pack = world/'behavior_packs/inferno'
    with zipfile.ZipFile(ROOT/'packs/27_inferno_crossing.mcpack') as archive:
        archive.extractall(pack)
        manifest = json.loads(archive.read('manifest.json'))
        hashes = {p:hashlib.sha256(archive.read(p)).hexdigest() for p in archive.namelist()}
    (world/'world_behavior_packs.json').write_text(json.dumps([dict(pack_id=manifest['header']['uuid'],version=manifest['header']['version'])]))
    (world/'world_resource_packs.json').write_text('[]')
    properties = ('server-name=Inferno validation\ngamemode=creative\nallow-cheats=true\nonline-mode=false\n'
                  'transport=nethernet\nserver-port=49626\nserver-portv6=49627\nmax-players=1\nview-distance=12\ntick-distance=4\n'
                  'level-name=inferno_validation\ncontent-log-file-enabled=true\ncontent-log-console-output-enabled=true\n')
    (runtime/'server.properties').write_text(properties)
    (runtime/'allowlist.json').write_text('[]')
    (runtime/'permissions.json').write_text('[]')
    functions = pack/'functions'
    public = (functions/'27_inferno_crossing.mcfunction').read_text()
    # The only harness change to the entry point is replacing the player type
    # by armor_stand in both its dimension query and executor guard.
    (functions/f'{ENTRY}.mcfunction').write_text(public.replace('type=minecraft:player','type=minecraft:armor_stand'),newline='\n')

    proc,lines,wait,command = start(runtime)

    def score(key):
        match,_=command('scoreboard players list '+key,rf'(?:{OBJECTIVE}: (-?\d+)|has no scores recorded)')
        return int(match.group(1)) if match.group(1) is not None else None

    def call(name,entity=False):
        prefix='execute as @e[name=ic27_test_driver] at @s run ' if entity else ''
        command(prefix+'function '+name,'Successfully executed')

    def until(predicate,timeout=50):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if predicate():return
            time.sleep(.2)
        raise TimeoutError('Installer state did not arrive')

    def clear_evidence():
        _,areas=command('tickingarea list all-dimensions',r'(?:ticking areas in use|No ticking areas exist|No ticking areas have been added)')
        assert 'ic27_' not in areas,areas
        _,marker=command('testfor @e[tag=ic27_origin]',r'(?:No targets matched selector|Found .+)')
        assert 'No targets matched selector' in marker,marker
        assert score('ic27_phase')==0
        return dict(areas_removed=True,marker_removed_with_origin_loaded=True,inactive=True)

    results = []
    try:
        wait('Server started.',timeout=75)
        assert not any('failed to parse' in line for line in lines)
        command(f'scoreboard objectives add {OBJECTIVE} dummy')
        for index,yaw in enumerate((0,90,180,-90)):
            x,z = 4096+512*index+index*3,4096+index*3
            command(f'tickingarea add circle {x} -60 {z} 2 origin{index} true','Added ticking area')
            time.sleep(1)
            command('kill @e[name=ic27_test_driver]')
            command(f'summon minecraft:armor_stand "ic27_test_driver" {x+.5} -60 {z+.5}','successfully summoned')
            command(f'execute as @e[name=ic27_test_driver] at @s run tp @s ~ ~ ~ {yaw} 0','Teleported')
            if index==0:
                command('scoreboard players set ic27_phase ic27_install 3')
                command('scoreboard players set ic27_revision ic27_install 0')
                for area in ('ic27_origin','ic27_plot_1','ic27_plot_2'):
                    command(f'tickingarea add circle {x} -60 {z} 1 {area} true','Added ticking area')
            _,ground=command(f'testforblock {x} -61 {z} minecraft:grass_block')
            assert 'ERROR' not in ground,ground
            call(ENTRY,True)
            generation = score('ic27_generation')
            call(ENTRY,True)
            assert score('ic27_generation')==generation
            command('execute as @e[name=ic27_test_driver] at @s run tp @s ~5 ~ ~5 -45 0','Teleported')
            until(lambda:score('ic27_phase')==0,timeout=100)
            verified = score('ic27_verified')
            print('Install',yaw,generation,verified,flush=True)
            assert verified==26
            cleanup = clear_evidence()
            results.append(dict(yaw=yaw,x=x,z=z,feet_y=-60,samples=verified,busy_reentry=True,
                                driver_moved_and_turned=True,**cleanup))
            command(f'tickingarea remove origin{index}','Removed ticking area')
            (runtime/'install.json').write_text(json.dumps(dict(hashes=hashes,results=results,version=manifest['header']['version'])))
    finally:
        proc.stdin.write('stop\n')
        proc.stdin.flush()
        proc.wait(timeout=45)
        (runtime/'install.log').write_text(''.join(lines),encoding='utf-8')


    # Remove the pack from discovery as well as deactivating it.
    (world/'world_behavior_packs.json').write_text('[]')
    pack.rename(runtime/'inactive')
    exercise(runtime, results)


def exercise(runtime, installs):
    proc,lines,wait,command = start(runtime)

    def pt(i,x,y,z):
        sx,sz=[(x,z),(-z,x),(-x,-z),(z,-x)][i]
        return f"{installs[i]['x']+sx} {y-60+17} {installs[i]['z']+sz}"
    def check(cmd):
        m,out=command(cmd,r'Successfully found|ERROR|blocks compared')
        if 'ERROR' in out:
            print(cmd,out,flush=True)
            errors.append((cmd,out))
    def button(ends):
        for on in ('true','false'):
            for i in range(4):
                for x,z in ends:
                    command(f'setblock {pt(i,x,1,70+z)} stone_button ["facing_direction"=1,"button_pressed_bit"={on}]')
            if on=='true':time.sleep(.67 if len(ends)==1 else .27)
    def gates(opened):
        for i in range(4):
            for x,z in ((-13,49),(14,90)):
                check(f'testforblock {pt(i,x,1,z)} warped_fence_gate ["open_bit"={str(opened).lower()}]')
    # Compare each complete lane to an elevated fixture at Y 66 (copper) or 70 (air).
    def decks(opened):
        for i in range(4):
            for x in (-14,13):
                a,b=pt(i,x,0,50),pt(i,x+1,0,89)
                dest=' '.join(str(min(int(m),int(n))) if k!=1 else '66' if opened else '70' for k,(m,n) in enumerate(zip(a.split(),b.split())))
                check(f'testforblocks {a} {b} {dest} all')
    def signals(isgreen):
        for i in range(4):
            for x,z in ((-13,52),(14,92)):
                check(f'testforblock {pt(i,x,11,z)} '+('lit_redstone_lamp' if isgreen else 'redstone_lamp'))
    errors=[]
    try:
        wait('Server started.',timeout=75)
        command('function 27_inferno_crossing','Function 27_inferno_crossing not found')
        for i in range(4):
            command(f'tickingarea add {pt(i,-26,0,40)} {pt(i,25,0,99)} tap{i} true','Added ticking area')
        time.sleep(2)
        for i in range(4):
            for x in (-14,13):
                command(f'fill {pt(i,x,109,50)} {pt(i,x+1,109,89)} waxed_cut_copper')
        print("initial",flush=True)
        gates(False);decks(False)
        time.sleep(7)
        for s in (-1,1):
            print("deploy",s,flush=True)
            button([(-4,s*26)])
            time.sleep(3)
            gates(False)
            button([(3,-s*26),(-4,-s*26)])
            time.sleep(5)
            gates(True);decks(True);signals(True)
            print("retract",s,flush=True)
            button([(3,-s*26)])
            time.sleep(2.2)
            gates(True);signals(False);decks(True)
            time.sleep(6)
            gates(False)
            button([(-4,s*26),(3,s*26)])
            time.sleep(6)
            gates(False);decks(False)
            print('cycle',s,'errors',len(errors),flush=True)
            time.sleep(2)
        # Disconnect one distinct terminal on each copy. All eight
        # bridges should extend but every entrance must stay shut.
        for i,(x,z) in enumerate([(7,90),(20,90),(-7,49),(-20,49)]):
            a=pt(i,x,0,z)
            command(f'setblock {a} air', 'Block placed')
        time.sleep(3)
        button([(-4,-26)])
        time.sleep(11)
        print('single missing input per orientation',flush=True)
        gates(False);signals(False);decks(True)
        for i,(x,z) in enumerate([(7,90),(20,90),(-7,49),(-20,49)]):
            f=['north','east','north','east'][i]
            command(f'setblock {pt(i,x,0,z)} unpowered_repeater ["minecraft:cardinal_direction"="{f}","repeater_delay"=0]')
        time.sleep(3)
        print('restored',flush=True)
        gates(True);signals(True);decks(True)
        button([(3,26)])
        time.sleep(16)
        gates(False);signals(False);decks(False)
        print('fault test errors',len(errors),flush=True)
        for i in range(4):
            command(f'tickingarea remove tap{i}')
        command('tickingarea list all-dimensions','No ticking areas exist')
    finally:
        proc.stdin.write('stop\n');proc.stdin.flush()
        proc.wait(timeout=45)
        (runtime/'reopen.log').write_text(''.join(lines),encoding='utf-8')
    assert not errors
    print('Pack-free cycles and terminal interlocks passed.')

if __name__=='__main__':
    main()
