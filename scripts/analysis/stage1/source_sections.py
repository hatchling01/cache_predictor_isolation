from pathlib import Path
root=Path.home()/"cache_predictor_isolation/simulator/gem5"
sections={
"src/cpu/pred/bpred_unit.cc":[(95,135),(320,375),(395,425),(456,525),(521,658)],
"src/cpu/o3/iew.cc":[(480,535),(1250,1325)],
"src/cpu/o3/fetch.cc":[(350,399),(555,578),(710,762)],
"src/mem/cache/base.cc":[(350,455),(1285,1440),(1571,1612),(1667,1747)],
"src/mem/cache/tags/base_set_assoc.hh":[(115,220)],
"src/mem/cache/replacement_policies/lru_rp.hh":[(45,125)],
"src/mem/request.hh":[(440,550),(600,720)],
}
out=[]
for name,ranges in sections.items():
    lines=(root/name).read_text().splitlines()
    for start,end in ranges:
        out.append(f"\n### {name}:{start}\n")
        out.extend(f"{i+1}: {lines[i]}\n" for i in range(start-1,min(end,len(lines))))
dest=Path(__file__).resolve().parents[3]/"logs/stage1/source_sections.txt"
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text("".join(out))
print("".join(out))
