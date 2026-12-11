"""Generate controlled branch layouts, compile guest only, and record geometry."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[3]

def main():
    out=ROOT/'benchmarks/source/stage2c';assembly=['.text']
    for c,n in [('A',8),('B',8),('C',32),('D',1024)]:
        assembly += [f'.p2align 6',f'.global unit_{c}',f'.type unit_{c},@function',f'unit_{c}:']
        if c=='C':assembly+=['mov %rdi,%rax','shr $16,%rax','and $8191,%edi']
        for i in range(n):
            if c=='C':
                assembly+=['mov %rdi,%r8','shr $12,%r8','mov %rdi,%r9','shr $3,%r9','xor %r9,%r8','mov %rdi,%r9','shr $2,%r9','xor %r9,%r8','xor %rdi,%r8','and $1,%r8d','lea (%rdi,%rdi),%rdi','or %r8,%rdi','and $8191,%edi','test %r8,%r8',f'jz .L{c}{i}',f'add ${i+1},%rax',f'.L{c}{i}:']
            else:
                assembly += ['test $1,%edi' if c=='A' else 'test %rsi,%rsi',f'jz .L{c}{i}',f'add ${2 if c=="A" else 3},%rdi',f'.L{c}{i}:']
                if c!='A':assembly+=['add $2,%rdi']
                if c=='D':assembly+=['.byte 0x0f,0x1f,0x84,0,0,0,0,0']*5+['.balign 64,0x90']
        if c=='C':assembly+=['shl $16,%rax','or %rdi,%rax']
        else:assembly+=['mov %rdi,%rax']
        assembly+=['ret',f'.size unit_{c},.-unit_{c}']
    assembly+=['.section .note.GNU-stack,"",@progbits'];(out/'units.S').write_text('\n'.join(assembly)+'\n')
    native=Path.home()/'cache_predictor_isolation';binary=native/'benchmarks/stage2c/controlled';binary.parent.mkdir(parents=True,exist_ok=True)
    source=native/'simulator/gem5-stage2b';command=['gcc','-O2','-static','-fno-pie','-no-pie','-fno-if-conversion','-I'+str(source/'include'),str(out/'controlled.c'),str(out/'units.S'),str(source/'util/m5/src/abi/x86/m5op.S'),'-o',str(binary)]
    log=ROOT/'logs/stage2c';x=subprocess.run(command,capture_output=True,text=True);(log/'guest_build.log').write_text(x.stdout+x.stderr);x.check_returncode()
    dis=subprocess.check_output(['objdump','-d',str(binary)],text=True);(log/'guest.disassembly.txt').write_text(dis)
    nm=subprocess.check_output(['nm','-n','-S',str(binary)],text=True);(log/'symbols.txt').write_text(nm)
    geometries={}
    for c in 'ABCD':
        match=re.search(r'^([0-9a-f]+) ([0-9a-f]+) T unit_'+c+r'$',nm,re.M);start,size=[int(v,16) for v in match.groups()]
        pcs=[]
        for line in dis.splitlines():
            m=re.match(r'\s*([0-9a-f]+):.*\s(j\w+)\s',line)
            if m and start<=int(m[1],16)<start+size and m[2]!='jmp':pcs.append(int(m[1],16))
        geometries[c]=dict(address=start,bytes=size,conditional_branch_pcs=pcs,local_indices_full=[p&2047 for p in pcs],local_indices_half=[p&1023 for p in pcs],both_processes_execute_same_function=True)
    doc=dict(binary=str(binary),sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),command=command,geometries=geometries)
    (ROOT/'results/processed/stage2c/workload_build.json').write_text(json.dumps(doc,indent=2));print(json.dumps({c:dict(bytes=v['bytes'],branches=len(v['conditional_branch_pcs'])) for c,v in geometries.items()}))

if __name__=='__main__':main()
