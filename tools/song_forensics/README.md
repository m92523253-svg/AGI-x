# Song Forensics

A reproducible Python pipeline for analyzing an audio recording and producing a composition blueprint for a new, original song.

## Measurements
- Audio metadata and SHA-256 provenance
- Tempo and beat grid
- Chroma-based key estimate and approximate chord timeline
- Spectral centroid, bandwidth, rolloff, contrast, RMS and MFCC features
- Coarse arrangement-change hints
- Optional Demucs separation into vocals, drums, bass and other
- pYIN pitch tracking on the isolated vocal stem
- Markdown composition blueprint

## Install
Python 3.10–3.12 is recommended.

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Windows activation: .venv\\Scripts\\activate

## Run
Without source separation:

    python song_forensics.py "path/to/song.flac" --out analysis_output

Install the optional source-separation package, then run:

    pip install demucs
    python song_forensics.py "path/to/song.flac" --out analysis_output --separate

## Outputs
- report.json
- song_blueprint.md
- chord_timeline.csv
- beat_grid.csv
- vocal_pitch.csv (when vocal separation succeeds)
- stems/ (when separation succeeds)

## Limitations
This is not a perfect transcription system. A mixed recording does not expose every instrument as an independently measurable signal. Demucs separation is approximate and can introduce artifacts. Key, chord, pitch and section labels are estimates and should be checked by listening. Instrument clues from spectral statistics are hypotheses, not definitive instrument recognition. The pipeline does not reproduce copyrighted lyrics.

The uploaded reference audio is intentionally not committed to the repository. Run the script locally against an audio file you are authorized to analyze.
