# REDSTONE FLYING SHIP - Minecraft Bedrock Edition
# Run: /function 23_redstone_flying_ship
# Stand at ground level behind the ship, face the desired cardinal heading, and look horizontally.
# Docked ship: 3 wide x 6 deep x 4 high, from ^0 ^2 ^4 to ^2 ^5 ^9.
# Clear ^-1 ^0 ^0 to ^3 ^6 ^10 before building, and keep the flight path clear at the same width and height.
# Climb the spruce steps on your left and hop onto the honey deck. Stand on the copper floor at ^1 ^4 ^5.
# From the left half of the copper floor, look past the guard and break the redstone block at ^2 ^3 ^7.
# Stay between the copper guards during flight. Keep the route clear and within loaded chunks.
# Places 31 blocks in 42 commands. The engine pushes 8 front blocks and pulls 12 rear blocks.
# Test in a disposable world or make a backup before placing.

# === SNAP PLAYER TO BLOCK CENTER AND NEAREST CARDINAL ===
execute if entity @s[rym=-45,ry=45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 0 0
execute if entity @s[rym=45,ry=135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 90 0
execute if entity @s[rym=135,ry=180] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-180,ry=-135] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 180 0
execute if entity @s[rym=-135,ry=-45] as @s at @s align xz run tp @s ~0.5 ~ ~0.5 -90 0

# === BOARDING STEPS ===
execute as @s at @s rotated as @s run setblock ^2 ^0 ^0 minecraft:spruce_planks
execute as @s at @s rotated as @s run fill ^2 ^0 ^1 ^2 ^1 ^1 minecraft:spruce_planks
execute as @s at @s rotated as @s run fill ^2 ^0 ^2 ^2 ^2 ^2 minecraft:spruce_planks
execute as @s at @s rotated as @s run fill ^2 ^0 ^3 ^2 ^3 ^3 minecraft:spruce_planks

# === REAR ASSEMBLY: HONEY DECK AND GUARDED COPPER FOOTHOLD ===
execute as @s at @s rotated as @s run fill ^1 ^3 ^4 ^1 ^3 ^5 minecraft:honey_block
execute as @s at @s rotated as @s run fill ^2 ^4 ^4 ^2 ^4 ^6 minecraft:honey_block
execute as @s at @s rotated as @s run setblock ^1 ^4 ^4 minecraft:honey_block
execute as @s at @s rotated as @s run setblock ^1 ^4 ^5 minecraft:cut_copper
execute as @s at @s rotated as @s run setblock ^1 ^4 ^6 minecraft:honey_block
execute as @s at @s rotated as @s run setblock ^1 ^5 ^4 minecraft:cut_copper
execute as @s at @s rotated as @s run setblock ^1 ^5 ^6 minecraft:cut_copper

# === FRONT ASSEMBLY: SLIME FRAME AND COPPER BOW ===
execute as @s at @s rotated as @s run setblock ^0 ^2 ^7 minecraft:cut_copper
execute as @s at @s rotated as @s run fill ^0 ^3 ^7 ^0 ^3 ^8 minecraft:slime
execute as @s at @s rotated as @s run fill ^0 ^4 ^7 ^0 ^4 ^8 minecraft:cut_copper
execute as @s at @s rotated as @s run setblock ^0 ^3 ^9 minecraft:cut_copper

# Power the front piston while building. It extends into the gap at ^1 ^3 ^6.
execute as @s at @s rotated as @s run setblock ^2 ^3 ^7 minecraft:redstone_block

# === ENGINE ORIENTATIONS ===
# Each observer faces away from its piston. Piston integers describe the head direction.
# South
execute as @s at @s rotated as @s run execute if entity @s[rym=-1,ry=1] run setblock ^1 ^3 ^7 minecraft:sticky_piston["facing_direction"=3]
execute as @s at @s rotated as @s run execute if entity @s[rym=-1,ry=1] run setblock ^0 ^3 ^5 minecraft:piston["facing_direction"=2]
execute as @s at @s rotated as @s run execute if entity @s[rym=-1,ry=1] run setblock ^1 ^3 ^8 minecraft:observer["minecraft:facing_direction"="south"]
execute as @s at @s rotated as @s run execute if entity @s[rym=-1,ry=1] run setblock ^0 ^3 ^4 minecraft:observer["minecraft:facing_direction"="north"]

# West
execute as @s at @s rotated as @s run execute if entity @s[rym=89,ry=91] run setblock ^1 ^3 ^7 minecraft:sticky_piston["facing_direction"=4]
execute as @s at @s rotated as @s run execute if entity @s[rym=89,ry=91] run setblock ^0 ^3 ^5 minecraft:piston["facing_direction"=5]
execute as @s at @s rotated as @s run execute if entity @s[rym=89,ry=91] run setblock ^1 ^3 ^8 minecraft:observer["minecraft:facing_direction"="west"]
execute as @s at @s rotated as @s run execute if entity @s[rym=89,ry=91] run setblock ^0 ^3 ^4 minecraft:observer["minecraft:facing_direction"="east"]

# North
execute as @s at @s rotated as @s run execute if entity @s[rym=179,ry=180] run setblock ^1 ^3 ^7 minecraft:sticky_piston["facing_direction"=2]
execute as @s at @s rotated as @s run execute if entity @s[rym=179,ry=180] run setblock ^0 ^3 ^5 minecraft:piston["facing_direction"=3]
execute as @s at @s rotated as @s run execute if entity @s[rym=179,ry=180] run setblock ^1 ^3 ^8 minecraft:observer["minecraft:facing_direction"="north"]
execute as @s at @s rotated as @s run execute if entity @s[rym=179,ry=180] run setblock ^0 ^3 ^4 minecraft:observer["minecraft:facing_direction"="south"]

# North (negative yaw)
execute as @s at @s rotated as @s run execute if entity @s[rym=-180,ry=-179] run setblock ^1 ^3 ^7 minecraft:sticky_piston["facing_direction"=2]
execute as @s at @s rotated as @s run execute if entity @s[rym=-180,ry=-179] run setblock ^0 ^3 ^5 minecraft:piston["facing_direction"=3]
execute as @s at @s rotated as @s run execute if entity @s[rym=-180,ry=-179] run setblock ^1 ^3 ^8 minecraft:observer["minecraft:facing_direction"="north"]
execute as @s at @s rotated as @s run execute if entity @s[rym=-180,ry=-179] run setblock ^0 ^3 ^4 minecraft:observer["minecraft:facing_direction"="south"]

# East
execute as @s at @s rotated as @s run execute if entity @s[rym=-91,ry=-89] run setblock ^1 ^3 ^7 minecraft:sticky_piston["facing_direction"=5]
execute as @s at @s rotated as @s run execute if entity @s[rym=-91,ry=-89] run setblock ^0 ^3 ^5 minecraft:piston["facing_direction"=4]
execute as @s at @s rotated as @s run execute if entity @s[rym=-91,ry=-89] run setblock ^1 ^3 ^8 minecraft:observer["minecraft:facing_direction"="east"]
execute as @s at @s rotated as @s run execute if entity @s[rym=-91,ry=-89] run setblock ^0 ^3 ^4 minecraft:observer["minecraft:facing_direction"="west"]

# === BOARDING INSTRUCTIONS ===
execute as @s at @s rotated as @s run tellraw @s {"rawtext":[{"text":"Climb the spruce steps and hop onto the honey deck. Stand on the copper floor between the guards. Look past the left side of the front guard and break the redstone block."}]}
