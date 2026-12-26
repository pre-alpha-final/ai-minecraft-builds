# AI Minecraft Builds

Large language models can generate Minecraft scripts that act as blueprints for buildings and other structures. Describe what you want, ask an LLM for an `.mcfunction` file, and run that function in Minecraft to place the build block by block.

This repository is a collection of those generated blueprints, along with a packaging script that creates individual build packs and a complete debug pack Minecraft can import.

<p align="center">
  <img src="docs/demo1.gif" alt="First looping demo of a generated Minecraft build">
</p>

<p align="center">
  <img src="docs/demo2.gif" alt="Second looping demo of a generated Minecraft build">
</p>

## Example prompt

> build a mcfunction bedrock file for minecraft. make sure to only use bedrock resources. use caret/relative coordinates. commands should build a large, detailed park attraction - roller coaster

## How it works

Minecraft function files are plain-text lists of commands. An LLM can translate a natural-language description into commands such as `fill` and `setblock`, using caret coordinates (`^`) so every block is positioned relative to the player. The result is portable source code for a build: a readable, editable blueprint that Minecraft can execute.

## Build functions

Public build functions use `<number>_<name>`, with one unique positive number per build. The clearing utility is the explicit exception: `/function 0_clear_sides_forward_up`. Type `/function 1_` to narrow suggestions to the first build, or use any other number below. Internal `_` callbacks are scheduled automatically.

Numbers follow creation order in Git history, including the original `functions/` directory; builds first recorded in the same commit are ordered alphabetically. Existing numbers stay fixed. The retained branch history assigns builds 1 through 17; Tidal Kingdom is build 18, A.D. 2044 is build 19, pink plush bird is build 20, the clearing utility uses 0 by request, and its former number 21 is retired. Glacier Run Alpine Park uses 22 and the Redstone Flying Ship uses 23. Lantern Skies uses 24. Phoenix Awakening uses 25. Steampunk Blimp uses 26. Inferno Crossing uses 27 and The Mountain King uses 28. Fantasy Sky Galleon uses 29. The scripted Mountain King uses 30.

| Number | Command |
| --- | --- |
| 0 | `/function 0_clear_sides_forward_up` |
| 1 | `/function 1_theme_park_aztec_temple_attraction` |
| 2 | `/function 2_theme_park_ferris_wheel` |
| 3 | `/function 3_theme_park_pirate_cove_attraction` |
| 4 | `/function 4_theme_park_teacups_attraction` |
| 5 | `/function 5_theme_park_viking_rocking_ship` |
| 6 | `/function 6_theme_park_water_slide` |
| 7 | `/function 7_theme_park_waterfall_cove` |
| 8 | `/function 8_theme_park_aurora_velocity_roller_coaster` |
| 9 | `/function 9_theme_park_crimson_comet_roller_coaster` |
| 10 | `/function 10_theme_park_skyline_cyclone_roller_coaster` |
| 11 | `/function 11_theme_park_skyline_colossus_roller_coaster` |
| 12 | `/function 12_theme_park_jungle_leviathan_roller_coaster` |
| 13 | `/function 13_theme_park_infernal_rift_roller_coaster` |
| 14 | `/function 14_theme_park_space_adventure_roller_coaster` |
| 15 | `/function 15_theme_park_pharaohs_curse_roller_coaster` |
| 16 | `/function 16_theme_park_themed_haunted_house` |
| 17 | `/function 17_theme_park_haunted_house_roller_coaster` |
| 18 | `/function 18_theme_park_tidal_kingdom` |
| 19 | `/function 19_ad2044` |
| 20 | `/function 20_pink_plush_bird` |
| 22 | `/function 22_theme_park_glacier_run_alpine_park` |
| 23 | `/function 23_redstone_flying_ship` |
| 24 | `/function 24_theme_park_lantern_skies` |
| 25 | `/function 25_phoenix_awakening` |
| 26 | `/function 26_steampunk_blimp` |
| 27 | `/function 27_inferno_crossing` |
| 28 | `/function 28_mountain_king` |
| 29 | `/function 29_fantasy_sky_galleon` |
| 30 | `/function 30_mountain_king_scripted` |

After updating an existing installation, rebuild and reimport the pack to get these numbered commands.

## Clear blocks in front of you

Import and activate `packs/0_clear_sides_forward_up.mcpack` version **1.0.41**, then close/reopen the world. It replaces the previous `21_clear_area` utility pack using the same pack identity. The script uses stable `@minecraft/server` 1.16.0, compatible with the pack's Bedrock 1.21.50 minimum; Beta APIs are not required.

Place a sign at your starting point and write just three integers on it:

```text
10 50 30
```

These mean **sides, forward, up**. Stand in the sign's block (or directly above it), face the area you want to clear, and run:

```mcfunction
/function 0_clear_sides_forward_up
```

The function uses the roller coasters' exact reset: center on the current block, level pitch, and snap yaw to the nearest cardinal direction. The handler also centers/levels its player context when the script event arrives. Direction follows the player, independently of the sign's orientation. Text is read from either face; leave the other face blank or use the same numbers. Spaces and line breaks are accepted, but extra labels, missing values, decimals, and conflicting faces abort without clearing. The sign is read on every call; no scoreboard setup is needed.

