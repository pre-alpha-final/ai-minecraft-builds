# Phoenix Awakening

![Front view of the phoenix over the lava courts and terrace](overview.png)

These previews use the generated blocks with simulated lighting. They show the open chest and lit wings. The sky, lighting and camera are illustrative. The pictures omit firework particles.

## Install and watch

1. Back up the world or use a fresh Classic Flat world with cheats on. Import and activate **`packs/25_phoenix_awakening.mcpack` version 1.0.45** and reopen the world. Keep the pack active for the controls.
2. Stand on solid ground in the Overworld with feet at Y -63 through 181. Face a cardinal direction with a level view. The center of the approach begins eight blocks ahead. Clear **192 wide × 144 deep × 140 high**, from `^-96 ^-1 ^8` to `^95 ^138 ^151` in local left, up and forward coordinates. Keep the sky clear over both launch galleries.
3. With three free ticking-area slots, run `/function 25_phoenix_awakening` once. Leave the starting block intact. Wait for the ready message before using the terrace. Installation replaces surface blocks and includes real lava behind glass. A failed installation can leave partial geometry.
4. Climb the entry steps. Face the phoenix and look up slightly. Try a render distance of 12 chunks for the full outline. For the strongest contrast, visit at night. The show leaves the world's time and weather alone.

![Approximate view from the center of the terrace](terrace.png)

| Control | Location from the starting point | Result |
| --- | --- | --- |
| Stone button on gold, left | `^2 ^9 ^26` | Plays one show. Extra presses during the show are ignored. |
| Lever on emerald, right | `^-2 ^9 ^26` | Repeats until switched off. The current show finishes and the shutters close. |

Keep **two ticking-area slots** free for each running show. The controller loads just the approach and the bird during playback, then releases both areas. Turn the lever off before leaving to conserve rockets.

## Refill the launchers

Eight upward dispensers each start with 64 rockets. At one rocket per dispenser per performance, that covers 64 shows, about 16 minutes of continuous playback at 20 ticks per second. The lighting and pistons run with empty dispensers.

Switch off the lever and wait for the chest to close. Follow the center path past the terrace. At 65 blocks forward from the original starting point, turn onto either side gallery. Each launcher sits in a red plinth with gold trim. Load rockets crafted with firework stars for colored bursts. The supplied rockets use two gunpowder for flight duration.

| Gallery | Left offsets | Height | Forward |
| --- | --- | --- | --- |
| Left | 15, 19, 23, 27 | 12 | 67 |
| Right | -16, -20, -24, -28 | 12 | 67 |

## How it works

The generator sweeps curved feathers into three layers on each wing and traces 17 paired lighting zones across their front surfaces. The halo sits above and behind the crest to frame it from below. The profile has one visible eye. The wings stay fixed.

The installer snaps the player's facing, saves the location and waits for two plot areas. It checks 30 blocks across all nine structures and registers the controls before releasing its marker and three loading areas. The 415,552 non-air blocks and 22 explicit air cells took 27,002 cuboids in the best of six tested axis orders. The native loader uses 43 public commands and 111 across its two private callbacks.

The [controller](../../src/scripts/phoenix.js) uses stable `@minecraft/server` 1.16.0. It reads the button and lever, then switches obsidian sockets to redstone blocks behind real lamps, pistons and dispensers. The [generated coordinates](../../src/scripts/phoenix_cues.js) are local to the installed build. Keep the hardware and the blocks behind it intact.

| Approximate time | Cue |
| --- | --- |
| 0–3 seconds | The path and stairs light in sequence. The breastplate lights up. |
| 3–8 seconds | Waves travel from both shoulders to the wingtips. The eye lights up. |
| 8–12 seconds | Two vertical shutter panels retract. A second wave fills the wings as rockets launch in four pairs. |
| 12–15 seconds | The chest closes, the outer feathers darken first and the controls reset. |

## Regenerate and verify

Run from the repository root with Python, NumPy, Pillow and OpenCV. The optional catalog check fetches the pinned Mojang Bedrock 1.21.50 block definitions. Rebuild and reimport the pack after changing any packaged files.

```powershell
python tools/generate_phoenix.py --preview
python tools/generate_phoenix.py --check --verify-bedrock
python tools/cardinal_snap.py --check
.\build_ai_minecraft_pack.bat
```

[Measured geometry and material counts](metrics.json) include the complete placement boxes. Generation checks both NBT layers, palettes, inventory tags, every occupied coordinate in four rotations, power sockets, lava containment and the approach to both galleries.

To repeat the engine checks, provide a complete Bedrock Dedicated Server distribution and a Classic Flat world folder containing `level.dat`. The harness creates a disposable server and copies the world metadata. It leaves the original world untouched.

```powershell
python tools/validate_phoenix_bedrock.py --server PATH/bedrock_server.exe --flat-world PATH/TO/CLASSIC_FLAT_WORLD
```

Bedrock Dedicated Server 1.26.70.3 passed installation and playback at Classic Flat feet Y -60 facing south, west, north and east. Each installation checked 30 positions across nine assets. All 1,400 wing lamps lit, all 22 shutters opened and closed, and each stocked performance launched eight rockets. The south test also covered repeat mode, a midshow stop, empty dispensers and refilling. The test recorded 56 flights reaching 39–73 blocks above the starting ground. In a separate check after restarting the server, the east installation replayed without rebuilding and the stock dropped from 63 to 62 per launcher.

The [server report](bedrock_runtime_check.json) records the pack file hashes and observations. A test entry accepts an armor stand as the builder. Test instrumentation changes the physical controls' block states, records the actual lamp and shutter states and counts rocket entities and inventory changes. A player still needs to check the controls, framing and burst colors in a Bedrock client.
