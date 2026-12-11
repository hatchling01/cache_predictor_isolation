"""Record exact pinned simulator provenance and actual build state."""
import hashlib
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
src=Path.home()/"cache_predictor_isolation/simulator/gem5"
def output(*cmd):
    return subprocess.check_output(cmd,text=True).strip()
binary=src/"build/X86/gem5.opt"
manifest={"release":"v26.0.0.0","commit_sha":output("git","-C",str(src),"rev-parse","HEAD"),
          "repository_url":"https://github.com/gem5/gem5",
          "release_url":"https://github.com/gem5/gem5/releases/tag/v26.0.0.0",
          "source_directory":str(src),"executable":str(binary),
          "build_configuration":"X86 optimized (build_opts/X86); default MESI_Two_Level Ruby support compiled but baseline uses classic caches",
          "build_command":"scons build/X86/gem5.opt -j 4",
          "compiler":output("g++","--version").splitlines()[0],
          "source_worktree_clean":not bool(output("git","-C",str(src),"status","--porcelain")),
          "status":"built" if binary.exists() else "compiling"}
if binary.exists():
    manifest["version_output"]=output(str(binary),"--build-info")
    manifest["binary_sha256"]=hashlib.file_digest(binary.open("rb"),"sha256").hexdigest()
    (root/"logs/gem5_version.log").write_text(manifest["version_output"]+"\n")
config=src/"build/X86/gem5.build/config"
if config.exists():
    (root/"environment/gem5_build_config.txt").write_text(config.read_text())
(root/"environment/gem5_version.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps(manifest,indent=2))