The example clears **10 blocks on each side, 50 forward, and 30 high**: a **21 x 50 x 30** box containing **31,500 cells**, from `^-10 ^0 ^1` through `^10 ^29 ^50`. Clearing begins one block ahead at foot level, preserving the sign/origin column and the ground below foot level. Edit the numbers and run the same function again.

The utility automatically preloads the entire selected box using one to six temporary ticking areas, with at most 100 chunks per rectangle. It saves the sign values, dimension, starting position, and facing before loading, so you may move, turn, or edit the sign afterward without moving the clear. Keep the world running until the completion or failure message. Only one clear runs at a time. The selected height must fit the dimension; a read-only pass still checks every tile before any fill. Each fill affects at most 32,768 cells. The runtime budget check includes both passes and nested helpers and rejects requests exceeding 10,000 commands. Hard bounds are sides 0..128, forward 1..512, and up 1..384, with tighter limits when the command budget requires them. Smaller sizes or forward/up counts divisible by 32 cost fewer commands. At Classic Flat feet Y -60, up must be at most 380; the example supports Overworld feet Y -64 through 290.

The public entry has **six commands**, including all five reset commands, and the example uses **36 air fills** through internal helpers. The helpers restore the saved dimension, position, and rotation and do not need a player executor. The origin does not need a marker or an extra ticking area. Startup waits two game ticks after removing stale owned names before reusing them; readiness polls every five ticks, with a 1,200-tick loading timeout. Cleanup removes only `ai_clear_area_0` through `ai_clear_area_5`, including after partial startup failure. These slots must be free within the world's ten-area limit; wait for other loaders to finish if capacity is unavailable. **Back up first or use a disposable world:** blocks are permanently replaced with air, and fluids/gravity can update afterward. The full debug archive also includes the utility. See the [current headless Bedrock validation report](docs/clear_area/bedrock_runtime_check.json); earlier scoreboard-only and sign-reader evidence is retained separately. The current engine test also starts with unloaded chunks, preloads six rectangles, compares every cell of a 257 x 512 x 1 clear, and checks movement, sign edits, busy reentry, stale-name recovery, partial capacity failure, and cleanup.

For development, use `python tools/generate_clear_area.py --check` to check generated functions, `node --test tools/test_clear_area_sign.mjs tools/test_clear_area_loader.mjs` for sign parsing, preload lifecycle, and failure tests, and `python -m unittest discover -s tools -p test_clear_area.py -v` for geometry/budget checks. `src/script_dependencies.json` declares the event's script files and internal function dependencies. Rebuild/reimport after changing packaged source; editing sign text requires no reimport.

## Huge structure-based roller coasters

The pack includes large, functional roller coasters whose size exceeds Bedrock's 10,000-command function limit. Sparse native `.mcstructure` assets and small loader functions preserve the open spaces between the track and scenery. Jungle Leviathan and Infernal Rift each use 40 assets; Space Adventure and Pharaoh's Curse each use 30.

### Jungle Leviathan

<p align="center">
  <img src="docs/jungle.jpg" alt="Jungle Leviathan roller coaster winding through a forest of giant trees">
</p>

Jungle Leviathan fills a 460 x 313 x 240-block site with 2,320 connected rails, a temple station, river, stepped ruin, waterfalls, and a giant canopy tree. Build it with `/function 12_theme_park_jungle_leviathan_roller_coaster`, then place a minecart on the station track.

### Infernal Rift

<p align="center">
  <img src="docs/nether.jpg" alt="Infernal Rift roller coaster climbing above lava and basalt spires">
</p>

Infernal Rift is a 460 x 313 x 256-block Nether-themed ride with 4,640 connected rails winding around a bastion station, lava sea, portal cathedral, wither gate, and basalt spires. Build it with `/function 13_theme_park_infernal_rift_roller_coaster`, then place a minecart on the station track.

For either coaster, stand at ground level at the front-center of a clear site, face a cardinal direction, and look horizontally. The nearest blocks begin 48 blocks ahead. Use a disposable world or make a backup: each loader overwrites a huge area and temporarily uses eight of the world's ten command-created ticking areas while its structures load. These areas are removed automatically after placement; wait for one placement to finish before running the same loader again.

### Space Adventure: Odyssey

<p align="center">
  <img src="docs/space_adventure/overview.png" alt="Space Adventure: actual generated voxel preview with a ringed planet, launch rocket, jump gate, and elevated coaster">
</p>

Space Adventure takes a continuous minecart circuit from a launch terminal through illuminated ascent hoops, past a lunar crater and orbital outpost, beneath the rings of Aurelia, and through a glowing jump gate. The 352 x 272 x 169-block site has 30 curves, five major climbs, six major drops, a 142-block rail summit, and a separated crossing. The rocket, spacecraft, and planetary scenery are static.

Run `/function 14_theme_park_space_adventure_roller_coaster` from ground level at the front-center observation point, facing a cardinal direction with a horizontal view. The nearest blocks begin 32 blocks ahead; reserve a clear flat site spanning `^-175 ^-1 ^32` through `^176 ^167 ^303`, with your feet at Overworld Y -63 through 152. Follow the lit path to the terminal stairs, place a minecart on the flat station track, and push toward the long lift.

This build places 248,911 non-air blocks and clears 21,828 passenger-corridor cells using 30 structures, a 172-command public loader, and two internal callbacks containing six commands. It needs five free ticking-area slots, released automatically after loading. Back up first or use a disposable world, and wait for placement and cleanup before rerunning it. Rebuild and reimport the pack after changing its source files. See the [route plan, elevation profile, exact metrics, and regeneration instructions](docs/space_adventure/README.md). The image above is a voxel preview, not an in-game screenshot.

