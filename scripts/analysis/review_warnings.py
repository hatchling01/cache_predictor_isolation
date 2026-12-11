"""Preserve an inventory of warnings from actual experiment consoles."""
import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]
inventory={}
for path in sorted((root/"results/raw/stage0").glob("*/console.log")):
    lines=path.read_text().splitlines()
    warnings=sorted({line for line in lines if "warn:" in line})
    errors=[line for line in lines if any(token in line for token in ("fatal:","panic:","Traceback"))]
    inventory[path.parent.name]={"warnings":warnings,"fatal_errors":errors}
    assert not errors, f"Simulator failure in {path}"
(root/"results/processed/stage0/warnings.json").write_text(json.dumps(inventory,indent=2)+"\n")
print(f"Reviewed warnings in {len(inventory)} consoles; no fatal/panic/traceback")
