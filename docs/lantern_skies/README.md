# Lantern Skies

![A jade dragon, its pearl and the pagoda, rendered from the generated blocks](dragon.png)

## Install

1. Back up your world or use a disposable Classic Flat world with cheats enabled. Import and activate `packs/24_theme_park_lantern_skies.mcpack` version **1.0.44**, then close and reopen the world.
2. Stand on level ground in the Overworld at the front-center observation point. Face a cardinal direction and look horizontally. Feet Y **-60 through 147** are supported. Reserve **640 wide × 450 deep × 177 high**, from `^-319 ^-4 ^32` through `^320 ^172 ^481`. This replaces the foundation down to four blocks below your feet.
3. Keep **nine ticking-area slots** free and run `/function 24_theme_park_lantern_skies` once. The function centers you on the starting block and snaps your view. Keep the world running and leave the starting ground and temporary anchor intact until both stages finish. If loading fails, previously placed blocks remain.

## Walk the grounds

![Top-down visitor map with both rail routes and the ice loop](route.png)

All directions are from the entrance looking into the park. The coordinates below are relative to the **original** observation point in left, up, forward order.

- **Straight ahead** — Cross the market and follow the red gates to the pagoda. The stair begins just inside the front door, beside the illuminated core. Each full turn climbs one storey. Step onto the fifth-floor balcony for a view of the dragon's face. The path beyond the lake ends at the bell shrine.
- **Left** — Enter the hedge maze near `^124 ^1 ^89` and find the far gate below the Sun Wheel. Continue toward the left fox and climb the broad station steps. Place a plain minecart at `^186 ^7 ^231`, get in and push left.
- **Right** — Take a plain boat through the opening at the orchard and start on the blue ice near `^-129 ^1 ^105`. Follow the loop in either direction. For Foxfire, climb the station steps behind the orchard. Place your cart at `^-186 ^7 ^231` and push right.

The two minecart loops use powered rails and have no automatic station stop. The dragon, wheel, foxes, floating lanterns and bell are static. The market, maze, causeways and pagoda are walkable.

| Circuit | Rail height above origin | Curves | Climbs / drops of at least 20 blocks | Biggest descent | Crossings |
| --- | --- | --- | --- | --- | --- |
| Cloud Serpent | 7–118 | 12 | 5 / 6 | 102 | 3 |
| Foxfire | 7–98 | 14 | 5 / 5 | 88 | 6 |

The longest descents include level transitions at structure boundaries. The closest crossing has eight blocks of vertical separation. Each circuit occupies one installation stage.

![Entrance view of the complete park](overview.png)

## Generation and validation

The generator uses Python with NumPy, SciPy and Pillow. Map labels use the Windows Arial fonts. Run from the repository root.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python tools/generate_lantern_skies.py --verify-bedrock
python tools/generate_lantern_skies.py --check
powershell -NoProfile -ExecutionPolicy Bypass -File tools/package_builds.ps1
```

The park contains **3,474,503 non-air blocks** and 1,124,451 explicit air cells. Three exact cuboid passes needed 145,860, 150,737 and 147,497 placements. The packaged build uses 80 native structures, 46 public commands and 589 callback commands. The two halves each use eight preloads plus one saved origin. Each stage waits for all eight areas, places its 40 structures, waits 600 ticks and checks one block per region. A two-tick delay separates area removal from reuse.

The generator compares decoded NBT against the source cells, verifies cardinal placement and rail states, checks basin containment and ride clearance, and tests walking access to 27 destinations. The palette check uses [Mojang's 1.21.50 catalog](https://github.com/Mojang/bedrock-samples/blob/v1.21.50.7/metadata/vanilladata_modules/mojang-blocks.json). See [bounds, ride measurements and asset samples](metrics.json).

On Bedrock Dedicated Server **1.26.70.3**, an armor stand substituted for the player in a test-only entry point. All four headings passed at Classic Flat feet Y -60, including both stages, 80 placement samples per run, all 3,050 rail types and directions, busy reentry, movement after startup and cleanup. The failure tests invoked the watchdog early. [Headless test report](bedrock_runtime_check.json)

In a separate south-facing test, both empty minecarts passed every turn and returned to their stations. The test kept the track regions loaded, started each cart against a temporary bumper and restored the station rail after launch.

To repeat the installation checks, run `python tools/validate_lantern_skies_bedrock.py --server PATH/bedrock_server.exe --flat-world PATH/TO/CLASSIC_FLAT_WORLD`. This creates a disposable server using only the source world's level.dat. Interactive player and boat testing remains outstanding. Rebuild and reimport after editing packaged sources.