### Pharaoh's Curse: The Awakening

<p align="center">
  <img src="docs/pharaohs_curse/overview.png" alt="Pharaoh's Curse generated voxel preview: a golden pyramid, sphinx, cobra gate, palm oasis, and sweeping minecart track">
</p>

Pharaoh's Curse climbs above a sphinx and obelisk court, drops 82 blocks beside a gold-capped pyramid, and enters its enclosed burial chamber. Glowing-eyed mummy sculptures guard a royal sarcophagus. The escape rises past the queens' tombs, descends through a giant cobra gate, and returns past the oasis to a columned sun temple. The continuous 1,620-rail circuit has 28 curves, four major climbs, three major drops, and an 11-block-separated crossing. All figures and curse effects are static scenery.

Run `/function 15_theme_park_pharaohs_curse_roller_coaster` from ground level at the front-center observation point, facing a cardinal direction with a horizontal view. Reserve a clear, flat **352 x 272 x 101-block** site from `^-175 ^-1 ^32` through `^176 ^99 ^303`; the nearest blocks begin 32 blocks ahead. Stand with your feet at Overworld Y -63 through 220. Follow the guardian avenue and the path to the temple stairs, place a minecart on the station rails, and push toward the lift.

The build places **383,066 non-air blocks** and 121,070 explicit air cells through 30 structures, a 172-command public loader, and six internal callback commands. It needs five free ticking-area slots, released automatically after loading. Back up first or use a disposable world. Rebuild and reimport the pack after source changes, and wait for placement and cleanup before rerunning this loader. The preview shows generated blocks, not an in-game screenshot; in-game testing remains outstanding. See the [route, crypt cutaway, measured dimensions, validation, and regeneration instructions](docs/pharaohs_curse/README.md).

## Raven Manor: The Widow's Plunge

A haunted-house minecart coaster at **Pharaoh's Curse's physical scale: 352 x 272 x 101 blocks**. Its four-clock-tower mansion, ancestor crypt, mirror gallery, giant skull gate, mausoleum, spectral memorial, twisted forest, and ghost lagoon frame a continuous route with 22 curves, four major climbs, three major drops, an 80-block plunge, and an 18-block-separated crossing. Haunted figures, raven, and clock hands are static scenery.

<p align="center">
  <img src="docs/haunted_house_coaster/overview.png" alt="Raven Manor at Pharaoh's Curse's scale: a grand four-tower gothic mansion, giant skull gate, ghost gardens, and elevated coaster">
</p>

Run `/function 17_theme_park_haunted_house_roller_coaster` at ground level from the front-center observation point, facing a cardinal direction with a horizontal view. Choose a new clear, flat **352 x 272 x 101-block site**, from `^-175 ^-1 ^32` through `^176 ^99 ^303`; nearest blocks begin **32 blocks ahead**. Stand with your feet at Overworld Y **-63 through 220**. The loader preloads the whole site and needs **five free ticking-area slots**. Follow the right path and eighteen half-block steps to the carriage-house platform, place a minecart on the adjacent flat rail, enter it, and push left toward the ascent.

The build places **386,757 non-air blocks** and 1,111,522 explicit air cells through **30 native structures**, a **174-command public loader**, and six callback commands. Its 1,724 rails reach heights 9 through 93. The scale comparison means the physical envelope and landmark ambition; the route was designed around its haunted scenes. Back up first or use a disposable world. Wait for queued placement and cleanup before rerunning the loader, and rebuild/reimport after source changes. In-game testing remains outstanding; the image is a generated-block preview. See the [route, elevation profile, crypt cutaway, metrics, and regeneration instructions](docs/haunted_house_coaster/README.md).

## Themed Haunted House / Grand Estate

A vast walk-through gothic mansion with **42 furnished main rooms**, six attic spaces, six crypt vaults, twelve accessible tower rooms, and haunted gardens. Three main floors plus the crypt and attic form five connected guest levels. Explore ballrooms, libraries, theaters, laboratories, bedchambers, mirror halls, and observatories. Broad half-block stairs connect the floors; all **76 named destinations and 112 stair treads** pass the walking validator. Scenery and clock-tower belfries are static.

<p align="center">
  <img src="docs/themed_haunted_house/overview.png" alt="Themed Haunted House Grand Estate: a sprawling gothic mansion with four clock towers, six projecting wing sections, a cemetery, and gardens">
</p>

Run `/function 16_theme_park_themed_haunted_house` at ground level from the front-center observation point, facing a cardinal direction with a horizontal view. Reserve a clear flat **225 x 239 x 98-block site**, from `^-112 ^-1 ^24` through `^112 ^96 ^262`; the nearest blocks start **24 blocks ahead**. Stand with your feet at Overworld Y **-63 through 223**. Climb the new terrace entrance stairs, then follow the path to the porch steps. This estate covers about **10.7 times the original haunted house footprint**.

The build places **680,192 non-air blocks** and 905,324 explicit air cells through **16 native structures**. Its best tested exact cuboid encoding needs **29,980 solid-placement commands**, exceeding the standalone limit. The public loader uses **97 commands**, with four commands across its two internal callbacks. It needs **three free ticking-area slots**, released automatically after loading. Back up first or use a disposable world; the crypt sits inside the raised terrace, so default flat-world ground is supported. Wait for placement and cleanup before rerunning it, and rebuild/reimport the pack after source changes. In-game testing remains outstanding. See the [floor plans, cutaways, metrics, and regeneration instructions](docs/themed_haunted_house/README.md).

