# OBSIDIAN TRAP — Python beat generator

An original, fully procedural modern rap/trap instrumental generator. It writes a stereo master WAV, five individual WAV stems, and a MIDI arrangement.

## Creative direction

The default setting is 96 BPM in E minor, informed by broad, preliminary measurements of the user's reference track (roughly 95.7 BPM and an E-minor tonal-centre estimate). The generator does **not** sample, copy, or embed the reference recording. It creates new drums, 808 bass, piano chords, pluck motif and atmospheric pads using synthesis code.

## Render locally

Python 3.10+:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python make_beat.py --out render

Optional controls:

    python make_beat.py --bpm 98 --key E --seed 27 --out render
    python make_beat.py --bars 32 --out render

## Output

- obsidian_trap_full_mix.wav — stereo master
- stem_drums.wav
- stem_bass.wav
- stem_keys.wav
- stem_lead.wav
- stem_atmosphere.wav
- obsidian_trap_arrangement.mid — MIDI arrangement
- README_RENDER.txt — render metadata

The default arrangement is 52 bars: intro, hook, verse, hook, bridge, final hook, outro. At 96 BPM this is approximately 2 minutes 10 seconds.

## Sound design

- Synthesized kick with pitch drop and transient click
- Layered snare and clap, high-passed hi-hats, open-hat accents and hat rolls
- Mono-centred distorted 808 with occasional pitch slides
- Minor-key piano stabs, sustained pad chords and a recurring pluck motif
- Reverb-like stereo delays and kick-triggered low-end ducking
- Soft clipping and conservative peak normalization

No third-party samples or copyrighted lyrics are included. The MIDI is a guide arrangement; the WAV is the rendered audio.

## Notes

This is a procedural synth beat, not a recording of live musicians. It is deliberately editable: change BPM, key, seed, arrangement sections, note patterns, and synthesis functions in `make_beat.py`.
