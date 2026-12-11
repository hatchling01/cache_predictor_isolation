"""Read-only ownership prerequisites probe; never builds or runs gem5.

Run under the existing Ubuntu-24.04 WSL environment. JSON goes to stdout.
This is evidence collection, not a predictor correctness test.
"""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import time


def main():
    start = time.monotonic()
    root = Path(__file__).resolve().parents[2]
    native = Path.home() / 'cache_predictor_isolation'
    source = native / 'simulator/gem5-stage1'
    kernel = native / 'resources/stage2a/vmlinux-5.4.49'
    commands = []

    def run(args):
        before = time.monotonic()
        result = subprocess.run(args, capture_output=True, text=True)
        commands.append(dict(command=args, exit_code=result.returncode,
                             host_seconds=time.monotonic() - before))
        if result.returncode:
            raise RuntimeError((args, result.stderr))
        return result.stdout

    def sha(path):
        with Path(path).open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()

    sections = run(['readelf', '-SW', str(kernel)])
    symbols = run(['nm', '-n', str(kernel)])
    switch = run(['objdump', '-d', '--disassemble=__switch_to', str(kernel)])
    metadata = json.loads((root / 'environment/stage1_patch_reconstruction.json').read_text())
    source_mismatches = [p for p, h in metadata['modified_source_hashes'].items()
                         if sha(source / p) != h]
    preserved = json.loads((root / 'results/raw/stage2a/setup/previous_stages.json').read_text())
    old_mismatches = [p for p, h in preserved['files'].items() if sha(root / p) != h]
    binary_hashes = {p: sha(p) for p in preserved['executables']}
    stage2a = json.loads((root / 'reports/STAGE2A_STATUS.json').read_text())
    data = dict(
        status='BLOCKED_BEFORE_ISOLATION', ownership_validated=False,
        source_commit=run(['git', '--no-optional-locks', '-C', str(source), 'rev-parse', 'HEAD']).strip(),
        source_status=run(['git', '--no-optional-locks', '-C', str(source), 'status', '--porcelain']),
        source_manifest_files_checked=len(metadata['modified_source_hashes']),
        source_manifest_mismatches=source_mismatches,
        previous_files_checked=len(preserved['files']), previous_file_mismatches=old_mismatches,
        executable_hashes=binary_hashes,
        executable_mismatches=[p for p, h in binary_hashes.items() if h != preserved['executables'][p]],
        kernel_sha256=sha(kernel),
        dwarf_debug_info_present='.debug_info' in sections,
        btf_present='.BTF' in sections,
        task_symbols=[line for line in symbols.splitlines() if line.split()[-1:] in
                      [['current_task'], ['__switch_to'], ['__per_cpu_offset'], ['init_task']]],
        current_task_disassembly=[line for line in switch.splitlines()
                                  if 'current_task' in line or '15d00' in line],
        prior_stage2a_status=stage2a['status'],
        prior_stage2a_ownership_limitations=stage2a['limitations'],
        blocker='No independently validated simulator-side task/PID/address-space ledger or fetch privilege/owner propagation exists. Symbol availability is not runtime validation.',
        simulator_builds=0, simulations_launched=0,
        commands=commands, host_seconds=time.monotonic() - start,
        self_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        children_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    print(json.dumps(data, indent=2))


if __name__ == '__main__':
    main()
