#!/usr/bin/env python3
"""Reproducible song analysis and original-song blueprint generator.

Run:
  python song_forensics.py INPUT_AUDIO --out analysis_output
  python song_forensics.py INPUT_AUDIO --out analysis_output --separate

Demucs is optional but required for vocal/drum/bass/other stem separation.
All musical labels are estimates; instrument clues are hypotheses, not guarantees.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, shutil, subprocess
from collections import Counter
from pathlib import Path
from typing import Any
import numpy as np
import soundfile as sf

try:
    import librosa
except ImportError as exc:
    raise SystemExit("Install dependencies: pip install -r requirements.txt") from exc

SR, HOP = 22050, 512
NOTES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
MAJOR = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
MINOR = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])

def file_hash(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024), b""): h.update(block)
    return h.hexdigest()

def load_audio(path: Path):
    info=sf.info(str(path))
    audio,native_sr=sf.read(str(path),always_2d=True,dtype="float32")
    mono=np.mean(audio,axis=1)
    mono=librosa.resample(mono,orig_sr=native_sr,target_sr=SR)
    meta={"file":path.name,"sha256":file_hash(path),"sample_rate_hz":native_sr,
          "channels":int(info.channels),"frames":int(info.frames),
          "duration_seconds":round(info.duration,3),"subtype":info.subtype,
          "peak_amplitude":round(float(np.max(np.abs(audio))),6),
          "rms_amplitude":round(float(np.sqrt(np.mean(audio**2))),6),
          "analysis_sample_rate_hz":SR}
    return mono,meta

def key_estimate(chroma):
    profile=np.mean(chroma,axis=1); scores=[]
    for root,note in enumerate(NOTES):
        for mode,template in (("major",MAJOR),("minor",MINOR)):
            corr=float(np.corrcoef(profile,np.roll(template,root))[0,1])
            scores.append((corr if math.isfinite(corr) else -1,note,mode))
    scores.sort(reverse=True); best=scores[0]
    return {"estimate":f"{best[1]} {best[2]}","confidence_correlation":round(best[0],4),
            "alternatives":[{"key":f"{n} {m}","correlation":round(c,4)} for c,n,m in scores[1:5]],
            "method":"Krumhansl-style chroma-profile correlation; estimate only"}

def make_chord_templates():
    result=[]
    for root,note in enumerate(NOTES):
        for suffix,intervals in (("",[0,4,7]),("m",[0,3,7]),("dim",[0,3,6]),
                                 ("aug",[0,4,8]),("7",[0,4,7,10]),
                                 ("maj7",[0,4,7,11]),("m7",[0,3,7,10])):
            v=np.zeros(12)
            for interval in intervals: v[(root+interval)%12]=1
            result.append((note+suffix,v/np.linalg.norm(v)))
    return result
CHORD_TEMPLATES=make_chord_templates()

def chord_timeline(y,duration):
    hop=2048; chroma=librosa.feature.chroma_cqt(y=y,sr=SR,hop_length=hop)
    times=librosa.frames_to_time(np.arange(chroma.shape[1]),sr=SR,hop_length=hop)
    rows=[]; start=0.0
    while start<duration:
        mask=(times>=start)&(times<start+2.0)
        if np.any(mask):
            v=np.mean(chroma[:,mask],axis=1); norm=np.linalg.norm(v)
            if norm: v=v/norm
            ranked=sorted(((float(np.dot(v,t)),name) for name,t in CHORD_TEMPLATES),reverse=True)
            rows.append({"start_seconds":round(start,2),"end_seconds":round(min(start+2,duration),2),
                         "chord_estimate":ranked[0][1],"score":round(ranked[0][0],4),
                         "runner_up":ranked[1][1]})
        start+=1.0
    return rows

def spectral_features(y):
    if len(y)<SR//2: return {"error":"segment too short"}
    rms=librosa.feature.rms(y=y)[0]
    centroid=librosa.feature.spectral_centroid(y=y,sr=SR)[0]
    bandwidth=librosa.feature.spectral_bandwidth(y=y,sr=SR)[0]
    rolloff=librosa.feature.spectral_rolloff(y=y,sr=SR)[0]
    zcr=librosa.feature.zero_crossing_rate(y)[0]
    contrast=librosa.feature.spectral_contrast(y=y,sr=SR)
    mfcc=librosa.feature.mfcc(y=y,sr=SR,n_mfcc=13)
    return {"rms_mean":round(float(np.mean(rms)),6),
            "spectral_centroid_mean_hz":round(float(np.mean(centroid)),2),
            "spectral_bandwidth_mean_hz":round(float(np.mean(bandwidth)),2),
            "spectral_rolloff_mean_hz":round(float(np.mean(rolloff)),2),
            "zero_crossing_rate_mean":round(float(np.mean(zcr)),5),
            "spectral_contrast_mean_by_band":[round(float(x),3) for x in np.mean(contrast,axis=1)],
            "mfcc_mean_13":[round(float(x),3) for x in np.mean(mfcc,axis=1)]}

def instrument_hypotheses(features):
    if "error" in features: return []
    c=features["spectral_centroid_mean_hz"]; b=features["spectral_bandwidth_mean_hz"]
    clues=[]
    if c<1100: clues.append("dark/low-frequency-dominant layer: possibly bass, low piano or low synth")
    elif c>3000: clues.append("bright/high-frequency layer: possibly cymbals, hi-hats or bright transients")
    if b<1500: clues.append("relatively narrow tonal/sustained texture")
    elif b>3000: clues.append("wide/noisy texture, possibly percussion or layered broadband material")
    clues.append("not a definitive instrument identification; confirm by listening")
    return clues

def rhythm_analysis(y):
    tempo,frames=librosa.beat.beat_track(y=y,sr=SR,hop_length=HOP,units="frames")
    times=librosa.frames_to_time(frames,sr=SR,hop_length=HOP)
    bpm=float(np.asarray(tempo).reshape(-1)[0]); intervals=np.diff(times)
    return {"tempo_bpm_estimate":round(bpm,2),"beat_count":int(len(times)),
            "beat_times_seconds":[round(float(t),3) for t in times],
            "median_beat_interval_seconds":round(float(np.median(intervals)),4) if len(intervals) else None,
            "caveat":"Half-time/double-time ambiguity is possible; verify by listening."}

def pitch_analysis(y):
    f0,voiced,prob=librosa.pyin(y,fmin=librosa.note_to_hz("C2"),fmax=librosa.note_to_hz("C6"),
                               sr=SR,frame_length=2048,hop_length=HOP)
    times=librosa.frames_to_time(np.arange(len(f0)),sr=SR,hop_length=HOP); rows=[]
    for t,hz,is_voiced,p in zip(times,f0,voiced,prob):
        if is_voiced and np.isfinite(hz):
            midi=int(round(float(librosa.hz_to_midi(hz))))
            rows.append({"time_seconds":round(float(t),3),"frequency_hz":round(float(hz),2),
                         "note":librosa.midi_to_note(midi),"midi":midi,
                         "voiced_probability":round(float(p),3)})
    counts=Counter(r["note"] for r in rows)
    return {"voiced_frame_ratio":round(len(rows)/max(1,len(f0)),4),
            "detected_note_frame_count":len(rows),"most_common_detected_notes":counts.most_common(12),
            "median_pitch_hz":round(float(np.median([r["frequency_hz"] for r in rows])),2) if rows else None,
            "warning":"Only interpret as vocal pitch when input is an isolated vocal stem; otherwise bass/synth harmonics may be tracked."},rows

def coarse_arrangement(y,duration):
    rows=[]
    for start in np.arange(0,duration,8.0):
        seg=y[int(start*SR):int(min(start+8,duration)*SR)]
        if len(seg)<SR: continue
        rms=float(np.sqrt(np.mean(seg**2)))
        chroma=librosa.feature.chroma_stft(y=seg,sr=SR)
        rows.append({"start_seconds":round(float(start),2),
                     "end_seconds":round(float(min(start+8,duration)),2),
                     "rms":round(rms,6),"dominant_chroma_note":NOTES[int(np.argmax(np.mean(chroma,axis=1)))]})
    for i,row in enumerate(rows):
        if i==0: row["transition_hint"]="opening"
        else:
            prev=rows[i-1]; change=abs(row["rms"]-prev["rms"])/max(prev["rms"],1e-6)
            row["transition_hint"]="possible arrangement change" if (
                row["dominant_chroma_note"]!=prev["dominant_chroma_note"] or change>0.35) else "continuation"
    return rows

def separate_stems(source,out_dir):
    if shutil.which("demucs") is None: raise RuntimeError("Demucs not found. Install with pip install demucs.")
    subprocess.run(["demucs","-n","htdemucs","-o",str(out_dir),str(source)],check=True)
    folder=out_dir/"htdemucs"/source.stem
    return {name:str(folder/f"{name}.wav") for name in ("vocals","drums","bass","other")
            if (folder/f"{name}.wav").exists()}

def write_csv(path,rows):
    if not rows: return
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

def make_blueprint(report):
    rhythm=report["rhythm"]; harmony=report["harmony"]; chords=harmony["chord_timeline"]
    common=Counter(x["chord_estimate"] for x in chords).most_common(8)
    vocal=report["stems"].get("vocals",{}).get("pitch_summary",{})
    notes=vocal.get("most_common_detected_notes",[])
    return "\\n".join([
        "# Next-song composition blueprint","",
        "> Use this as an analytical reference for an original composition. Do not copy the source melody, lyrics, recording or samples.","",
        "## Measured reference profile",
        f"- Tempo estimate: **{rhythm['tempo_bpm_estimate']} BPM**; verify half/double-time feel.",
        f"- Tonal-centre estimate: **{harmony['key']['estimate']}**; verify by ear.",
        f"- Duration: **{report['audio']['duration_seconds']} seconds**.",
        f"- Frequent chord estimates: **{', '.join(f'{n} ({c})' for n,c in common) if common else 'unavailable'}**.","",
        "## Vocal study",
        f"- Most frequent isolated-vocal pitch detections: **{', '.join(f'{n} ({c})' for n,c in notes[:8]) if notes else 'not available'}**.",
        "- Inspect vocal_pitch.csv for pitch contour and phrase timing. Check by listening.","",
        "## Arrangement and instrumentation",
        f"- Coarse 8-second windows: **{len(report['arrangement']['coarse_sections'])}**.",
        "- Use candidate transition hints; they are not semantic verse/chorus labels.",
        "- Compare separated vocal, drums, bass and other stems if available.",
        "- The other stem may contain several instruments. Instrument hypotheses are not definitive.","",
        "## Build the next song",
        "1. Choose a new lyrical subject and emotional perspective.",
        "2. Write a fresh vocal melody and rhythmic phrasing.",
        "3. Create a new chord progression with a related mood, not a note-for-note copy.",
        "4. Design original drum, bass and melodic parts, leaving space for the vocal.",
        "5. Compare dynamics, tempo and spectral balance; do not copy lyrics, samples or melody.","",
        "## Limitations",
        "- Source separation can introduce artifacts; all pitch, key and chord results are estimates.",
        "- Mixed audio cannot guarantee identification of every individual instrument.",
        "- The input recording is not included in the generated report."
    ])+"\\n"

def main():
    p=argparse.ArgumentParser(description="Analyze audio and generate an original-song blueprint.")
    p.add_argument("audio",type=Path); p.add_argument("--out",type=Path,default=Path("song_analysis"))
    p.add_argument("--separate",action="store_true",help="Use Demucs to split vocals/drums/bass/other.")
    a=p.parse_args(); source=a.audio.expanduser().resolve(); out=a.out.expanduser().resolve()
    if not source.is_file(): p.error(f"Audio file not found: {source}")
    out.mkdir(parents=True,exist_ok=True)
    y,meta=load_audio(source); duration=len(y)/SR
    rhythm=rhythm_analysis(y); chroma=librosa.feature.chroma_cqt(y=y,sr=SR)
    key=key_estimate(chroma); chords=chord_timeline(y,duration)
    features=spectral_features(y); sections=coarse_arrangement(y,duration)
    report={"schema_version":"1.0.0","analysis_status":"completed_without_source_separation",
            "audio":meta,"rhythm":rhythm,
            "harmony":{"key":key,"chord_timeline":chords},
            "overall_spectral_features":features,"instrument_hypotheses":instrument_hypotheses(features),
            "arrangement":{"coarse_sections":sections,
                           "note":"8-second analytical windows, not verse/chorus classification."},
            "stems":{},"limitations":[
                "A stereo mix does not expose every instrument as a separate signal.",
                "Instrument clues from spectral statistics are hypotheses, not definitive identifications.",
                "Vocal pitch tracking is meaningful only on an isolated vocal stem.",
                "Demucs separation is approximate and can introduce artifacts."]}
    write_csv(out/"chord_timeline.csv",chords)
    write_csv(out/"beat_grid.csv",[{"beat_index":i+1,"time_seconds":t}
                                  for i,t in enumerate(rhythm["beat_times_seconds"])])
    if a.separate:
        try:
            stems=separate_stems(source,out/"stems"); report["analysis_status"]="completed_with_source_separation"
            for name,path in stems.items():
                stem_y,_=librosa.load(path,sr=SR,mono=True)
                item={"file":str(Path(path).relative_to(out)),"features":spectral_features(stem_y)}
                if name=="vocals":
                    summary,rows=pitch_analysis(stem_y); item["pitch_summary"]=summary
                    write_csv(out/"vocal_pitch.csv",rows)
                if name in ("drums","bass","other"):
                    item["instrument_clues"]=instrument_hypotheses(item["features"])
                report["stems"][name]=item
        except Exception as exc:
            report["source_separation_error"]=f"{type(exc).__name__}: {exc}"
    else:
        report["source_separation_note"]="Not run. Install Demucs and rerun with --separate."
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    (out/"song_blueprint.md").write_text(make_blueprint(report),encoding="utf-8")
    print(f"Analysis written to {out}")
    print(f"Tempo estimate: {rhythm['tempo_bpm_estimate']} BPM | Key estimate: {key['estimate']}")
    print(f"Status: {report['analysis_status']}")
    return 0

if __name__=="__main__": raise SystemExit(main())
