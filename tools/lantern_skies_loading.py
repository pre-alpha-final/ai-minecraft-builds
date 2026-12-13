"""Two-stage installer for the same 640 x 450 footprint as Tidal Kingdom."""
import json

import cardinal_snap as snap
from tidal_kingdom_installer import areas, specs, FACING

BASE = 'theme_park_lantern_skies'
PUBLIC = '24_'+BASE
READY = '_'+BASE+'_tickingarea_loaded'
DISPATCH = '_'+BASE+'_remove_tickingarea'
OBJ = 'ls24_install'
OWNER = '@a[tag=ls24_owner]'
MARK = '@e[type=minecraft:armor_stand,tag=ls24_origin]'
ORIGIN = 'ls24_origin'
REGIONS = [(BASE+'_x'+name.split('_x')[-1],*box) for name,*box in specs()]
AREAS = [[(f'ls24_plot_{i}',*box) for i,(_, *box) in enumerate(areas(stage))]
         for stage in range(2)]


def setscore(key,n):
    return f'scoreboard players set ls_{key} {OBJ} {n}'


def match(key,n):
    return f'if score ls_{key} {OBJ} matches {n}'


def saved(line):
    return f'execute in overworld as {MARK} if score @s {OBJ} = ls_generation {OBJ} at @s rotated as @s run {line}'


def say(text,target=OWNER):
    return 'tellraw '+target+' '+json.dumps({'rawtext':[{'text':text}]},separators=(',',':'))