## Tidal Kingdom: full water park

A **640 x 450-block plot**, almost exactly **twice Infernal Rift's plot area**, with **one roller coaster**. Tidal Kingdom includes four water slides, a swimming river, central lagoon, Poseidon temple aquarium, beach basin, pirate galleon, splash fort, climbable lighthouse, guest services, changing rooms, market and cabanas. The water and scenery have ordinary static Minecraft behavior; the beach basin does not generate waves.

<p align="center">
  <img src="docs/tidal_kingdom/overview.png" alt="Tidal Kingdom generated blocks: lagoon and aquarium temple, four slides, pirate harbor, lighthouse, and one supported coaster">
</p>

Import `packs/18_theme_park_tidal_kingdom.mcpack`, then run `/function 18_theme_park_tidal_kingdom` **once**, facing a cardinal direction with a horizontal view. Both stages and final cleanup are automatic. A temporary anchor saves your starting position and facing, so you may move after starting; keep the world running and leave the original ground/anchor intact until the completion message. The installer needs **nine free ticking-area slots**: eight for the current stage and one for its saved origin. Each stage waits for all eight areas to load, then allows **600 game ticks** for queued placement before advancing. A two-tick delay lets area removal finish before their names are reused.

Stand at ground level at the front-center observation point, **32 blocks before the build**, with feet at Overworld **Y -60 through 205**. Reserve a clear flat **640 x 450 x 119-block envelope**, from `^-319 ^-4 ^32` through `^320 ^114 ^481`; the basins extend four blocks below your feet. The deck is raised one block to fit default flat-world ground. Back up first or use a disposable world. Do not run concurrent installations.

The park places **1,208,281 non-air blocks** and 2,560,217 explicit air cells through **80 structures**, a **41-command public loader** and 494 callback commands. Its single 1,632-rail Tidebreaker circuit has 14 curves, six major climbs, four major drops and an 85-block largest drop. Follow the paths to its rear-left station, board beside `^194 ^9 ^406`, and push toward positive local left. Geometry, walking access, all cardinal placements, NBT and pinned Bedrock block states have been checked. The automatic installer passed a headless Bedrock test on Classic Flat ground; **interactive ride playtesting remains outstanding**. Rebuild and reimport after source changes. See the [installation instructions, attraction plan, route, metrics and regeneration guide](docs/tidal_kingdom/README.md).

## Glacier Run Alpine Park

A snowy village opens onto a frozen lake below a summit observatory. The powered minecart circuit climbs through spruce woods, tunnels through blue ice, and drops 66 blocks to a trestle over the ice-boat loop. A separate glacier cave has a lit walk-through route and two entrances.

<p align="center">
  <img src="docs/glacier_run/overview.png" alt="Glacier Run's snowy alpine village, frozen lake, ridge-top observatory, and coaster trestle">
</p>

Import and activate **`packs/22_theme_park_glacier_run_alpine_park.mcpack` version 1.0.42**, close and reopen the world, then run `/function 22_theme_park_glacier_run_alpine_park` once. Stand at ground level in the Overworld at the front-center of the plot, face a cardinal direction and look horizontally. Reserve **224 wide × 192 deep × 91 high** blocks from `^-112 ^-2 ^24` through `^111 ^88 ^215`. Feet Y **-62 through 231** are supported, including Classic Flat Y -60. Keep **four ticking-area slots** free and back up the world or use a disposable one.

Wait for the completion message. Follow the station path to your right, place a plain minecart on the flat station rail, and push toward local right. Cross the central footbridge to reach the boat dock and follow the path on your left to the walk-through cave. Bring a plain boat for the blue-ice lane. The park places **606,593 non-air blocks** in **12 native structures** using a **40-command public loader** and **123 callback commands**. Rebuild and reimport after source changes. [Attraction map, coordinates, and regeneration instructions](docs/glacier_run/README.md)

## A.D. 2044: imported game box

A **295 wide x 87 deep x 360 high** static sculpture converted from `glb/ad2044.glb`. The photographed front, back, side lettering, worn edges and damaged cardboard are mapped to 39 vanilla block colors. Its 321,519 surface blocks surround an unfilled interior.

<p align="center">
  <img src="docs/ad2044/overview.png" alt="Generated Minecraft block preview of the A.D. 2044 game box, showing its front artwork and printed side">
</p>

Import and activate **`packs/19_ad2044.mcpack` version 1.0.32**, close/reopen the world, then run `/function 19_ad2044` once. Stand at ground level in the Overworld, facing a cardinal direction with a horizontal view, with feet at **Y -63 through -42**. Classic Flat ground at Y -60 works. The front-center observation origin is **32 blocks before the nearest surface**. Reserve `^-147 ^1 ^32` through `^147 ^360 ^118`; the lowest surface is one block above your feet. Back up first or use a disposable world.

