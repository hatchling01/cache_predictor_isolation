import json
import re
from common import ROOT
flags=[0]*32768
state=0x12345678
for i in range(32768):
    state^=state<<13; state&=0xffffffff
    state^=state>>17; state&=0xffffffff
    state^=state<<5; state&=0xffffffff
    flags[(i*4051)&32767]=state
cursor=0; total=0
for iteration in range(64+256):
    cursor=(cursor+32*4051)&32767
    outer=flags[cursor]&1; inner=flags[(cursor+16384)&32767]&1
    total+=3 if outer and inner else (7 if outer else (11 if inner else 17))
expected={'G':total,'H':4*total+5*(64+256)}
for case,value in expected.items():
    text=(ROOT/f'logs/stage1/native/{case}_v2.txt').read_text()
    assert int(re.search(r'sum=(\d+)',text)[1])==value
(ROOT/'results/processed/stage1/directed_v2_native_checks.json').write_text(json.dumps({'independent_expected_checksums':expected,'passed':True},indent=2)+'\n')
print(expected)