def functions(m):
    low,high = m['feet_y']
    span = high+1-low
    stop = [f'schedule on_area_loaded clear function {READY}',f'schedule delay clear {DISPATCH}']
    release = [f'execute in overworld run tickingarea remove {name}' for name,*_ in AREAS[0]]
    cleanup = stop+release+[f'execute in overworld run tickingarea remove {ORIGIN}',
                            f'execute in overworld run kill {MARK}',f'tag {OWNER} remove ls24_owner']
    delay = lambda n: f'schedule delay add {DISPATCH} {n} replace'
    public = [
        '# LANTERN SKIES - Minecraft Bedrock Edition 1.21.50+',
        f'# Run /function {PUBLIC} once. Stand at ground level in the Overworld, face a cardinal direction and look horizontally.',
        f'# Front-center observation point. Feet Y {low} through {high}. First block 32 ahead.',
        '# Reserve 640 x 450 x 177 blocks, ^-319 ^-4 ^32 through ^320 ^172 ^481. Same plot as Tidal Kingdom.',
        '# Back up or use a disposable world. Keep nine ticking-area slots free and the original ground intact until completion.',
        '# Two automatic stages. Each waits for eight areas, settles for 600 ticks and checks all 40 regions before release.',
        '# Board at ^186 ^7 ^231 or ^-186 ^7 ^231. Push a plain minecart away from the centerline.',
        '# Bring a boat to the ice course. Climb the pagoda on foot. The dragon, wheel and lanterns are static.',
        f'# {m["non_air_blocks"]:,} non-air blocks, {m["air_cells"]:,} explicit air, 80 assets. PUBLIC_N public commands, CALLBACK_N callback commands.',
        '# Rebuild and reimport after editing. Generator tools/generate_lantern_skies.py.',
        '', '# Check player, dimension, feet height and reentry.',
        f'scoreboard objectives add {OBJ} dummy',
        f'scoreboard players add ls_revision {OBJ} 0',
        f'scoreboard players add ls_active {OBJ} 0',
        f'execute unless score ls_revision {OBJ} matches 1 run '+setscore('active',0),
        setscore('revision',1),
        'tag @s remove ls24_allowed','tag @s add ls24_candidate',
        'execute in overworld as @e[type=minecraft:player,tag=ls24_candidate] run tag @s add ls24_allowed',
        'tag @s remove ls24_candidate',
        f'execute positioned ~ {low} ~ if entity @s[rm={span}] run tag @s remove ls24_allowed',
        f'execute positioned ~ {high+1} ~ unless entity @s[r={span}] run tag @s remove ls24_allowed',
        'execute unless entity @s[tag=ls24_allowed] run '+say(f'Lantern Skies needs an Overworld player at feet Y {low} through {high}.','@s'),
        f'execute {match("active",1)} run '+say('Lantern Skies is already installing.','@s'),
        f'execute {match("active",1)} run tag @s remove ls24_allowed',
        '', '# Save the generation and origin. Allow two ticks for stale area removal.']
    startup = cleanup+[
        'tag @s add ls24_owner',f'scoreboard players add ls_generation {OBJ} 1',
        'summon minecraft:armor_stand "ls24_saved" ^0 ^0 ^0',
        'tag @e[type=minecraft:armor_stand,name=ls24_saved,r=2,c=1] add ls24_origin',
        f'scoreboard players operation {MARK} {OBJ} = ls_generation {OBJ}',
        f'tp {MARK} ^0 ^0 ^0 ~ 0',f'effect {MARK} invisibility 1000000 0 true',
        f'effect {MARK} resistance 1000000 255 true',
        setscore('active',1),setscore('phase',1),setscore('ready',0),delay(2),
        say('Lantern Skies is starting. Leave the starting ground intact and wait for both stages.','@s')]
    public += ['execute if entity @s[tag=ls24_allowed] run '+c for c in startup]
    public = snap.transform_public_lines(public+['tag @s remove ls24_allowed'])
    loaded = ['# INTERNAL CALLBACK - do not run manually. Wait for all eight plot areas.']
    dispatch = ['# INTERNAL CALLBACK - do not run manually. Snapshot one action or abort.',
                setscore('action',0),setscore('anchor',0),saved(setscore('anchor',1))]
    for phase in range(1,7):
        check = match('ready',8)+' ' if phase in (2,5) else ''
        dispatch.append(f'execute {match("active",1)} {match("phase",phase)} {match("anchor",1)} {check}run '+setscore('action',phase))

    def branch(action,commands):
        dispatch.extend(f'execute {match("action",action)} run '+line for line in commands)

    for stage in range(2):
        start = 1+stage*3
        wait = start+1
        audit = wait+1
        guard = f'execute {match("active",1)} {match("phase",wait)}'
        loaded.extend([f'{guard} {match("ready","0..7")} run scoreboard players add ls_ready {OBJ} 1',
                       f'{guard} {match("ready",8)} run '+delay(2)])
        dispatch += ['',f'# Stage {stage+1}. Preload, place after readiness, verify before releasing.']
        preload = [setscore('phase',wait),setscore('ready',0),delay(3600),
                   say(f'Lantern Skies is loading stage {stage+1} of 2.')]
        if stage==0:
            preload.append(saved(f'tickingarea add circle ^0 ^0 ^0 1 {ORIGIN} true'))
        preload += [saved(f'tickingarea add ^{x} ^0 ^{z} ^{u} ^0 ^{v} {area} true')
                    for area,x,u,z,v in AREAS[stage]]
        preload += [saved(f'schedule on_area_loaded add tickingarea {area} {READY}') for area,*_ in AREAS[stage]]
        branch(start,preload)
        place = [stop[0],setscore('phase',audit)]
        for selector,angle in FACING:
            for name,x,u,z,v,p in REGIONS:
                if p!=stage:
                    continue
                a = u if angle in (180,270) else x
                c = v if angle in (90,180) else z
                place.append(saved(f'execute if entity {selector} run structure load ai_minecraft_builds:{name} '
                                   f'^{a} ^-4 ^{c} {angle}_degrees none'))
        branch(wait,place+[delay(600)])
        checks = [setscore('verified',0)]
        for asset in m['assets']:
            if asset['stage_number']==stage+1:
                x,y,z,block = asset['sample']
                checks.append(saved(f'execute if block ^{x} ^{y} ^{z} {block} run scoreboard players add ls_verified {OBJ} 1'))
        assert len(checks)==41
        branch(audit,checks+[f'execute unless score ls_verified {OBJ} matches 40 run '+setscore('action',0)])
        if stage==0:
            branch(audit,release+[setscore('phase',4),setscore('ready',0),delay(2)])
    branch(6,[say('Lantern Skies is ready. Verified both stages across all 80 regions.')])
    dispatch.append(f'execute {match("active",1)} {match("action",0)} run '+
                    say('Lantern Skies stopped. Check the origin and nine free ticking areas. Placed blocks remain.'))
    for action in (0,6):
        branch(action,cleanup+[setscore('ready',0),setscore('phase',0),setscore('active',0)])
    files = {PUBLIC:public, READY:loaded, DISPATCH:dispatch}
    counts = {name:sum(map(snap.is_command,lines)) for name,lines in files.items()}
    m['commands'] = counts
    assert max(counts.values())<=10000
    snap.validate_public_lines(public)
    return {name:'\n'.join(lines).replace('PUBLIC_N',str(counts[PUBLIC])).replace(
        'CALLBACK_N',str(counts[READY]+counts[DISPATCH])) for name,lines in files.items()}