Twenty sparse native structures are placed by a **39-command public loader and 198 callback commands**. Keep **three ticking-area slots free** and leave the saved origin/ground intact until completion. You may move after starting. Both plot areas must report loaded, followed by a 600-tick settle period and 60 block checks covering every asset. Temporary areas and the marker are removed automatically. A headless Bedrock 1.26.52.3 test at feet Y -60 verified all four facings, sample blocks in all 20 assets, busy reentry, failure cleanup and stale-area recovery; interactive player testing remains outstanding. The preview shows generated blocks. See the [placement, conversion details and validation report](docs/ad2044/README.md). Rebuild and reimport after changing packaged sources.

## Pink plush bird

Plush sculpture from `glb/pink_plush_bird.glb`: rounded white fleece, a pink face, purple eye rims, bright eye catchlights and hidden fill lighting beneath the head and around the body. Its proportions, wings, tail, webbed feet and care label follow the source model. The build contains **371,768 visible blocks and 18,806 invisible lights**; it places no explicit air blocks.

<p align="center">
  <img src="docs/pink_plush_bird/overview.png" alt="Generated Minecraft block preview of the plush bird, with a pink face, white fleece and bright eye highlights">
</p>

Import and activate **`packs/20_pink_plush_bird.mcpack` pack version 1.0.35**, close/reopen the world, then run `/function 20_pink_plush_bird` once. Stand at ground level in the Overworld, facing a cardinal direction with a horizontal view, at feet **Y -63 through -42**; Classic Flat Y -60 works. The front-center observation point is **32 blocks before the nearest block**. Reserve a clear **250 x 178 x 359-block** site, from `^-124 ^2 ^32` through `^125 ^360 ^209`. Back up first or use a disposable world.

The loader uses **24 structures, 40 public commands and 235 callback commands**, with **four free ticking-area slots** required. Leave the saved origin/ground intact until cleanup. It waits for all areas, settles for 600 ticks and checks 72 placed block samples. See the [placement bounds, conversion details, projections, exact metrics and runtime validation](docs/pink_plush_bird/README.md). Rebuild and reimport after packaged source changes.

## Redstone Flying Ship

Import and activate **`packs/23_redstone_flying_ship.mcpack` version 1.0.43**, then close and reopen the world. Stand at ground level facing the desired cardinal flight direction with a horizontal view and run `/function 23_redstone_flying_ship`. In the Overworld, use feet Y -63 through 313, including Classic Flat Y -60. Leave the space from `^-1 ^0 ^0` through `^3 ^6 ^10` clear and keep that width and headroom open along the flight path.

Climb the spruce steps on your left and hop onto the honey deck. Stand on the copper floor between the two copper guards at `^1 ^4 ^5`. Face forward from the front-left corner of that tile, look down past the left side of the front guard, and break the redstone block at `^2 ^3 ^7`. Stay between the guards during flight. The ship travels one way through clear, loaded chunks. Try it over flat ground in a disposable world first.

The docked ship measures **3 wide × 6 deep × 4 high** and starts four blocks ahead. The standalone function places **31 blocks in 42 commands**, including the boarding stair and removable launch block. Rebuild and reimport the pack after changing its source.

On Bedrock Dedicated Server 1.26.52.3 at Classic Flat feet Y -60, the ship stayed docked until launch and traveled 49 blocks in each cardinal direction with both assemblies and the stationary stairs intact. An armor stand on the guarded copper floor stayed aboard in all four runs. The standing-player check in the Bedrock client remains outstanding.

## Lantern Skies

![Lantern Skies from the entrance, with the jade dragon circling the seven-storey pagoda between two coasters](docs/lantern_skies/overview.png)

Walk through the lantern market to the lake, then climb the pagoda for a view of the dragon at eye level. The left path leads to a hedge maze, the Sun Wheel and Cloud Serpent. On the right, take a boat around the blue-ice orchard or ride Foxfire through the hills. The dragon, wheel, foxes and floating lanterns are static sculptures.

Import and activate `packs/24_theme_park_lantern_skies.mcpack` **1.0.44**, then close and reopen the world. Back up first or use a disposable world. Stand at ground level at the front-center approach in the Overworld, face a cardinal direction, look horizontally and run `/function 24_theme_park_lantern_skies` once. Reserve **640 × 450 × 177 blocks**, from `^-319 ^-4 ^32` to `^320 ^172 ^481`. This matches Tidal Kingdom's plot, with the entrance 32 blocks ahead. Feet Y **-60 through 147** work, including Classic Flat.

Keep **nine ticking-area slots** free. Leave the starting ground intact and wait for both stages to finish. The loader places **3,474,503 non-air blocks** in 80 structures with 46 public commands and 589 callback commands. Bring a plain minecart and start it away from the center of the park at either station. [Visitor map, ride coordinates and test results](docs/lantern_skies/README.md)

## Phoenix Awakening

![Voxel preview from the controls with the wing lights on](docs/phoenix/terrace.png)

From the terrace, watch light run up the temple stairs and across a **160-block wingspan**. The phoenix's eye lights up, 22 sticky pistons open the breastplate and eight dispensers fire in pairs. A Bedrock script times the redstone power. The bird itself stays still. The image is a voxel preview with simulated lighting.

Import and activate **`packs/25_phoenix_awakening.mcpack` version 1.0.45**, close and reopen the world, then run `/function 25_phoenix_awakening` once. Back up first or use a disposable world. Stand at ground level in the Overworld, face a cardinal direction and look horizontally. Reserve **192 wide × 144 deep × 140 high** from `^-96 ^-1 ^8` through `^95 ^138 ^151`. Feet Y **-63 through 181** work, including Classic Flat. Leave the starting ground intact and keep three ticking-area slots free during installation and two for playback.

