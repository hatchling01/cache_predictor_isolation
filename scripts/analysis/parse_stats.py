"""Parse complete gem5 text statistics dumps; metric mapping is release-specific."""
import argparse
import csv
import json
import math
from pathlib import Path

BEGIN = "---------- Begin Simulation Statistics ----------"
END = "---------- End Simulation Statistics   ----------"

def read_stats(path):
    blocks=[]
    current=None
    for lineno,line in enumerate(Path(path).read_text().splitlines(),1):
        if line.strip() == BEGIN:
            if current is not None:
                raise ValueError(f"Nested dump at {lineno}")
            current={}
        elif line.strip() == END:
            if current is None:
                raise ValueError(f"End without begin at {lineno}")
            blocks.append(current)
            current=None
        elif current is not None:
            fields=line.split("#",1)[0].split()
            if not fields:
                continue
            if len(fields)<2:
                raise ValueError(f"Malformed stat at {lineno}")
            key,raw=fields[:2]
            try:
                value=int(raw)
            except ValueError:
                value=float(raw)
                if not math.isfinite(value):
                    value=None
            if key in current:
                raise ValueError(f"Duplicate statistic {key} at {lineno}")
            current[key]=value
    if current is not None:
        raise ValueError("Truncated final statistics dump")
    if not blocks:
        raise ValueError("No complete statistics dump")
    return blocks

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stats",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    blocks=read_stats(a.stats)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.with_suffix(".json").write_text(json.dumps({"source":str(a.stats),"dumps":blocks},indent=2,allow_nan=False)+"\n")
    with a.output.with_suffix(".csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["dump","statistic","value"])
        for i,block in enumerate(blocks):
            w.writerows((i,k,v) for k,v in block.items())
    print(f"Parsed {len(blocks)} complete dumps")

if __name__ == "__main__":
    main()
