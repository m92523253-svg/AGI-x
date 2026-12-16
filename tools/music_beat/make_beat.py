#!/usr/bin/env python3
"""OBSIDIAN TRAP — procedural modern rap beat generator.

Creates an original instrumental WAV, individual stems, and a MIDI arrangement.
No samples, lyrics, or melodies are taken from the reference recording.

Default musical direction uses only broad measured traits from the user's
reference: about 96 BPM, E-minor tonal colour, soulful keys and cinematic space.

Usage:
  python make_beat.py
  python make_beat.py --bpm 96 --key E --out render
  python make_beat.py --bars 52 --seed 27

Requirements: numpy, scipy, soundfile
"""
from __future__ import annotations
import argparse, math, random, struct, wave
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 22050
BPM_DEFAULT = 96.0
KEY_DEFAULT = "E"
ROOTS = {"C":0,"C#":1,"D":2,"D#":3,"E":4,"F":5,"F#":6,"G":7,"G#":8,"A":9,"A#":10,"B":11}
SCALE = [0,2,3,5,7,8,10]  # natural minor
CHORDS = [
    ("Em", [0,3,7], 40), ("C", [0,4,7], 36),
    ("G", [0,4,7], 43), ("D", [0,4,7], 38)
]
SECTIONS = [("intro",4),("hook",8),("verse",16),("hook",8),("bridge",4),("final_hook",8),("outro",4)]

def midi_hz(note):
    return 440.0 * (2.0 ** ((note - 69) / 12.0))

def pan_stereo(mono, pan=0.0):
    pan = max(-1.0, min(1.0, pan))
    angle = (pan + 1.0) * math.pi / 4.0
    return np.column_stack((mono * math.cos(angle), mono * math.sin(angle))).astype(np.float32)

def add_event(track, start, signal, gain=1.0, pan=0.0):
    i = max(0, int(start * SR))
    if i >= len(track): return
    n = min(len(signal), len(track) - i)
    if n <= 0: return
    angle = (max(-1,min(1,pan))+1)*math.pi/4
    track[i:i+n,0] += signal[:n] * gain * math.cos(angle)
    track[i:i+n,1] += signal[:n] * gain * math.sin(angle)

def env_exp(n, decay):
    t = np.arange(n, dtype=np.float32) / SR
    return np.exp(-t / max(0.001, decay)).astype(np.float32)

def kick(rng, length=0.48):
    n=int(SR*length); t=np.arange(n,dtype=np.float32)/SR
    freq=42 + 105*np.exp(-t*28)
    phase=2*np.pi*np.cumsum(freq)/SR
    body=np.sin(phase)*np.exp(-t*9)
    click=rng.normal(0,1,n).astype(np.float32)*np.exp(-t*100)*0.10
    return np.tanh((body+click)*1.8).astype(np.float32)

def snare(rng, length=0.32):
    n=int(SR*length); t=np.arange(n,dtype=np.float32)/SR
    noise=rng.normal(0,1,n).astype(np.float32)
    hp=sosfilt(butter(3, 1200, btype="highpass", fs=SR, output="sos"),noise)
    tone=np.sin(2*np.pi*185*t)*np.exp(-t*22)*0.30
    return (hp*np.exp(-t*19)*0.48+tone).astype(np.float32)

def clap(rng, length=0.22):
    n=int(SR*length); t=np.arange(n,dtype=np.float32)/SR
    noise=rng.normal(0,1,n).astype(np.float32)
    hp=sosfilt(butter(2, 1500, btype="highpass", fs=SR, output="sos"),noise)
    bursts=np.zeros(n,dtype=np.float32)
    for delay,amp in [(0,.75),(.012,.5),(.027,.32)]:
        k=int(delay*SR)
        if k<n: bursts[k:] += amp*hp[:n-k]*np.exp(-np.arange(n-k)/SR*38)
    return bursts.astype(np.float32)

def hat(rng, length=0.10, open_hat=False):
    n=int(SR*length); t=np.arange(n,dtype=np.float32)/SR
    noise=rng.normal(0,1,n).astype(np.float32)
    hp=sosfilt(butter(3, 7200, btype="highpass", fs=SR, output="sos"),noise)
    decay=4.5 if open_hat else 42.0
    return (hp*np.exp(-t*decay)*0.23).astype(np.float32)