Wait for the ready message and climb the front steps. Press the **button on gold** for one 15-second show or flip the **lever on emerald** for repeats. Turn it off to finish the current show. The eight launchers come stocked for 64 performances. [Viewing tips, refill locations and Bedrock test details](docs/phoenix/README.md)

## Steampunk Blimp

![Voxel preview of the blimp with cream panels, copper ribs and a suspended gondola](docs/blimp/overview.png)

**Back up your world first.** Flight permanently erases a tunnel **20 blocks wide and 29 high**, including any builds in the way. Before each step the script replaces blocks with air up to five blocks beyond the nose. Looking around does not change the route. Parking stops further clearing.

Import and activate **`packs/26_steampunk_blimp.mcpack` version 1.0.53**, enable cheats, then close and reopen the world. Build a fresh blimp on a clear site.

1. Stand on level ground in the Overworld, behind the tail, with feet Y **-60 through 291**. Face the flight direction and look horizontally. Keep `^-9 ^0 ^5` through `^10 ^28 ^39` clear for placement.
2. Run `/function 26_steampunk_blimp` once. The tail starts six blocks ahead. The blimp measures **18 wide × 34 long × 27 high**. Its keel is one block above your starting feet level.
3. In Creative mode, fly forward from behind the tail, two blocks left of center and six blocks above your starting level. Land on the left glass guard, then step right onto the glass floor at `^1 ^4 ^20`.
4. Look down at the **light blue glass guard in front**. Use it once with an empty hand to fly straight ahead. Release the control and stay in the cockpit. Use it again to park after the current step, then again to resume. Each step takes 24 game ticks under normal conditions.

The first cut runs from `^-9 ^0 ^40` through `^10 ^28 ^44`. The script only clears ahead of the nose. If the blimp stops, check for obstructions inside the hull, let the chunks load and use the helm again. A damaged or split ship stays locked until its blocks and pistons match the saved phase. Avoid breaking power blocks or adding trim during flight. Removing power can trigger a pull.

The standalone function places **1,653 moving blocks** in **1,532 commands**. The script pulses 74 pairs of pistons. The raised suspension and overhead backrest support leave the horizon open, and the drive sits under the helm so you can look down through the floor. The preview uses approximate lighting.

[Bedrock server tests](docs/blimp/bedrock_runtime_check.json) verified 50 blocks of flight in each cardinal direction at Classic Flat feet Y -60. The tests used loaded areas, an armor stand as the rider and simulated helm events. They checked tunnel boundaries, parking, recovery and rider retention. Live player boarding, controls and ride feel still need a client check. [Generator](tools/generate_blimp.py) · [Server test](tools/validate_blimp_bedrock.py)

## Inferno Crossing

![Voxel preview of the twin gatehouses and lava canyon](docs/inferno_crossing/overview.png)

Two **40 × 2** copper decks extend in opposite directions over an open lava canyon. Each of the 160 sticky pistons slides one tile out from under a side wall. A pair of ordinary pistons moves a redstone block between two positions to remember the last request from either bank.

1. Back up or use a disposable Overworld. Import and activate **`packs/27_inferno_crossing.mcpack` version 1.0.48** with cheats enabled, then close and reopen the world.
2. Stand on level ground at the front center, face a cardinal direction and look horizontally. Reserve **128 wide × 128 deep × 72 high**, from `^-64 ^-1 ^6` through `^63 ^70 ^133`. The installation replaces the entire box, including air. Feet Y must be between -63 and 249. Classic Flat at -60 works.
3. Leave three ticking-area slots free and run `/function 27_inferno_crossing` once. Wait for the ready message before climbing the stairs. The installer uses 42 public commands and 103 callback commands to place and check nine structures with 285,874 non-air blocks. It releases its temporary areas. You can deactivate this pack and reopen the world.
4. Press **emerald** to deploy. Wait for green above both portals. Amber means wait. The gates respond to the four end signals, which cannot verify individual tiles. Keep the whole crossing within simulation distance and leave the fence gates under redstone control. Allow a few seconds after motion stops for the controls to reset.
5. Press **red** on either bank to retract. Green goes dark and a wave of warning lights and note blocks starts. Leave immediately. The gates stay open briefly, then close before the floor withdraws. **There is no occupancy check or safety floor. Anyone left on a bridge can fall into lava and lose items.**

The installed mechanism uses only vanilla blocks. The [deck cutaway](docs/inferno_crossing/cutaway.png) illustrates six of the ten stages with the walls and roofs removed. [Bedrock server checks](docs/inferno_crossing/bedrock_runtime_check.json) cover all four orientations and two cycles with the pack removed. The headless tests used simulated button presses and temporary loaded areas. Real-player movement, audio and client chunk loading still need an in-game check.

[Generator](tools/generate_inferno.py) · [Server test](tools/validate_inferno_bedrock.py) · [Redstone layout](tools/inferno_circuit.py) · [Placement metrics](docs/inferno_crossing/metrics.json)

## The Mountain King

![Voxel projection of the approach and sentinels](docs/mountain_king/mountain.png)

Climb past the two gatekeepers and go around either side of the gold diamond at the top. Two torches mark a lever overlooking the chasm. Stand beside the lever, look across the bridge and use it once. Stay there for the performance. The orchestra is beneath you.

