"""Generate the single-stage native installer for The Mountain King (scripted)."""

import json
from math import ceil

import cardinal_snap as snap
from mountain_geometry import X0, X1, Y0, Z0, Z1

NAME = 'mountain_king_scripted'
PUBLIC = f'30_{NAME}'
LOADED = f'_{NAME}_tickingarea_loaded'
CLEANUP = f'_{NAME}_remove_tickingarea'
OBJECTIVE = 'mk30_install'
ORIGIN = 'mk30_origin'
OWNER = '@a[tag=mk30_builder]'
ANCHOR = '@e[type=minecraft:armor_stand,tag=mk30_origin]'
AREAS = [(f'mk30_plot_{i+1}',x,x+95,z,z+159) for i,(x,z) in enumerate(
    (x,z) for x in range(X0,X1+1,96) for z in range(Z0,Z1+1,160))]
FACING = [(0, 0, 0), (90, 90, 90), (180, 135, 180), (180, -180, -135), (270, -90, -90)]
SETTLE_TICKS = 400
WATCHDOG_TICKS = 3600


def setscore(key, value):
    return f'scoreboard players set mk30_{key} {OBJECTIVE} {value}'


def match(key, value):
    return f'if score mk30_{key} {OBJECTIVE} matches {value}'


def branch(action, command):
    return f'execute {match("action", action)} run {command}'


def tell(target, message):
    return f'tellraw {target} '+json.dumps({'rawtext': [{'text': message}]}, separators=(',', ':'))


def saved(command):
    return (f'execute in overworld as {ANCHOR} if score @s {OBJECTIVE} = mk30_generation {OBJECTIVE}'
            f' at @s rotated as @s run {command}')


def anchor(asset, angle):
    x0,y0,z0 = asset['low']
    x1,_,z1 = asset['high']
    return x1 if angle in (180,270) else x0, y0, z1 if angle in (90,180) else z0


def load_commands(assets):
    for angle, low, high in FACING:
        yaw = f'if entity @s[rym={low},ry={high}]'
        for asset in assets:
            x, y, z = anchor(asset, angle)
            yield saved(f'execute {yaw} run structure load ai_minecraft_builds:{asset["name"]}'
                        f' ^{x} ^{y} ^{z} {angle}_degrees none')