def bass_note(note, duration, glide_to=None, drive=1.7):
    n=max(1,int(SR*duration)); t=np.arange(n,dtype=np.float32)/SR
    f0=midi_hz(note)
    if glide_to is None: freq=np.full(n,f0,dtype=np.float32)
    else:
        f1=midi_hz(glide_to)
        freq=f1+(f0-f1)*np.exp(-t*13)
    phase=2*np.pi*np.cumsum(freq)/SR
    fundamental=np.sin(phase)
    sub=np.sin(phase*0.5)*0.25
    harmonics=np.sin(phase*2)*0.18
    attack=np.minimum(1,np.arange(n,dtype=np.float32)/(SR*.008))
    release=np.ones(n,dtype=np.float32)
    tail=int(SR*.10)
    if n>tail: release[-tail:]=np.linspace(1,0,tail)
    return (np.tanh((fundamental+sub+harmonics)*drive)*attack*release).astype(np.float32)

def pluck(note, duration=0.55, bright=0.55):
    n=max(1,int(SR*duration)); t=np.arange(n,dtype=np.float32)/SR
    f=midi_hz(note); phase=2*np.pi*f*t
    sig=(np.sin(phase)+bright*.35*np.sin(2*phase)+.15*np.sin(3*phase))
    env=(1-np.exp(-t*90))*np.exp(-t*5.8)
    return (sig*env).astype(np.float32)

def piano_note(note, duration=1.4):
    n=int(SR*duration); t=np.arange(n,dtype=np.float32)/SR
    f=midi_hz(note); phase=2*np.pi*f*t
    sig=(np.sin(phase)+.45*np.sin(2.01*phase)+.18*np.sin(3.98*phase)+.08*np.sin(6.1*phase))
    env=(1-np.exp(-t*42))*np.exp(-t*2.4)
    return (sig*env).astype(np.float32)

def pad_chord(notes, duration):
    n=int(SR*duration); t=np.arange(n,dtype=np.float32)/SR
    out=np.zeros(n,dtype=np.float32)
    for note in notes:
        f=midi_hz(note)
        out += np.sin(2*np.pi*f*t)+.22*np.sin(2*np.pi*f*2.01*t)
    out /= max(1,len(notes))
    fade=np.minimum(1,t*2.2)*np.minimum(1,(duration-t)*1.8)
    wobble=1+0.012*np.sin(2*np.pi*.23*t)
    return (out*fade*wobble).astype(np.float32)

def add_reverb(track, amount=0.16):
    # lightweight stereo delay network; no external impulse-response samples
    wet=track.copy()
    for delay,feedback,swap in [(0.19,.22,True),(.31,.14,False),(.43,.09,True)]:
        d=int(delay*SR)
        if d<len(track):
            if swap:
                wet[d:,0] += track[:-d,1]*feedback
                wet[d:,1] += track[:-d,0]*feedback
            else:
                wet[d:] += track[:-d]*feedback
    track += wet*amount

def midi_varlen(value):
    value=max(0,int(value)); buffer=value&0x7F
    out=[]
    while value >> 7:
        buffer <<= 8
        buffer |= ((value & 0x7F) | 0x80)
        value >>= 7
    while True:
        out.append(buffer&0xFF)
        if buffer&0x80: buffer >>= 8
        else: break
    return bytes(out)

def write_midi(path, events, bpm):
    # events: (seconds, status, note, velocity, channel)
    ppq=480; ticks_per_sec=ppq*bpm/60
    tracks=[]
    tempo=int(60_000_000/bpm)
    meta=b"\x00\xff\x51\x03"+tempo.to_bytes(3,"big")
    for channel in range(5):
        ev=[]
        if channel==0: ev.append((0,meta))
        for sec,status,note,vel,ch in events:
            if ch==channel:
                tick=int(sec*ticks_per_sec)
                ev.append((tick,bytes([status|channel,note,vel])))
        ev.sort(key=lambda x:x[0])
        data=bytearray(); last=0
        for tick,msg in ev:
            data.extend(midi_varlen(tick-last)); data.extend(msg); last=tick
        data.extend(b"\x00\xff\x2f\x00")
        tracks.append(b"MTrk"+struct.pack(">I",len(data))+data)
    header=b"MThd"+struct.pack(">IHHH",6,1,len(tracks),ppq)
    path.write_bytes(header+b"".join(tracks))

