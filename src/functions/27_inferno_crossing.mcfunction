# INFERNO CROSSING - Minecraft Bedrock Edition 1.21.50+
# Run /function 27_inferno_crossing once as a player in the Overworld.
# Stand at ground level at the front-center approach, face a cardinal direction and look horizontally.
# Bounds ^-64 ^-1 ^6 through ^63 ^70 ^133. Nearest blocks start 6 ahead.
# Supported feet Y -63 through 249, including Classic Flat Y -60.
# Twin 40 x 2 bridges. Emerald deploys, red retracts. Deadly open lava below.
# Placement only. All controls, warning signals and 160 sticky pistons run on vanilla redstone.
# 285,874 non-air blocks, 9 structures. 42 public commands, 103 callback commands.
# Keep 3 ticking-area slots free. Keep the world running and leave the starting ground intact until completion.
# Use a disposable world or back up first. Replaces terrain and places lava.
# Import and activate pack 1.0.48, then close/reopen the world. Generator tools/generate_inferno.py.

# === SNAP PLAYER TO BLOCK CENTER AND NEAREST CARDINAL ===
execute if entity @s[rym=-45,ry=45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 0 0
execute if entity @s[rym=45,ry=135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 90 0
execute if entity @s[rym=135,ry=180] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-180,ry=-135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-135,ry=-45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 -90 0

# Validate world and height, then save the snapped context.
execute as @s at @s rotated as @s run scoreboard objectives add ic27_install dummy
execute as @s at @s rotated as @s run scoreboard players add ic27_phase ic27_install 0
execute as @s at @s rotated as @s run scoreboard players add ic27_revision ic27_install 0
execute as @s at @s rotated as @s run execute unless score ic27_revision ic27_install matches 1 run scoreboard players set ic27_phase ic27_install 0
execute as @s at @s rotated as @s run scoreboard players set ic27_revision ic27_install 1
execute as @s at @s rotated as @s run tag @s remove ic27_allowed
execute as @s at @s rotated as @s run tag @s add ic27_candidate
execute as @s at @s rotated as @s run execute in overworld as @e[type=minecraft:player,tag=ic27_candidate] run tag @s add ic27_allowed
execute as @s at @s rotated as @s run tag @s remove ic27_candidate
# Intersect vertical distances at the same X/Z to check feet, including the lower bound.
execute as @s at @s rotated as @s run execute positioned ~ -63 ~ if entity @s[rm=313] run tag @s remove ic27_allowed
execute as @s at @s rotated as @s run execute positioned ~ 250 ~ unless entity @s[r=313] run tag @s remove ic27_allowed
execute as @s at @s rotated as @s run execute unless entity @s[type=minecraft:player] run tag @s remove ic27_allowed
execute as @s at @s rotated as @s run execute unless entity @s[tag=ic27_allowed] run tellraw @s {"rawtext":[{"text":"Inferno Crossing needs an Overworld player at feet Y -63 through 249."}]}
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_allowed] if score ic27_phase ic27_install matches 1..3 run tellraw @s {"rawtext":[{"text":"Inferno Crossing is already installing."}]}
execute as @s at @s rotated as @s run tag @s remove ic27_start
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_allowed] if score ic27_phase ic27_install matches 0 run tag @s add ic27_start
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run schedule on_area_loaded clear function _inferno_crossing_tickingarea_loaded
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run schedule delay clear _inferno_crossing_remove_tickingarea
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run execute in overworld run tickingarea remove ic27_origin
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run execute in overworld run tickingarea remove ic27_plot_1
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run execute in overworld run tickingarea remove ic27_plot_2
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run execute in overworld run kill @e[type=minecraft:armor_stand,tag=ic27_origin]
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run tag @a[tag=ic27_builder] remove ic27_builder
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run tag @s add ic27_builder
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run scoreboard players add ic27_generation ic27_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run summon minecraft:armor_stand "ic27_saved_origin" ^0 ^0 ^0
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run tag @e[type=minecraft:armor_stand,name=ic27_saved_origin,r=2,c=1] add ic27_origin
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run scoreboard players operation @e[type=minecraft:armor_stand,tag=ic27_origin] ic27_install = ic27_generation ic27_install
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run tp @e[type=minecraft:armor_stand,tag=ic27_origin] ^0 ^0 ^0 ~ 0
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run effect @e[type=minecraft:armor_stand,tag=ic27_origin] invisibility 1000000 0 true
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run effect @e[type=minecraft:armor_stand,tag=ic27_origin] resistance 1000000 255 true
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run scoreboard players set ic27_phase ic27_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run scoreboard players set ic27_ready ic27_install 0
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run schedule delay add _inferno_crossing_remove_tickingarea 2 replace
execute as @s at @s rotated as @s run execute if entity @s[tag=ic27_start] run tellraw @s {"rawtext":[{"text":"Inferno Crossing is preparing its plot. Keep 3 ticking-area slots free."}]}
execute as @s at @s rotated as @s run tag @s remove ic27_start
execute as @s at @s rotated as @s run tag @s remove ic27_allowed
