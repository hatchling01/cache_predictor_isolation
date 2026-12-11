from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from parse_stats import read_stats
ROOT=Path(__file__).resolve().parents[3]
def architecture(stats):
    return {k:v for k,v in stats.items() if not k.startswith(('host','simFreq'))}
def differences(a,b):
    return {k:[a.get(k),b.get(k)] for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}
