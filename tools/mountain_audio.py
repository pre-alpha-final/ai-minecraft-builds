"""Decode the installed instrument from the individual archive and audition it.

The preview uses synthesized tones, not Minecraft samples or a game recording.
Run with --render to export an MP3 through ffmpeg, or without to check only.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import numpy as np

from generate_skyline_cyclone import read_payload
from mountain_music import BAR_TICKS, BASS, DRUM, FLUTE, HARP, events

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/mountain_king'
RATE = 32000
LOW = {BASS: 30, HARP: 54, FLUTE: 66}  # MIDI F#1, F#3 and F#4


def unpack():
    metrics = json.loads((DOC / 'metrics.json').read_bytes())
    tile, = [a for a in metrics['structures'] if a['notes']]
    with ZipFile(ROOT / 'packs/28_mountain_king.mcpack') as pack:
        data = pack.read(f"structures/ai_minecraft_builds/{tile['name']}.mcstructure")
    root, end = read_payload(data, 3, 10)
    assert end == len(data)
    blocks = root['structure']
    cells = np.array(blocks['block_indices'][0]).reshape(root['size'])
    palette = blocks['palette']['default']
    x0, y0, z0 = tile['low']

    def at(x, y, z):
        index = cells[x-x0, y-y0, z-z0]
        assert index >= 0
        return palette['block_palette'][index]

    notes = {}
    for key, entry in palette['block_position_data'].items():
        u, v, w = np.unravel_index(int(key), cells.shape)
        item = entry['block_entity_data']
        assert item['id'] == 'Music'
        x, y, z = x0+u, y0+v, z0+w
        assert at(x, y, z)['name'] == 'minecraft:noteblock'
        assert at(x, y+1, z)['name'] == 'minecraft:air'
        notes[x,y,z] = at(x,y-1,z)['name'].removeprefix('minecraft:'), item['note']

    # Read each physical repeater, then the three potential note positions
    # powered by its output. Time zero is the first attack after the latch.
    time = 0
    decoded = {}
    for n in range(640):
        floor, row = divmod(n//16, 8)
        d = (-1)**row
        x, y = d*(2*(n%16)-15), 25+4*floor
        z = 90+4*(row if floor%2==0 else 7-row)
        relay = at(x-d,y,z)
        if relay['name']!='minecraft:unpowered_repeater':
            break
        if n:
            time += relay['states']['repeater_delay'] + 1
        voices = tuple(notes.pop(pos, None) for pos in ((x,y,z-1),(x,y,z+1),(x,y+1,z)))
        if any(voices):
            decoded[time] = voices
    assert not notes and decoded == dict(events())
    assert max(decoded) == metrics['last_lamp_tick']
    assert sum(sum(bool(v) for v in group) for group in decoded.values()) == metrics['notes']
    return decoded


@lru_cache(None)
def tone(base, pitch):
    t = np.arange(RATE, dtype=float)/RATE
    if base == DRUM:
        sound = np.sin(2*np.pi*((50+pitch)*t+4*(1-np.exp(-43*t)))) * np.exp(-19*t)
        return .72*sound
    hz = 440*2**((LOW[base]+pitch-69)/12)
    wave = 2*np.pi*hz*t
    partials, decay = {BASS: ((1,.86,.54,.24,.14),10),
                       HARP: ((1,.33,.2,.11,.08),8),
                       FLUTE: ((1,.07,.12),9)}[base]
    sound = sum(a*np.sin((i+1)*wave)*np.exp(-(decay+4*i)*t) for i,a in enumerate(partials))
    return sound*(1-np.exp(-550*t))


def render(decoded):
    out = np.zeros(RATE*(max(decoded)//10+2))
    for tick, voices in decoded.items():
        start = tick*RATE//10
        for voice in voices:
            if voice:
                out[start:start+RATE] += tone(*voice)
    # A short early reflection and conservative limiting keep the attacks clear.
    out[1600:] += .095*out[:-1600]
    out = np.tanh(.53*out)*.94
    for name, first_bar in [('mountain_king',1),('finale',66)]:
        start = sum(BAR_TICKS[:first_bar-1])*RATE//10
        subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(RATE),
                        '-ac','1','-i','pipe:0','-b:a','128k','-metadata',
                        f'title=The Mountain King - synthesized preview from bar {first_bar}',
                        str(DOC/f'{name}.mp3')], input=out[start:].astype('<f4').tobytes(),check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render',action='store_true')
    sequence = unpack()
    print(len(sequence), 'attack times. Final chord at', max(sequence)/10, 'seconds.')
    if parser.parse_args().render:
        render(sequence)