1. Use a disposable Classic Flat Overworld or back up first. Enable cheats, import and activate **`packs/28_mountain_king.mcpack` version 1.0.50** and reopen the world. Try 12 chunks of simulation distance and at least 16 chunks of render distance. These are suggested settings pending client tests.
2. Stand on level ground at the front center, face a cardinal direction and look horizontally. Reserve **384 wide x 320 deep x 240 high**, from `^-192 ^-4 ^24` through `^191 ^235 ^343`. The loader replaces terrain, including air. Feet Y must be -60 through 84. Leave nine ticking-area slots free.
3. Run `/function 28_mountain_king` once. Wait for the ready message before approaching. The loader checks 70 sample blocks across 35 structures and releases its temporary areas. The lever is at `^0 ^50 ^121` relative to the snapped start.
4. Save a copy before pulling the lever if you want to replay. The piston moves a redstone block into a permanent contact. The light stays on and there is **no reset**. Avoid the edges of the overlook and bridge.

![Projection of the final lighting from beside the pedestal](docs/mountain_king/hall.png)

The individual pack contains no audio files or scripts.

The three-voice arrangement follows the 88 bars of Grieg's [piano score](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1888) and [orchestral score](https://www.imslp.eu/files/imglnks/euimg/6/63/IMSLP893887-PMLP2533-grieg_peer_gynt_suite_no.1.pdf#page=26). The march climbs through three 24-bar statements. The spaced chord strikes, two short replies and drum roll lead to a final B at **2:01.2**, timed with the last lamps. The score spans 121.6 seconds at normal tick speed. Redstone quantizes the rhythm to tenths of a second.

**Upgrading from 1.0.49** requires placing the mountain again in a clear plot. Importing the update leaves existing note blocks and delays unchanged.

The installer uses 48 public commands and 295 callback commands to place 6,409,002 non-air blocks. After installation, vanilla redstone drives 1,117 tuned note blocks on five floors and 11,221 lamps at 547 modeled activation times. Both illustrations project the generated voxels with approximate light. The revised performance still needs in-game listening and timing checks.

[Generator](tools/generate_mountain_king.py) | [Score](tools/mountain_music.py) | [Wiring](tools/mountain_lights.py) | [Metrics](docs/mountain_king/metrics.json)

Run `python tools/generate_mountain_king.py --check` to validate the assets and compare their bytes, or omit `--check` to regenerate. Run `python tools/mountain_preview.py` to render both views with NumPy, SciPy and Pillow. Rebuild and reimport after changing packaged source. After packaging, `python tools/mountain_audio.py` compares the packed notes with the score.

## Fantasy Sky Galleon

![Red and gold sky galleon with an open bow and honey pilot station with a rear backstop](docs/galleon/overview.png)

The wooden bow slopes forward three blocks from the keel and tapers to a single block under the piston. Two honey blocks extend forward in a row. A third sits on the rear block as a backstop, leaving the view forward and down open.

**Use a disposable Creative world or back up first.** Flight permanently erases a tunnel **27 blocks wide and 40 high** up to ten blocks beyond the nose, including other builds. The first cut runs from `^-13 ^2 ^33` through `^13 ^41 ^42`. The ship clears snow layers blocking the hull or the honey drive, including when you resume. Sand or gravel can still fall in from above. The front and sides remain open and you can still slip off.

1. Import and activate `packs/29_fantasy_sky_galleon.mcpack` version **1.0.65**, enable cheats and reopen the world. A parked 1.0.63 or 1.0.64 ship needs no changes. To reuse a parked 1.0.62 ship, move the outermost honey block onto the honey block next to the piston.
2. Stand on level ground in the Overworld with feet Y **-60 through 278**, face a cardinal direction and look horizontally. Reserve `^-13 ^2 ^-32` through `^13 ^41 ^32` for placement.
3. Run `/function 29_fantasy_sky_galleon` once. The **25 wide x 65 long x 38 high** ship centers directly overhead. Its keel starts three blocks above your feet.
4. Fly around the side to the bow. Land on the lower front honey block at `^0 ^14 ^28`, 28 forward and 14 up from the start. Face forward with the raised honey behind your legs. Turn off Creative flight so your feet rest on the honey.
5. Look down and **use the honey with an empty hand**. Release the button and look around. Use the honey again to park after the current push or resume. If terrain stays unloaded, increase simulation distance and try again.

The standalone function places **4,984 blocks in 1,424 commands**. A single rear piston pushes the honey one block every six game ticks in steady flight (about 3.3 blocks per second at 20 TPS). Once the honey arrives, the script resets the piston and moves the shell. Only block physics carries the rider. The script checks for the pilot before each push and waits for another press after a world reload.

The [generator](tools/generate_galleon.py) checks clearance and all four headings. The [server test](tools/validate_galleon_bedrock.py) simulates pilot presence with chunks held loaded. The [results](docs/galleon/bedrock_runtime_check.json) cover the drive and ship. The server test does not measure rider grip, camera smoothness or natural chunk loading.

## The Mountain King, scripted edition

![Projection of the four guardians and the seated king from the overlook](docs/mountain_king_scripted/hall.png)

Build 30 keeps the mountain and carved gateway from build 28. Both sentinels stand on stepped stone bases that extend one block into the ground. A higher overlook faces a new hall. A narrow bridge descends over three tiers of galleries between the axe and hammer bearers. The king and sun light up on the last chord. These previews use generated voxels and approximate lighting.

