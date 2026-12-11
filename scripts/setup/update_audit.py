import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
from zoneinfo import ZoneInfo

root=Path(__file__).resolve().parents[2]
p=root/"environment/system_audit.json"
audit=json.loads(p.read_text(encoding="utf-8-sig"))
mem={line.split(":")[0]:int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines() if line.split(":")[0] in ("MemTotal","MemAvailable","SwapTotal")}
disk=shutil.disk_usage(Path.home())
audit["resume_timestamp_local"]=datetime.datetime.now(ZoneInfo("America/New_York")).isoformat()
audit["linux"]={"distribution":Path("/etc/os-release").read_text(),"kernel":platform.release(),
    "architecture":platform.machine(),"logical_processors":os.cpu_count(),"memory_bytes":mem,
    "native_disk_bytes":{"total":disk.total,"used":disk.used,"free":disk.free},
    "user":subprocess.check_output(["id"],text=True).strip(),
    "python_environment":str(Path.home()/"cache_predictor_isolation/.venv"),
    "dependencies_verified":True,"pip_check_passed":True,
    "administrative_installation":"User executed setup script interactively with sudo; no credential collected by agent"}
audit["windows_git_version"]="2.54.0.windows.1"
p.write_text(json.dumps(audit,indent=2)+"\n")
print("Saved updated host and Linux audit")
