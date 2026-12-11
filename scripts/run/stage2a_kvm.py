"""Root entry point: grant KVM only to this process, then drop to project user."""
import os,pwd,sys
from pathlib import Path
user=pwd.getpwnam('USER')
assert os.geteuid()==0
groups=sorted(set(os.getgrouplist(user.pw_name,user.pw_gid)+[os.stat('/dev/kvm').st_gid]))
os.setgroups(groups);os.setgid(user.pw_gid);os.setuid(user.pw_uid)
os.environ.update(HOME=user.pw_dir,USER=user.pw_name,LOGNAME=user.pw_name)
runner=Path(__file__).with_name('stage2a.py')
print(f'STAGE2A_PROCESS uid={os.getuid()} groups={os.getgroups()}',flush=True)
os.execv('/usr/bin/python3',['python3',str(runner),*sys.argv[1:]])
