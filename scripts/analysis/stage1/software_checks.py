import compileall
import json
import re
import subprocess
import sys
from common import ROOT

assert compileall.compile_dir(ROOT/'scripts',quiet=1)
assert compileall.compile_dir(ROOT/'configs/experiments/stage1',quiet=1)
shells=sorted((ROOT/'scripts').rglob('*.sh'))
for path in shells: subprocess.run(['bash','-n',str(path)],check=True)
result=subprocess.run([sys.executable,'-m','pytest',str(ROOT/'tests/stage1'),'-q'],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(ROOT/'logs/stage1/software_checks.log').write_text(result.stdout)
result.check_returncode()
match=re.search(r'(\d+) passed',result.stdout)
assert match
record={'python_compilation_passed':True,'shell_scripts_syntax_checked':len(shells),'stage1_tests_passed':int(match[1]),'all_passed':True}
(ROOT/'results/processed/stage1/software_checks.json').write_text(json.dumps(record,indent=2)+'\n')
print(result.stdout)
