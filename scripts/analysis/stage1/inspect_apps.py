from pathlib import Path
root=Path.home()/"cache_predictor_isolation/benchmarks/mibench-git"
for name in ("automotive/qsort","network/dijkstra","network/patricia"):
    for f in ("LICENSE","Makefile","runme_small.sh"):
        p=root/name/f
        print(f"\n### {name}/{f}\n{p.read_text(errors='replace')}")
