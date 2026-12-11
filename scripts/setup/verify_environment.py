"""Verify actual analysis dependencies and save a machine-readable manifest."""
import importlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parents[2]
packages={"numpy":"numpy", "scipy":"scipy", "pandas":"pandas", "matplotlib":"matplotlib",
          "seaborn":"seaborn", "statsmodels":"statsmodels", "pytest":"pytest", "jupyter":"jupyter",
          "PyYAML":"yaml", "tqdm":"tqdm"}
versions={}
for package,module in packages.items():
    importlib.import_module(module)
    versions[package]=importlib.metadata.version(package)
subprocess.run([sys.executable,"-m","pip","check"],check=True)
manifest={"python":sys.version,"executable":sys.executable,"packages":versions}
(root/"environment/python_versions.json").write_text(json.dumps(manifest,indent=2)+"\n")
(root/"environment/requirements.lock.txt").write_text(subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True))
print(json.dumps(manifest,indent=2))
