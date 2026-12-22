"""Grieg, Peer Gynt Suite No. 1, Op. 46 IV. Three-voice Bedrock reduction.

Bar numbers follow Grieg's piano score (Mutopia ID 1888, University Society
1918) and the orchestral score. Pitches are semitone offsets from F# in a
given instrument's register. None means no new attack, including ties.
"""
from inferno_circuit import DUST, S, N, block, diode

HARP, BASS, FLUTE, DRUM = 'white_concrete', 'oak_planks', 'clay', 'stone'
# Five floors, each with eight 16-step ranks. One repeater delays the next
# simultaneous group by 1..4 ticks, independently of the musical subdivision.
FLOORS = (25,29,33,37,41)

# The opening four bars recur at three different registers. The first pair
# of phrases lands on A natural. Only the coda uses the leading-tone answer.
RISE = (5,7,8,10,12,8,12,None)
CHROMATIC = (11,7,11,None,10,6,10,None)
LEAP = (5,7,8,10,12,8,12,17)
ANSWER = (15,12,8,12,15,None,None,None)
CLOSE = (17,12,8,12,17,None,5,None)
MINOR = (RISE,CHROMATIC,LEAP,ANSWER)
# F# G# A# B C# A# C#. The second statement brightens D to D#.
DOMINANT = (12,14,16,17,19,16,19,None)
MIDDLE = (
    DOMINANT,(20,16,20,None,19,16,19,None),
    DOMINANT,(20,16,20,None,19,None,None,None),
    DOMINANT,(21,16,21,None,19,16,19,None),
    DOMINANT,(21,16,21,None,19,None,None,None),
)
CYCLE = MINOR*2 + MIDDLE + MINOR + (RISE,CHROMATIC,LEAP,CLOSE)
CADENCE = (16,12,16,19,17,None,None,None)
# Preserve straight eighths in the opening. Shorten successive eight-bar
# groups from Piu vivo onwards. The last two bars are the roll and cutoff.
BAR_TICKS = (16,)*49 + (14,)*8 + (12,)*8 + (10,)*22 + (4,)
STRIKES = (74,76,80,82,86)


def melody_note(pitch, register):
    if register == 0:
        # The wooden bass stops at F#3. Hand the remaining notes to harp.
        return (BASS,pitch+12) if pitch<=12 else (HARP,pitch-12)
    return (HARP if register==1 else FLUTE,pitch)


