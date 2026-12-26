'''Audit the packaged script score. Optional synthetic audition, no client samples.'''
import argparse
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import numpy as np
from king_score import FINAL, ROOT, STRIKES, performance, tick
from mountain_audio import tone, RATE, BASS, HARP, FLUTE, DRUM, LOW

PACK = Path(__file__).resolve().parents[1]/'packs/30_mountain_king_scripted.mcpack'


def unpack():
    with ZipFile(PACK) as pack:
        text = pack.read('scripts/king_show.js').decode()
    data = {}
    for entry in text.split('export const ')[1:]:
        name, value = entry.strip().rstrip(';').split(' = ',1)
        data[name] = json.loads(value)
    notes = {int(k):v for k,v in data['music'].items()}
    assert data['roots']==ROOT and notes==performance()
    assert data['finale']==max(notes)==max(map(int,data['lights']))==FINAL
    for bar in STRIKES:
        assert [t for t in notes if tick(bar)<=t<tick(bar+1)] == [
            tick(bar),*range(tick(bar,1)-3,tick(bar,1)+1)]
    for bar in (76,80):
        assert [notes[tick(bar+1,i/2)][0][1] for i in range(5)] == [70,66,70,73,71]
    assert sum(tick(86,2)<=t<tick(88) for t in notes)==24
    return notes


def render(notes, path, bar):
    out = np.zeros(RATE*(FINAL//20+2))
    rng = np.random.default_rng(1888)
    hat = rng.normal(0,.15,RATE)*np.exp(-45*np.arange(RATE)/RATE)
    for t, chord in notes.items():
        start = t*RATE//20
        for sound,midi,level in chord:
            voice = dict(bass=BASS, guitar=HARP, harp=HARP, flute=FLUTE, pling=HARP, bd=DRUM)
            if sound=='hat':
                wave = hat
            else:
                base = voice[sound]
                wave = tone(base,midi-LOW.get(base,30))
            out[start:start+RATE] += level*wave
    audio = np.tanh(.51*out[tick(bar)*RATE//20:])*.94
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(RATE),
                    '-ac','1','-i','pipe:0','-b:a','128k','-metadata',
                    'title=The Mountain King - simulated timing preview',str(path)],
                   input=audio.astype('<f4').tobytes(),check=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render',type=Path)
    parser.add_argument('--bar',type=int,choices=range(1,89),default=1)
    args = parser.parse_args()
    notes = unpack()
    print(len(notes),'attack times. Closing chord at',max(notes)/20,'seconds.')
    if args.render:
        render(notes,args.render,args.bar)
