import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from main import BPM,BARS,section,kick,snare,hat

def test_song_duration_and_sections():
 assert 175 < BARS*4*60/BPM < 190
 assert section(1)[0]=="intro" and section(112)[0]=="outro"
def test_drum_synths_are_valid():
 r=np.random.default_rng(3)
 for x in [kick(4096,r),snare(4096,r),hat(4096,r)]: assert len(x)==4096 and np.isfinite(x).all() and np.max(np.abs(x))>0