def render(args):
    rng=np.random.default_rng(args.seed); random.seed(args.seed)
    bpm=args.bpm; beat=60.0/bpm; bar=beat*4
    root=ROOTS[args.key.upper()]
    sections=SECTIONS
    total_bars=sum(n for _,n in sections) if args.bars is None else args.bars
    duration=total_bars*bar
    length=int(math.ceil(duration*SR))
    tracks={name:np.zeros((length,2),dtype=np.float32)
            for name in ("drums","bass","keys","lead","atmosphere")}
    midi_events=[]
    kick_samp=kick(rng); snare_samp=snare(rng); clap_samp=clap(rng)
    closed=hat(rng); opened=hat(rng,.42,True)
    chord_names=["Em","C","G","D"]
    chord_specs=[]
    for name,intervals,bass_midi in CHORDS:
        chord_specs.append((name,[bass_midi+12+(root-4)+i for i in intervals],bass_midi+(root-4)))
    bar_index=0
    section_at={}
    for name,count in sections:
        for _ in range(count):
            section_at[bar_index]=name; bar_index+=1
    if args.bars is not None:
        section_at={i:("hook" if 4<=i<12 or 32<=i<40 else "verse") for i in range(total_bars)}
        section_at[0]="intro"; section_at[total_bars-1]="outro"
    for b in range(total_bars):
        section=section_at.get(b,"verse")
        start=b*bar
        chord_idx=(b//2)%4
        chord_name,chord_notes,bass_root=chord_specs[chord_idx]
        # Pads sustain the harmonic bed; thinner in verse, wide in hooks.
        pad=pad_chord(chord_notes,duration=bar*0.96)
        pad_gain={"intro":.16,"hook":.22,"verse":.105,"bridge":.19,"final_hook":.25,"outro":.12}.get(section,.15)
        add_event(tracks["atmosphere"],start,pad,pad_gain,pan=-.05)
        # Soulful, syncopated piano chord stabs.
        if section!="outro" or b%2==0:
            for beat_idx in ([0,2.5] if section in ("hook","final_hook") else [0,2.75]):
                t=start+beat_idx*beat
                for j,note in enumerate(chord_notes):
                    sig=piano_note(note+12,duration=1.15)
                    add_event(tracks["keys"],t,sig,.105,pan=(-.22 if j%2==0 else .22))
                    midi_events.extend([(t,0x90,note+12,76,2),(t+1.1,0x80,note+12,0,2)])
        # Melodic motif in E-minor scale, with variation at section endings.
        motif=[0,3,7,10,7,3,2,0, 7,10,12,10,7,5,3,2]
        if section in ("hook","final_hook"):
            steps=[0,3,7,10,7,3,2,7]
            step_len=.5
        elif section=="bridge":
            steps=[7,10,12,14,12,10,7,5]
            step_len=.5
        else:
            steps=motif
            step_len=.25
        if section not in ("intro","outro") or b in (2,total_bars-2):
            for k,degree in enumerate(steps):
                if section=="verse" and k%4==3 and b%2: continue
                semitone=SCALE[degree%7]+12*(degree//7)
                note=root+60+semitone
                t=start+k*step_len*beat
                sig=pluck(note,duration=.38 if step_len<.4 else .62)
                add_event(tracks["lead"],t,sig,.14 if section in ("hook","final_hook") else .105,
                          pan=.18 if k%2 else -.18)
                midi_events.extend([(t,0x90,note,82,3),(t+.34,0x80,note,0,3)])
        # Trap drums: halftime snare/clap on beat 3, kick syncopation, hats with rolls.
        if section not in ("intro","outro"):
            if section=="bridge":
                kick_beats=[0,2.5]; snare_beats=[2]
            else:
                kick_beats=[0,1.5,2.75] if b%2==0 else [0,2,3.25]
                if section in ("hook","final_hook"): kick_beats += [3.5]
                snare_beats=[2]
            for beat_pos in kick_beats:
                t=start+beat_pos*beat
                add_event(tracks["drums"],t,kick_samp,.9,0)
                midi_events.extend([(t,0x99,36,112,0),(t+.12,0x89,36,0,0)])
            for beat_pos in snare_beats:
                t=start+beat_pos*beat
                add_event(tracks["drums"],t,snare_samp,.64,0)
                add_event(tracks["drums"],t+.012,clap_samp,.42,0)
                midi_events.extend([(t,0x99,38,104,0),(t+.15,0x89,38,0,0)])
            # eighth-note hats plus 16th-note rolls at selected bar endings
            for eighth in range(8):
                t=start+eighth*.5*beat
                if section=="verse" and eighth in (3,7) and b%2: continue
                add_event(tracks["drums"],t,closed,.25,pan=(-.28 if eighth%2 else .28))
                midi_events.extend([(t,0x99,42,65,0),(t+.045,0x89,42,0,0)])
            if b%4==3 or section in ("hook","final_hook") and b%2==1:
                for j in range(4):
                    t=start+3.5*beat+j*.125*beat
                    add_event(tracks["drums"],t,closed,.18,pan=.25)
            if b%4==3:
                add_event(tracks["drums"],start+3.5*beat,opened,.24,pan=-.2)
        # Deep 808 roots, octave movement and occasional end-of-bar slides.
        if section not in ("intro","outro","bridge"):
            note=bass_root
            bass_events=[(0,.95,None),(2.5,.65,None)]
            if section in ("hook","final_hook"): bass_events.append((3.5,.45,note+7))
            for beat_pos,dur,glide in bass_events:
                t=start+beat_pos*beat
                sig=bass_note(note,dur*beat,glide)
                add_event(tracks["bass"],t,sig,.48,0)
                midi_events.extend([(t,0x90,note,112,1),(t+dur*beat,0x80,note,0,1)])
    # Build a little stereo width and ambience without obscuring the centre.
    add_reverb(tracks["keys"],.14); add_reverb(tracks["lead"],.19)
    add_reverb(tracks["atmosphere"],.23)
    # Kick-triggered ducking on bass and pad for modern low-end separation.
    duck=np.ones(length,dtype=np.float32)
    for b in range(total_bars):
        section=section_at.get(b,"verse")
        if section in ("intro","outro","bridge"): continue
        for beat_pos in ([0,1.5,2.75] if b%2==0 else [0,2,3.25]):
            i=int((b*bar+beat_pos*beat)*SR); n=min(int(.22*SR),length-i)
            if n>0: duck[i:i+n]=np.minimum(duck[i:i+n],np.linspace(.48,1,n,dtype=np.float32))
    tracks["bass"]*=duck[:,None]
    tracks["atmosphere"]*= (0.78+0.22*duck)[:,None]
    mix=sum(tracks.values())
    # Soft clip / limiter, then normalize to conservative headroom.
    mix=np.tanh(mix*1.22)
    peak=float(np.max(np.abs(mix))) if mix.size else 0.0
    if peak>0: mix*=0.94/peak
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    sf.write(out/"obsidian_trap_full_mix.wav",mix,SR,subtype="PCM_16")
    for name,data in tracks.items():
        peak=float(np.max(np.abs(data))) if data.size else 0
        stem=np.tanh(data*1.2)
        if peak>0: stem*=min(1.0,.90/max(float(np.max(np.abs(stem))),1e-9))
        sf.write(out/f"stem_{name}.wav",stem,SR,subtype="PCM_16")
    write_midi(out/"obsidian_trap_arrangement.mid",midi_events,bpm)
    minutes=duration/60
    (out/"README_RENDER.txt").write_text(
        "OBSIDIAN TRAP — original procedural instrumental\\n"
        f"Tempo: {bpm:.2f} BPM | Key centre: {args.key} minor | Bars: {total_bars}\\n"
        f"Duration: {minutes:.2f} minutes | Sample rate: {SR} Hz | Seed: {args.seed}\\n"
        "Files: full mix WAV, five stems, MIDI arrangement.\\n"
        "All instruments are synthesized from code; no reference audio samples are embedded.\\n",
        encoding="utf-8")
    print(f"Rendered {duration:.1f}s ({minutes:.2f} min) at {bpm:.2f} BPM in {args.key} minor")
    print(f"Output: {out.resolve()}")
    return 0

def main():
    p=argparse.ArgumentParser(description="Render an original modern rap/trap instrumental.")
    p.add_argument("--bpm",type=float,default=BPM_DEFAULT)
    p.add_argument("--key",default=KEY_DEFAULT,choices=list(ROOTS))
    p.add_argument("--bars",type=int,default=None)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--out",default="render")
    a=p.parse_args()
    if not 55<=a.bpm<=180: p.error("--bpm must be between 55 and 180")
    if a.bars is not None and not 4<=a.bars<=128: p.error("--bars must be 4..128")
    render(a)

if __name__=="__main__": main()
