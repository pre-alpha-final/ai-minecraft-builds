# LANTERN SKIES - Minecraft Bedrock Edition 1.21.50+
# Run /function 24_theme_park_lantern_skies once. Stand at ground level in the Overworld, face a cardinal direction and look horizontally.
# Front-center observation point. Feet Y -60 through 147. First block 32 ahead.
# Reserve 640 x 450 x 177 blocks, ^-319 ^-4 ^32 through ^320 ^172 ^481. Same plot as Tidal Kingdom.
# Back up or use a disposable world. Keep nine ticking-area slots free and the original ground intact until completion.
# Two automatic stages. Each waits for eight areas, settles for 600 ticks and checks all 40 regions before release.
# Board at ^186 ^7 ^231 or ^-186 ^7 ^231. Push a plain minecart away from the centerline.
# Bring a boat to the ice course. Climb the pagoda on foot. The dragon, wheel and lanterns are static.
# 3,474,503 non-air blocks, 1,124,451 explicit air, 80 assets. 46 public commands, 589 callback commands.
# Rebuild and reimport after editing. Generator tools/generate_lantern_skies.py.

# === SNAP PLAYER TO BLOCK CENTER AND NEAREST CARDINAL ===
execute if entity @s[rym=-45,ry=45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 0 0
execute if entity @s[rym=45,ry=135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 90 0
execute if entity @s[rym=135,ry=180] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-180,ry=-135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-135,ry=-45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 -90 0

# Check player, dimension, feet height and reentry.
execute as @s at @s rotated as @s run scoreboard objectives add ls24_install dummy
execute as @s at @s rotated as @s run scoreboard players add ls_revision ls24_install 0
execute as @s at @s rotated as @s run scoreboard players add ls_active ls24_install 0
execute as @s at @s rotated as @s run execute unless score ls_revision ls24_install matches 1 run scoreboard players set ls_active ls24_install 0
execute as @s at @s rotated as @s run scoreboard players set ls_revision ls24_install 1
execute as @s at @s rotated as @s run tag @s remove ls24_allowed
execute as @s at @s rotated as @s run tag @s add ls24_candidate
execute as @s at @s rotated as @s run execute in overworld as @e[type=minecraft:player,tag=ls24_candidate] run tag @s add ls24_allowed
execute as @s at @s rotated as @s run tag @s remove ls24_candidate
execute as @s at @s rotated as @s run execute positioned ~ -60 ~ if entity @s[rm=208] run tag @s remove ls24_allowed
execute as @s at @s rotated as @s run execute positioned ~ 148 ~ unless entity @s[r=208] run tag @s remove ls24_allowed
execute as @s at @s rotated as @s run execute unless entity @s[tag=ls24_allowed] run tellraw @s {"rawtext":[{"text":"Lantern Skies needs an Overworld player at feet Y -60 through 147."}]}
execute as @s at @s rotated as @s run execute if score ls_active ls24_install matches 1 run tellraw @s {"rawtext":[{"text":"Lantern Skies is already installing."}]}
execute as @s at @s rotated as @s run execute if score ls_active ls24_install matches 1 run tag @s remove ls24_allowed

# Save the generation and origin. Allow two ticks for stale area removal.
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run schedule on_area_loaded clear function _theme_park_lantern_skies_tickingarea_loaded
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run schedule delay clear _theme_park_lantern_skies_remove_tickingarea
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_0
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_1
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_2
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_3
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_4
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_5
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_6
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_plot_7
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run tickingarea remove ls24_origin
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run execute in overworld run kill @e[type=minecraft:armor_stand,tag=ls24_origin]
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run tag @a[tag=ls24_owner] remove ls24_owner
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run tag @s add ls24_owner
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run scoreboard players add ls_generation ls24_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run summon minecraft:armor_stand "ls24_saved" ^0 ^0 ^0
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run tag @e[type=minecraft:armor_stand,name=ls24_saved,r=2,c=1] add ls24_origin
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run scoreboard players operation @e[type=minecraft:armor_stand,tag=ls24_origin] ls24_install = ls_generation ls24_install
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run tp @e[type=minecraft:armor_stand,tag=ls24_origin] ^0 ^0 ^0 ~ 0
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run effect @e[type=minecraft:armor_stand,tag=ls24_origin] invisibility 1000000 0 true
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run effect @e[type=minecraft:armor_stand,tag=ls24_origin] resistance 1000000 255 true
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run scoreboard players set ls_active ls24_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run scoreboard players set ls_phase ls24_install 1
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run scoreboard players set ls_ready ls24_install 0
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run schedule delay add _theme_park_lantern_skies_remove_tickingarea 2 replace
execute as @s at @s rotated as @s run execute if entity @s[tag=ls24_allowed] run tellraw @s {"rawtext":[{"text":"Lantern Skies is starting. Leave the starting ground intact and wait for both stages."}]}
execute as @s at @s rotated as @s run tag @s remove ls24_allowed
