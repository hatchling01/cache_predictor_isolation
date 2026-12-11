"""Generate explicitly placed X86 instruction-pressure paths."""
from pathlib import Path
out=['.text\n']
for prefix,count,align,nops in [('path',16,64,24),('capacity',64,1024,1008),('conflict',9,4096,32),('spill',2,4096,4096)]:
    for i in range(count):
        out.append(f'.balign {align}\n.globl {prefix}{i}\n.type {prefix}{i}, @function\n{prefix}{i}:\n.rept {nops}\nnop\n.endr\nleal {i+1}(%rdi), %eax\nret\n.size {prefix}{i}, .-{prefix}{i}\n')
out.append('.section .note.GNU-stack,"",@progbits\n')
Path(__file__).with_name('paths.S').write_text(''.join(out))
decl=[]
for prefix,count in [('path',16),('capacity',64),('conflict',9),('spill',2)]:
    decl.extend(f'extern unsigned {prefix}{i}(unsigned);\n' for i in range(count))
    decl.append(f'static unsigned (*const {prefix}_table[])(unsigned) = {{'+','.join(f'{prefix}{i}' for i in range(count))+'};\n')
Path(__file__).with_name('paths.h').write_text(''.join(decl))