1. **Back up first or use a disposable Classic Flat Overworld.** Import and activate `packs/30_mountain_king_scripted.mcpack` **1.0.67**, enable cheats and reopen the world. Keep the pack active for the show. No resource pack is needed.
2. Stand on level ground with feet Y **-60 through 84**, facing a cardinal direction with a horizontal view. The build starts 24 blocks ahead. Clear **384 wide × 320 deep × 240 high**, from `^-192 ^-4 ^24` through `^191 ^235 ^343`. The loader replaces terrain, including air.
3. Leave **nine ticking-area slots free** and run `/function 30_mountain_king_scripted` once. Wait for the ready message before climbing the stairs. Go around either end of the stone screen. The lever is at `^0 ^60 ^121` from the snapped start.
4. Keep **four slots free** during the show. Try 16 or more chunks of render distance, make sure note blocks are audible and remove Night Vision. Flip the lever once and stay next to it, looking across the bridge. The edge drops into the chasm.

Upgrading from 1.0.66 leaves blocks already placed in your world unchanged. For the new statue foundations, use the updated function on a clear site.

The music and lighting share a game clock. The closing chord lands at **2:12.6** at normal speed. A slow world can stretch the performance. If the world closes during playback, the script finishes lighting that mountain silently when the world reopens. The lights stay on and the lever cannot restart the show.

[Gate and statue foundations](docs/mountain_king_scripted/gate.png) · [Score](tools/king_score.py) · [Metrics](docs/mountain_king_scripted/metrics.json)

The installer places 6,262,968 non-air blocks in 30 structures using 49 public and 264 callback commands. It checks 60 samples before releasing the plot, including one inside each statue foundation. The controller schedules 1,622 sounds and 2,103 lighting positions. The arrangement follows the [1888 Peters orchestral score](https://www.imslp.eu/files/imglnks/euimg/6/63/IMSLP893887-PMLP2533-grieg_peer_gynt_suite_no.1.pdf#page=26) and the [1918 piano edition](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1888). Bars 74–88 include three pairs of strikes, two replies, a crescendo and a drum roll.

The [headless server checks](docs/mountain_king_scripted/bedrock_runtime_check.json) used an armor stand as the builder at feet Y -60 on Bedrock Dedicated Server 1.26.70.3. All four headings passed all 60 placement checks. In the full south-facing run, all 599 lights reserved for the finale switched on together. The [test harness](tools/validate_king_bedrock.py) simulates an interruption on the other headings. In a separate restart test on 1.0.66, the server stopped at tick 120 with 30 lights on. Reopening the same world brought the count to 2,103 and released the four show areas.

Run `python tools/generate_scripted_king.py --check --verify-bedrock` to validate the assets and catalogs. Omit `--check` to regenerate. Run `python tools/king_preview.py` with NumPy, SciPy, Pillow and Numba for the views. After packaging, `python tools/king_audio.py --bar 69 --render ending.mp3` uses ffmpeg to synthesize a timing preview from the packed notes. `node tools/test_king.mjs` checks the controller with simulated listeners, two installations, slot exhaustion and reloads. Client sound, brightness and viewing distance still need an in-game check.

## Placement and compatibility details

- The pack requires Bedrock 1.21.50 or newer. Its structure loaders use delayed scheduling, introduced in the [1.21.50 release](https://feedback.minecraft.net/hc/en-us/articles/32344904160397-Minecraft-Bedrock-Edition-1-21-50-The-Garden-Awakens).
- Public build functions automatically move the player to the center of their current block, level the view, and snap the yaw to the closest cardinal direction before placing anything. Stand on the ground block that should be the documented origin and face broadly toward the intended north, south, east, or west build direction before running a function.
- The snap removes fractional-position, yaw, and pitch drift that can skew large caret-relative builds. Exact diagonal ties resolve consistently to one of the two neighboring cardinal directions.
- Run public functions as a player. Internal functions whose names begin with `_` are scheduled callbacks and must not be invoked manually.
- LLMs sometimes confuse Bedrock and Java assets or command syntax. After generation, tell the LLM to check that the function uses only resources supported by the Minecraft version you want.
- Generated functions can place many blocks at once. Test new blueprints in a disposable world or make a backup before running them in a world you care about.

## Building the pack

On Windows, double-click `build_ai_minecraft_pack.bat` or run it from a terminal:

```bat
build_ai_minecraft_pack.bat
```

The script uses Windows PowerShell to create:

- `packs/<public_function_name>.mcpack`: one pack per build, such as `packs/2_theme_park_ferris_wheel.mcpack`. Import the pack for the build you want. Each contains its public function and any required internal callbacks and structure assets. The clearing utility, Phoenix Awakening, Steampunk Blimp, Fantasy Sky Galleon and the scripted Mountain King each include their own scripts and Script API module. Other individual packs remain data-only.
- `ai-minecraft-builds.mcpack` at the repository root: the complete collection, kept for debugging. Its script entry imports all five controllers.

Individual packs have distinct, stable pack identities so they can be imported separately. Their versions and minimum Minecraft version come from `src/manifest.json`. Function commands remain the same as in the catalog above.

The packager validates dependencies before replacing output, replaces existing generated packs, and removes obsolete numbered packs from `packs/` after a successful run. Generated archives are ignored by Git. Rebuild and reimport the relevant pack after changing its source.
