"""Independent output checks for the selected supplied MiBench inputs."""
from pathlib import Path
import heapq
import json
import re
from common import ROOT

src=Path.home()/'cache_predictor_isolation/benchmarks/mibench-git'
native=ROOT/'logs/stage1/native'
checks={}
text=(native/'qsort.stdout').read_text().splitlines()
index=next(i for i,l in enumerate(text) if l.startswith('Sorting '))
count=int(re.search(r'\d+',text[index]).group())
words=text[index+2:]
assert len(words)==count and words==sorted(words,reverse=True)
checks['qsort']={'output_elements':count,'descending_order_verified':True}
data=list(map(int,(src/'network/dijkstra/input.dat').read_text().split()))
assert len(data)==10000
matrix=[data[i*100:(i+1)*100] for i in range(100)]
paths=0
for line in (native/'dijkstra.stdout').read_text().splitlines():
    match=re.fullmatch(r'Shortest path is (\d+) in cost\. Path is:\s*(.*)',line)
    assert match,line
    cost=int(match[1]); path=list(map(int,match[2].split()))
    start,end=path[0],path[-1]
    dist=[10**15]*100; dist[start]=0; queue=[(0,start)]
    while queue:
        d,u=heapq.heappop(queue)
        if d!=dist[u]: continue
        for v,w in enumerate(matrix[u]):
            if w==9999: continue
            nd=d+w
            if nd<dist[v]: dist[v]=nd; heapq.heappush(queue,(nd,v))
    assert cost==dist[end]
    assert sum(matrix[u][v] for u,v in zip(path,path[1:]))==cost
    paths+=1
checks['dijkstra']={'paths_verified':paths,'independent_heap_shortest_paths':True}
seen={0}; expected=[]
for line in (src/'network/patricia/small.udp').read_text().splitlines():
    fields=line.split()
    if not fields: continue
    addr=int(fields[1])&0xffffffff
    if addr in seen: expected.append(addr)
    seen.add(addr)
found=[]
for line in (native/'patricia.stdout').read_text().splitlines():
    match=re.fullmatch(r'\S+ ([0-9a-f]+): Found\.',line)
    assert match,line
    found.append(int(match[1],16))
assert found==expected
checks['patricia']={'found_records_verified':len(found),'distinct_keys_including_default':len(seen),'independent_membership_check':True,'upstream_expected_exit':1}
(ROOT/'results/processed/stage1/native_application_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
