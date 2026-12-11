import json
from common import ROOT,read_stats,architecture,differences
old=read_stats(ROOT/'results/raw/stage0/B_hello_o3/stats.txt')[-1]
new=read_stats(ROOT/'results/raw/stage1/probe_hello_v2/enabled/stats.txt')[-1]
diff=differences(architecture(old),architecture(new))
print(json.dumps({'compared':len(architecture(old)),'differences':diff},indent=2))
assert not diff