def march(bar, i):
    """Eighth i in bars 2..73. Keep the tune in the first voice throughout."""
    section, local = divmod(bar-2,24)
    p = CYCLE[local][i]
    # Four-bar calls and higher answers. At the top of the flute range
    # keep the treble line intact and double below it instead of wrapping.
    register = min(2, section + (local//4)%2)
    lead = melody_note(p,register) if p is not None else None
    bass = accent = None
    # Alternating bass and fifth, changing to D on the A-natural answer.
    # In the middle, alternate the dominant with its D and D# responses.
    if 8<=local<16:
        root, fifth = 12,19
        if local%2 and i<4:
            root, fifth = (8 if local<12 else 9),16
    elif local in (3,7,19):
        root, fifth = 8,15
    else:
        root, fifth = 5,12
    if local==23:
        bass = (BASS,(17,15,13,12,10,8,7,5)[i])
    elif section==2 and local>=16:
        bass = (BASS,((8,19,17,15) if local==19 else (5,15,13,12))[i%4])
    elif i%2==0:
        bass = (BASS,root if i%4==0 else fifth)
    if section==1 and i%4==2:
        accent = (HARP,16 if 8<=local<16 else 8)
    if section==2:
        # Double the tune in octaves. Leave room for the beat on the top
        # block and keep the sustained bass in its own, lower register.
        if p is not None:
            accent = (HARP,p)
        if i%2==0:
            accent = (DRUM,5 if i%4==0 else 10)
    return lead,bass,accent


def events():
    """Absolute redstone ticks. The rests between orchestral hits are real."""
    t=0
    for bar,length in enumerate(BAR_TICKS,1):
        if bar==1:
            yield t, ((BASS,12),None,None)
        elif bar<=73 or bar in (78,79,84,85):
            for i in range(8):
                if bar<=73:
                    voices=march(bar,i)
                else:
                    # Twice the short, harmonically different answer of the
                    # coda. Leave beat four empty before the next tutti.
                    p=(LEAP if bar in (78,84) else CADENCE)[i]
                    if p is None:
                        continue
                    bass=(5,13,10,12) if bar in (78,84) else (0,0,5,5)
                    voices=((FLUTE,p),(BASS,bass[i//2]) if i%2==0 else None,(HARP,p))
                if any(voices):
                    yield t+(i*length+4)//8,voices
        elif bar in STRIKES:
            # A compact roll into the B minor tutti, followed by silence.
            yield t, ((FLUTE,5),(BASS,5),(HARP,8))
            yield t+1, ((HARP,12),(BASS,17),(DRUM,4))
        elif bar==87:
            # Timpani and bass drum crescendo into the final octave unison.
            for tick in range(length):
                yield t+tick, ((HARP,5) if tick>=6 else None,(BASS,5+12*(tick%2)),(DRUM,4+tick))
        elif bar==88:
            yield t, ((FLUTE,5),(BASS,5),(HARP,5))
        t+=length


def score():
    # Use one cell per eighth through bar 56. Compact the later rests
    # to leave the last attack almost directly under the listening spot.
    # An uncompressed score would require 704 cells on a 640-cell machine.
    attacks=dict(events())
    t=0
    for length in BAR_TICKS[:56]:
        for i in range(8):
            attacks.setdefault(t+(length*i+4)//8,(None,None,None))
        t+=length
    notes=sorted(attacks.items())
    for i,(time,voices) in enumerate(notes):
        end=notes[i+1][0] if i+1<len(notes) else sum(BAR_TICKS)
        assert end>time
        while time<end:
            dt=min(4,end-time)
            yield time,dt,voices
            time+=dt
            voices=(None,None,None)


def orchestra(t):
    wire,put=t.wire,t.part
    # Lever on top of a gold plinth. The normal piston leaves its load behind
    # even if the listener switches the lever off in the middle of the piece.
    put(0,50,121,block('lever',lever_direction='up_north_south',open_bit=False))
    put(0,49,121,'gold_block')
    put(0,48,121,block('piston',facing_direction=2))
    put(0,48,122,'polished_blackstone')
    put(0,48,123,'redstone_block')
    put(0,48,124,'air')
    put(0,47,124,DUST)
    put(0,46,124,'polished_blackstone')
    for s in (-1,1):
        for i in range(1,22):
            wire(i*s,47,124,diode((s,0)) if i in (1,12,18) else DUST)
    y=47
    for i in range(1,35):
        if y>25 and i not in (7,8,17,18,27,28):
            y-=1
        wire(-21,y,124-i,diode(N) if i in (7,17,27) else DUST)
    for x in range(-20,-16):
        wire(x,25,90)
    previous=1
    for n,(time,dt,voices) in enumerate(score()):
        assert n < 128*len(FLOORS), 'score exceeds the installed orchestra'
        layer,row=divmod(n//16,8)
        sign=1 if row%2==0 else -1
        z=90+4*(row if layer%2==0 else 7-row)
        y=FLOORS[layer]
        x=sign*(-15+2*(n%16))
        if n and n%16==0:
            end=-sign*17
            if row:
                wire(end+sign,y,z-4*(-1)**layer)
                for k in range(5):
                    wire(end,y,z-k*(-1)**layer)
            else:
                # A U-turn ascends four blocks beyond the end of the last row.
                out=1 if layer%2 else -1
                for a in (-16,-17):
                    wire(a,y-4,z)
                for i in range(1,5):
                    wire(-17,y-4+i,z+out*i)
                wire(-18,y,z+out*4)
                for i in range(5):
                    wire(-19,y,z+out*i)
                for a in (-18,-17):
                    wire(a,y,z)
        wire(x-sign,y,z,diode((sign,0),previous))
        previous=dt
        put(x,y,z,voices[2][0] if voices[2] else 'polished_blackstone')
        for v,(material,pitch) in enumerate(vv or (None,None) for vv in voices):
            if material is None:
                continue
            assert 0<=pitch<=24
            a,b=y+(v==2),z+(-1,1,0)[v]
            if v!=2:
                put(x,a-1,b,material)
            put(x,a,b,'noteblock')
            put(x,a+1,b,'air')
            t.notes[x,a,b]=(pitch,time,v)
    t.duration=time+dt
