from pathlib import Path
import sys
root=Path.home()/"cache_predictor_isolation/simulator/gem5"
for arg in sys.argv[1:]:
    name,start,end=arg.rsplit(":",2)
    print("\n###",arg)
    lines=(root/name).read_text().splitlines()
    print("\n".join(f"{i+1}: {lines[i]}" for i in range(int(start)-1,min(int(end),len(lines)))))
