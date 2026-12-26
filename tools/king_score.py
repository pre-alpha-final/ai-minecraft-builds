'''Grieg Op.46 IV, reduction for scripted vanilla instruments.

Public domain sources: Peters 7188 (1888), pp.22–37, and The University
Society piano edition (1918, Mutopia 1888). Bar 1 includes the fermata.
Pitch numbers are MIDI notes. The clock rounds absolute onsets, never delays.
'''
from collections import defaultdict
from itertools import accumulate
from mountain_music import MINOR, DOMINANT, LEAP, CADENCE, CLOSE

# Nominal untransposed samples, F sharp in the instrument's own octave.
ROOT = dict(bass=42, guitar=54, harp=66, flute=78, pling=66, bd=42, hat=66)
BPM = [100] + [138]*24 + [138 + (b-26)*.55 for b in range(26, 50)]
BPM += [154 + (b-50)*1.8 + max(0, b-65)*2 for b in range(50, 74)] + [216]*15
START = list(accumulate((4800/b for b in BPM), initial=0))
assert len(START) == 89


def tick(bar, beat=0):
    return round(START[bar-1] + beat*1200/BPM[bar-1])


FINAL = tick(88, 1)
STRIKES = (74, 75, 78, 79, 82, 83)


def performance():
    events = defaultdict(list)

    def play(time, sound, midi, level):
        assert abs(midi-ROOT[sound]) <= 12, (time, sound, midi)
        events[time].append([sound, midi, round(level, 3)])

    def lead(time, midi, level):
        instrument = 'bass' if midi < 42 else 'guitar' if midi < 54 else 'harp' if midi < 66 else 'flute'
        play(time, instrument, midi, level)

    play(0, 'guitar', 54, .38)
    play(0, 'bass', 42, .3)
    for bar in range(2, 74):
        section, n = divmod(bar-2, 24)
        middle = 8 <= n < 16
        raised = section == 2 and n >= 12 and middle
        if middle:
            # F sharp major. The later chromatic bass raises D and E.
            d = 20 + raised
            tune = DOMINANT if n%2 == 0 else (d,16,d,None,19,16,19,None)
            if n%4 == 3:
                tune = tune[:5] + (None,)*3
        else:
            tune = CLOSE if n == 23 and section else MINOR[n%4]
        octave = (0, 12, 24)[section] + (12 if section == 0 and n%8 >= 4 else 0)
        volume = .36 + .006*(bar-2) + (.11 if section == 2 else 0)
        for i, p in enumerate(tune):
            time = tick(bar, i/2)
            if p is not None:
                midi = 42 + octave + p
                lead(time, midi, volume*(1.1 if i in (0,4) else 1))
                if section == 2:
                    play(time, 'harp', midi-12, volume*.55)
                elif section == 0 and n%8 < 4:
                    play(time, 'bass', midi-12, volume*.5)
            if middle:
                root, fifth = (38+raised,46) if n%2 and i<4 else (42,49)
            else:
                root, fifth = (38,45) if n in (3,7,19) else (35,42)
            # Pizzicato, then offbeat turns and finally running octaves.
            if section < 2 and n >= 22 and i%2 == 0:
                walk = (35,47,45,43,42,40,38 if section else 37,37 if section else 35)
                play(time, 'bass', walk[4*(n-22)+i//2], volume*.76)
            elif section == 2:
                line = (35,45,43,42)
                if middle:
                    line = (38+raised,49,50+raised,52+raised) if n%2 and i<4 else (42,52+raised,50+raised,49)
                elif root == 38:
                    line = (38,49,47,45)
                play(time, 'bass', line[i%4], volume*(.67 if i%4 == 0 else .44))
                if i%4 == 0:
                    play(time, 'bd', 40, .32)
                if i%4 == 2:
                    play(time, 'guitar', fifth+12, .37)
                    play(time, 'hat', 63, .18)
            elif i%2 == 0:
                if section == 0 or i%4 == 0:
                    play(time, 'bass', root if i%4 == 0 else fifth, volume*.66)
                else:
                    third = (46 if middle else 45 if root == 38 else
                             (49 if i == 2 else 48) if n%4 == 1 else 50)
                    play(time, 'guitar', third+12, volume*.4)
                    for j, step in enumerate((0,-1,0)):
                        play(tick(bar, i/2+j/4), 'guitar', fifth+12+step, volume*.31)

    # Rehearsal D. Low downbeat, three grace notes into beat two, then silence.
    def stab(bar, beat, level):
        time = tick(bar, beat)
        for offset in (-3,-2,-1):
            play(time+offset, 'harp', 71+offset, level*.48)
        for sound, pitch, gain in [('flute',83,1), ('harp',71,.9), ('guitar',62,.67),
                                   ('bass',47,.76), ('hat',61,.56), ('bd',42,.78)]:
            play(time, sound, pitch, level*gain)
        if bar != 88:
            play(time, 'harp', 65, level*.4)
            play(time, 'guitar', 56, level*.4)
        else:
            play(time, 'pling', 71, .82)
            play(time, 'harp', 66, .64)

    for bar in (*STRIKES, 84, 88):
        play(tick(bar), 'bass', 35, .97)
        play(tick(bar), 'bd', 38, .85)
        if bar != 84:
            stab(bar, 1, 1)
    for first in (76, 80):
        for j, phrase in enumerate((LEAP, CADENCE)):
            for i, pitch in enumerate(phrase):
                t = tick(first+j, i/2)
                if pitch is not None:
                    play(t, 'harp', 54+pitch, .61+.035*i)
                    if first == 80:
                        play(t, 'flute', 66+pitch, .55)
                if i%2 == 0:
                    play(t, 'bass', ((43,50,42,50),(30,49,35,47))[j][i//2], .49)
    for i in range(7):
        stab(84+(i+1)//4, (i+1)%4, .28+.1*i)
    for i in range(24):
        t = tick(86+i//8 if i<8 else 87, 2+i/4 if i<8 else (i-8)/4)
        play(t, 'bd', 39+i%2, .14+.033*i)
        play(t, 'bass', 35+12*(i%2), .1+.023*i)
    assert max(events) == FINAL
    for bar in STRIKES:
        assert not any(tick(bar,2) <= t < tick(bar+1) for t in events)
    return dict(sorted(events.items()))