def functions(metrics):
    assets = metrics['structures']
    min_y, max_y = metrics['relative_y']
    min_feet, max_feet = metrics['feet_y']
    ceiling = max_feet+1
    height_range = ceiling-min_feet
    area_names = [ORIGIN] + [name for name, *_ in AREAS]
    slots = len(area_names)
    sample_count = sum(len(asset['samples']) for asset in assets)
    max_chunks = max(ceil((x1-x0+16)/16)*ceil((z1-z0+16)/16) for _,x0,x1,z0,z1 in AREAS)
    assert max_chunks <= 100 and slots <= 10

    public = [
        '# THE MOUNTAIN KING - SCRIPTED - Minecraft Bedrock Edition 1.21.50+',
        f'# Run /function {PUBLIC} once as a player in the Overworld.',
        '# Stand at ground level at the front-center approach, face a cardinal direction and look horizontally.',
        f'# Bounds ^{X0} ^{min_y} ^{Z0} through ^{X1} ^{max_y} ^{Z1}. Nearest blocks start {Z0} ahead.',
        f'# Supported feet Y {min_feet} through {max_feet}, including Classic Flat Y -60.',
        '# 384 wide x 320 deep x 240 high. The lever at ^0 ^60 ^121 starts the scripted show once.',
        '# Stay by the lever. Keep four ticking-area slots free during playback. No reset.',
        f'# {metrics["non_air_blocks"]:,} non-air blocks, {len(assets)} structures. PUBLIC_COUNT public commands, CALLBACK_COUNT callback commands.',
        f'# Keep {slots} ticking-area slots free. Keep the world running and leave the starting ground intact until completion.',
        '# Use a disposable world or back up first. Replaces terrain including air. Deep drops.',
        '# Import and activate pack 1.0.67, then close/reopen the world. Generator tools/generate_scripted_king.py.',
        '',
        '# Validate world and height, then save the snapped context.',
        f'scoreboard objectives add {OBJECTIVE} dummy',
        f'scoreboard players add mk30_phase {OBJECTIVE} 0',
        f'scoreboard players add mk30_revision {OBJECTIVE} 0',
        f'execute unless score mk30_revision {OBJECTIVE} matches 1 run '+setscore('phase', 0),
        setscore('revision', 1),
        'tag @s remove mk30_allowed',
        'tag @s add mk30_candidate',
        'execute in overworld as @e[type=minecraft:player,tag=mk30_candidate] run tag @s add mk30_allowed',
        'tag @s remove mk30_candidate',
        '# Intersect vertical distances at the same X/Z to check feet, including the lower bound.',
        f'execute positioned ~ {min_feet} ~ if entity @s[rm={height_range}] run tag @s remove mk30_allowed',
        f'execute positioned ~ {ceiling} ~ unless entity @s[r={height_range}] run tag @s remove mk30_allowed',
        'execute unless entity @s[type=minecraft:player] run tag @s remove mk30_allowed',
        'execute unless entity @s[tag=mk30_allowed] run '+tell('@s', f'The Mountain King (scripted) needs an Overworld player at feet Y {min_feet} through {max_feet}.'),
        f'execute if entity @s[tag=mk30_allowed] {match("phase","1..4")} run '+tell('@s', 'The Mountain King (scripted) is already installing.'),
        'tag @s remove mk30_start',
        f'execute if entity @s[tag=mk30_allowed] {match("phase",0)} run tag @s add mk30_start',
    ]
    clear_callbacks = [f'schedule on_area_loaded clear function {LOADED}', f'schedule delay clear {CLEANUP}']
    remove_areas = [f'execute in overworld run tickingarea remove {area}' for area in area_names]
    clear_anchor = f'execute in overworld run kill {ANCHOR}'
    clear_owner = f'tag {OWNER} remove mk30_builder'
    startup = clear_callbacks + remove_areas + [
        clear_anchor, clear_owner, 'tag @s add mk30_builder',
        f'scoreboard players add mk30_generation {OBJECTIVE} 1',
        'summon minecraft:armor_stand "mk30_saved_origin" ^0 ^0 ^0',
        'tag @e[type=minecraft:armor_stand,name=mk30_saved_origin,r=2,c=1] add mk30_origin',
        f'scoreboard players operation {ANCHOR} {OBJECTIVE} = mk30_generation {OBJECTIVE}',
        f'tp {ANCHOR} ^0 ^0 ^0 ~ 0',
        f'effect {ANCHOR} invisibility 1000000 0 true',
        f'effect {ANCHOR} resistance 1000000 255 true',
        setscore('phase', 1), setscore('ready', 0), setscore('registered', 0),
        f'schedule delay add {CLEANUP} 2 replace',
        tell('@s', f'The Mountain King (scripted) is preparing its plot. Keep {slots} ticking-area slots free.'),
    ]
    public.extend(f'execute if entity @s[tag=mk30_start] run {line}' for line in startup)
    public.extend(['tag @s remove mk30_start', 'tag @s remove mk30_allowed'])
    public = snap.transform_public_lines(public)
    snap.validate_public_lines(public)

    loaded = [
        '# INTERNAL CALLBACK - do not run manually. Count plot readiness.',
        f'execute {match("phase",2)} {match("ready",f"0..{len(AREAS)-1}")} run scoreboard players add mk30_ready {OBJECTIVE} 1',
        f'execute {match("phase",2)} {match("ready",len(AREAS))} run schedule delay add {CLEANUP} 2 replace',
    ]
    cleanup = [
        '# INTERNAL CALLBACK - do not run manually. Preload, place, audit and release.',
        setscore('action', 0), setscore('anchor', 0),
        saved(setscore('anchor', 1)),
        f'execute {match("anchor",1)} {match("phase",1)} run {setscore("action",1)}',
        f'execute {match("anchor",1)} {match("phase",2)} {match("ready",len(AREAS))} run {setscore("action",2)}',
        f'execute {match("anchor",1)} {match("phase",3)} run {setscore("action",3)}',
        f'execute {match("anchor",1)} {match("phase",4)} {match("registered",1)} run {setscore("action",4)}',
        '',
        '# Phase 1: creation occurs in a new tick after stale area removal.',
    ]
    prepare = [
        setscore('phase', 2),
        f'schedule delay add {CLEANUP} {WATCHDOG_TICKS} replace',
        saved(f'tickingarea add circle ^0 ^0 ^0 1 {ORIGIN} true'),
    ]
    prepare.extend(saved(f'tickingarea add ^{x0} ^0 ^{z0} ^{x1} ^0 ^{z1} {area} true') for area,x0,x1,z0,z1 in AREAS)
    prepare.extend(saved(f'schedule on_area_loaded add tickingarea {area} {LOADED}') for area,*_ in AREAS)
    cleanup.extend(branch(1, line) for line in prepare)
    cleanup.extend(['', '# Phase 2: issue placement only after all plot areas report ready.'])
    cleanup.extend(branch(2, line) for line in [
        clear_callbacks[0], setscore('phase', 3), *load_commands(assets),
        f'schedule delay add {CLEANUP} {SETTLE_TICKS} replace',
    ])
    cleanup.extend(['', '# Phase 3: confirm samples before releasing the plot.', branch(3, setscore('verified', 0))])
    for asset in assets:
        for sample in asset['samples']:
            x,y,z = sample['position']
            cleanup.append(branch(3, saved(f'execute if block ^{x} ^{y} ^{z} {sample["block"]}'
                                           f' run scoreboard players add mk30_verified {OBJECTIVE} 1')))
    cleanup.extend([
        f'execute {match("action",3)} unless score mk30_verified {OBJECTIVE} matches {sample_count} run {setscore("action",0)}',
        '',
        '# Wait for the controller to register the saved transform and find the lever.',
        branch(3, setscore('phase', 4)),
        branch(3, saved('scriptevent ai_minecraft_builds:king register')),
        branch(3, f'schedule delay add {CLEANUP} 20 replace'),
        branch(4, tell(OWNER, f'The Mountain King (scripted) is ready. Verified {sample_count} samples across {len(assets)} structures. Climb the stairs and go around the stone screen. Flip the lever once and stay at the overlook.')),
        f'execute {match("action",0)} {match("phase","1..4")} run '+tell(
            OWNER, 'The Mountain King (scripted) stopped because a preload, saved origin, placement or controller check failed. Placed blocks remain.'),
        f'execute {match("action",4)} run {setscore("action",0)}',
    ])
    # Require active phase even on failure so stray callback calls do nothing.
    for line in clear_callbacks + remove_areas + [clear_anchor, clear_owner, setscore('ready', 0), setscore('phase', 0)]:
        cleanup.append(f'execute {match("action",0)} {match("phase","1..4")} run {line}')

    files = dict(zip((PUBLIC, LOADED, CLEANUP), (public, loaded, cleanup), strict=True))
    counts = [sum(snap.is_command(line) for line in lines) for lines in files.values()]
    assert max(counts) < 10000
    metrics.update(public_commands=counts[0], callback_commands=sum(counts[1:]),
                   placement_samples=sample_count, ticking_area_slots=slots, plot_area_max_chunks=max_chunks,
                   settle_ticks=SETTLE_TICKS, preload_timeout_ticks=WATCHDOG_TICKS)
    return {path: ('\n'.join(lines)+'\n').replace('PUBLIC_COUNT', str(counts[0]))
            .replace('CALLBACK_COUNT', str(sum(counts[1:]))) for path, lines in files.items()}
