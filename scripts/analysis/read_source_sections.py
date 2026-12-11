from pathlib import Path
root=Path.home()/"cache_predictor_isolation/simulator/gem5"
sections={"src/cpu/o3/bac.cc":[(350,510),(700,840)],
          "src/cpu/o3/BaseO3CPU.py":[(140,230),(285,350)],
          "src/cpu/pred/bpred_unit.cc":[(740,875)],
          "src/mem/cache/base.cc":[(1571,1640),(1667,1727)]}
for filename,ranges in sections.items():
    lines=(root/filename).read_text().splitlines()
    for start,end in ranges:
        print(f"\n{filename}:{start}")
        print("\n".join(f"{i+1}: {lines[i]}" for i in range(start-1,min(end,len(lines)))))
