import argparse,hashlib,json,subprocess
from pathlib import Path
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt
from scipy.ndimage import uniform_filter1d
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.styles import getSampleStyleSheet
SR=44100; BPM=148; BARS=112; BEAT=60/BPM; BAR=4*BEAT
SECTIONS=[("intro",1,8,.35),("verse_1",9,24,.68),("pre_hook",25,28,.78),("hook_1",29,36,1),("verse_2",37,52,.82),("hook_2",53,60,1),("verse_3",61,76,.7),("beat_switch",77,84,.92),("final_verse",85,100,.95),("final_hook",101,108,1),("outro",109,112,.28)]
def section(b): return next(s for s in SECTIONS if s[1]<=b<=s[2])
def add(dst,src,pos):
 end=min(len(dst),pos+len(src))
 if 0<=pos<end: dst[pos:end]+=src[:end-pos]
def kick(n,r):
 t=np.arange(n)/SR; f=48+105*np.exp(-t*32); return .9*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*18)+.06*r.normal(size=n)*np.exp(-t*65)
def snare(n,r):
 t=np.arange(n)/SR; return .3*np.sin(2*np.pi*185*t)*np.exp(-t*25)+.2*r.normal(size=n)*np.exp(-t*38)
def hat(n,r):
 t=np.arange(n)/SR; x=r.normal(size=n); return np.r_[0,np.diff(x)]*np.exp(-t*65)*.06
def tone(f,d,a=.1,bright=False):
 n=max(1,int(d*SR)); t=np.arange(n)/SR; e=np.minimum(1,t*12)*np.exp(-t*2.3); return a*(np.sin(2*np.pi*f*t)+(.25*np.sin(4*np.pi*f*t) if bright else 0))*e
def midi(n): return 440*2**((n-69)/12)
def pan(x,p=0):
 a=(p+1)*np.pi/4; return np.column_stack((x*np.cos(a),x*np.sin(a)))
def verb(x,amt=.15):
 y=x.copy()
 for d,g in [(int(.073*SR),.2),(int(.127*SR),.12)]: y[d:]+=g*x[:-d]
 return (1-amt)*x+amt*y
def render(out):
 out=Path(out); out.mkdir(parents=True,exist_ok=True); r=np.random.default_rng(260416); n=int(BARS*BAR*SR)
 D=np.zeros(n); B=np.zeros(n); M=np.zeros(n); A=np.zeros(n)
 chords=[[54,57,61,64],[50,54,57,61],[52,56,59,64],[49,52,56,59]]
 for b in range(BARS):
  name,_,_,energy=section(b+1); st=int(b*BAR*SR)
  if name in ("intro","outro"):
   if b%2==0:
    for nt in chords[(b//2)%4]: add(M,tone(midi(nt),BAR*1.7,.045),st)
   if name=="outro": continue
  else:
   for nt in chords[(b//2)%4]: add(M,tone(midi(nt),BAR*.95,.055),st)
   for j,nt in enumerate([78,73,69,73,76,73,68,73]):
    if (j+b)%2==0 or "hook" in name: add(M,tone(midi(nt+(12 if "hook" in name else 0)),.23,.095,True),st+int(j*.5*BEAT*SR))
   add(B,tone(midi([42,38,40,37][(b//2)%4]-(2 if name=="beat_switch" else 0)),BAR*.85,.65),st)
  for bt in range(4):
   if bt in (0,2) or (bt==3 and (b+1)%4==0) or ("hook" in name and bt==1): add(D,kick(int(.32*SR),r)*energy,st+int(bt*BEAT*SR))
   if bt in (1,3): add(D,snare(int(.2*SR),r)*energy,st+int(bt*BEAT*SR))
   for sub in range(2): add(D,hat(int(.07*SR),r)*energy,st+int((bt+sub*.5)*BEAT*SR))
   if name in ("verse_2","hook_1","hook_2","final_hook") and bt==3:
    for k in range(3): add(D,hat(int(.04*SR),r)*energy,st+int((bt+.25+k*.125)*BEAT*SR))
  if "hook" in name: add(A,tone(58,.5,.22,True),st)
  if name in ("intro","outro","pre_hook","beat_switch"):
   ln=min(int(BAR*SR),n-st); A[st:st+ln]+=r.normal(0,.015,ln)*np.linspace(.1,1,ln)
 # Stem processing and master bus
 Dst=pan(sosfilt(butter(3,14000,fs=SR,output="sos"),D),-.08); Bst=pan(sosfilt(butter(3,220,fs=SR,output="sos"),B),0)
 Mst=pan(verb(M,.16),.12); Ast=pan(verb(A,.3),-.18); mix=Dst+Bst+Mst+Ast
 # Gentle kick-triggered ducking
 env=uniform_filter1d(np.abs(D),size=1600,mode="nearest"); gain=1-.12*np.clip(env*5,0,1); mix*=gain[:,None]
 def save(p,x):
  peak=np.max(np.abs(x)); x=x*(.94/peak) if peak>.94 else x; sf.write(str(p),x,SR,subtype="PCM_24")
 save(out/"rap_god_full_mix.wav",mix); save(out/"rap_god_instrumental.wav",mix)
 for nm,x in [("drums",Dst),("808",Bst),("melody",Mst),("atmosphere",Ast)]: save(out/f"rap_god_{nm}.wav",x)
 mp3=False
 try: subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(out/"rap_god_full_mix.wav"),"-b:a","320k",str(out/"rap_god_full_mix.mp3")],check=True); mp3=True
 except (FileNotFoundError,subprocess.CalledProcessError): pass
 try:
  import pretty_midi
  pm=pretty_midi.PrettyMIDI(initial_tempo=BPM); inst=pretty_midi.Instrument(program=pretty_midi.instrument_name_to_program("Synthesizer"))
  for b in range(BARS):
   for bt in range(4):
    t=b*BAR+bt*BEAT; inst.notes.append(pretty_midi.Note(90,[42,38,40,37][(b//2)%4],t,t+.35))
  pm.instruments.append(inst); pm.write(str(out/"rap_god.mid"))
 except ImportError: (out/"MIDI_NOT_GENERATED.txt").write_text("pretty_midi unavailable\n")
 lyric=(Path(__file__).resolve().parents[1]/"lyrics/complete_lyrics.md").read_text(); styles=getSampleStyleSheet(); story=[Paragraph("NO CEILING — Complete Lyrics",styles["Title"]),Spacer(1,10)]
 for line in lyric.splitlines():
  if line.strip(): story.extend([Paragraph(line.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"),styles["BodyText"]),Spacer(1,3)])
 SimpleDocTemplate(str(out/"complete_lyrics.pdf"),pagesize=letter).build(story)
 meta={"title":"NO CEILING","bpm":BPM,"key":"F# minor","bars":BARS,"duration_seconds":round(n/SR,2),"sample_rate":SR,"channels":2,"vocal_status":"lyrics_and_vocal_arrangement_only","mp3_encoded":mp3,"synthesis":"procedural Python; no commercial samples"}
 (out/"production_metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
 (out/"SHA256SUMS.txt").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in sorted(out.iterdir()) if p.is_file() and p.name!="SHA256SUMS.txt"))
 print(json.dumps(meta,indent=2))
if __name__=="__main__":
 ap=argparse.ArgumentParser(); ap.add_argument("--output-dir",default="dist"); render(ap.parse_args().output_dir)
