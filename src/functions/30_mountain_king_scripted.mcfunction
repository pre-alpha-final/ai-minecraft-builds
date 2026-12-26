# THE MOUNTAIN KING - SCRIPTED - Minecraft Bedrock Edition 1.21.50+
# Run /function 30_mountain_king_scripted once as a player in the Overworld.
# Stand at ground level at the front-center approach, face a cardinal direction and look horizontally.
# Bounds ^-192 ^-4 ^24 through ^191 ^235 ^343. Nearest blocks start 24 ahead.
# Supported feet Y -60 through 84, including Classic Flat Y -60.
# 384 wide x 320 deep x 240 high. The lever at ^0 ^60 ^121 starts the scripted show once.
# Stay by the lever. Keep four ticking-area slots free during playback. No reset.
# 6,262,968 non-air blocks, 30 structures. 49 public commands, 264 callback commands.
# Keep 9 ticking-area slots free. Keep the world running and leave the starting ground intact until completion.
# Use a disposable world or back up first. Replaces terrain including air. Deep drops.
# Import and activate pack 1.0.67, then close/reopen the world. Generator tools/generate_scripted_king.py.

# === SNAP PLAYER TO BLOCK CENTER AND NEAREST CARDINAL ===
execute if entity @s[rym=-45,ry=45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 0 0
execute if entity @s[rym=45,ry=135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 90 0
execute if entity @s[rym=135,ry=180] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-180,ry=-135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-135,ry=-45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 -90 0

# Validate world and height, then save the snapped context.
execute as @s at @s rotated as @s run scoreboard objectives add mk30_install dummy
execute as @s at @s rotated as @s run scoreboard players add mk30_phase mk30_install 0
execute as @s at @s rotated as @s run scoreboard players add mk30_revision mk30_install 0
execute as @s at @s rotated as @s run execute unless score mk30_revision mk30_install matches 1 run scoreboard players set mk30_phase mk30_install 0
execute as @s at @s rotated as @s run scoreboard players set mk30_revision mk30_install 1
execute as @s at @s rotated as @s run tag @s remove mk30_allowed
execute as @s at @s rotated as @s run tag @s add mk30_candidate
execute as @s at @s rotated as @s run execute in overworld as @e[type=minecraft:player,tag=mk30_candidate] run tag @s add mk30_allowed
execute as @s at @s rotated as @s run tag @s remove mk30_candidate
# Intersect vertical distances at the same X/Z to check feet, including the lower bound.
execute as @s at @s rotated as @s run execute positioned ~ -60 ~ if entity @s[rm=145] run tag @s remove mk30_allowed
execute as @s at @s rotated as @s run execute positioned ~ 85 ~ unless entity @s[r=145] run tag @s remove mk30_allowed
execute as @s at @s rotated as @s run execute unless entity @s[type=minecraft:player] run tag @s remove mk30_allowed
execute as @s at @s rotated as @s run execute unless entity @s[tag=mk30_allowed] run tellraw @s {"rawtext":[{"text":"The Mountain King (scripted) needs an Overworld player at feet Y -60 through 84."}]}
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_allowed] if score mk30_phase mk30_install matches 1..4 run tellraw @s {"rawtext":[{"text":"The Mountain King (scripted) is already installing."}]}
execute as @s at @s rotated as @s run tag @s remove mk30_start
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_allowed] if score mk30_phase mk30_install matches 0 run tag @s add mk30_start
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run schedule on_area_loaded clear function _mountain_king_scripted_tickingarea_loaded
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run schedule delay clear _mountain_king_scripted_remove_tickingarea
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_origin
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_1
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_2
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_3
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_4
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_5
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_6
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_7
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run tickingarea remove mk30_plot_8
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run execute in overworld run kill @e[type=minecraft:armor_stand,tag=mk30_origin]
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run tag @a[tag=mk30_builder] remove mk30_builder
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run tag @s add mk30_builder
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run scoreboard players add mk30_generation mk30_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run summon minecraft:armor_stand "mk30_saved_origin" ^0 ^0 ^0
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run tag @e[type=minecraft:armor_stand,name=mk30_saved_origin,r=2,c=1] add mk30_origin
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run scoreboard players operation @e[type=minecraft:armor_stand,tag=mk30_origin] mk30_install = mk30_generation mk30_install
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run tp @e[type=minecraft:armor_stand,tag=mk30_origin] ^0 ^0 ^0 ~ 0
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run effect @e[type=minecraft:armor_stand,tag=mk30_origin] invisibility 1000000 0 true
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run effect @e[type=minecraft:armor_stand,tag=mk30_origin] resistance 1000000 255 true
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run scoreboard players set mk30_phase mk30_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run scoreboard players set mk30_ready mk30_install 0
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run scoreboard players set mk30_registered mk30_install 0
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run schedule delay add _mountain_king_scripted_remove_tickingarea 2 replace
execute as @s at @s rotated as @s run execute if entity @s[tag=mk30_start] run tellraw @s {"rawtext":[{"text":"The Mountain King (scripted) is preparing its plot. Keep 9 ticking-area slots free."}]}
execute as @s at @s rotated as @s run tag @s remove mk30_start
execute as @s at @s rotated as @s run tag @s remove mk30_allowed
