"""Final Stage 2A evidence audit and concise report, without further simulation."""
from pathlib import Path
import hashlib,json,subprocess,sys,compileall
ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'results/raw/stage2a';OUT=ROOT/'results/processed/stage2a'
NATIVE=Path.home()/'cache_predictor_isolation'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    data=json.loads((OUT/'validation.json').read_text());trace=json.loads((OUT/'targeted_trace.json').read_text())
    good={r['name']:r for r in data['runs'] if r.get('validated_turns')==12}
    boot=good['boot_kvm_apic'];restore=good['restore_off_v2'];target=good['restore_targeted']
    assert len(data['comparisons'])==2 and all(c['all_nonhost_counters_equal'] for c in data['comparisons'])
    assert trace['cr3_writes'] and trace['asid_values']==[0]
    previous=json.loads((RAW/'setup/previous_stages.json').read_text())
    assert all(sha(ROOT/k)==v for k,v in previous['files'].items())
    assert all(sha(k)==v for k,v in previous['executables'].items())
    # Preserve ignored large Stage 1 traces too, not merely Git-tracked evidence.
    old_traces=json.loads((ROOT/'results/processed/stage1/trace_storage.json').read_text())
    assert all(sha(ROOT/r['path'])==r['gzip_sha256'] for r in old_traces)
    heads={}
    for name,expected in [('gem5','fed0e07e930fecf1e73dce94dd44e69a5bf70c46'),('gem5-stage1','6beab15986c8198fadbc4c7fb0eb1d6ba6b72242')]:
        source=NATIVE/'simulator'/name
        heads[name]=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
        assert heads[name]==expected
        assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
    # Archive exact configuration source for the early pre-snapshot attempts.
    early=(RAW/'boot_512m_aggregate/full_system.py').read_text()
    for label in ['boot_aggregate_v2','boot_aggregate']:
        text=early.replace("'mem=512M',",'')
        if label=='boot_aggregate':text=text.replace('from m5.params import NULL\n','').replace('c.prefetcher=NULL','c.prefetcher=None')
        path=RAW/label/'full_system.py';manifest=json.loads((RAW/label/'manifest.json').read_text())
        assert hashlib.sha256(text.encode()).hexdigest()==manifest['config_sha256'],label
        path.write_text(text)
    for manifest_path in RAW.glob('*/manifest.json'):
        m=json.loads(manifest_path.read_text());folder=manifest_path.parent
        assert sha(folder/'full_system.py')==m['config_sha256']
        for name,row in m.get('files',{}).items():
            if 'lossless_archive' in row:
                a=row['lossless_archive'];assert sha(folder/a['path'])==a['sha256']
            else:assert sha(folder/name)==row['sha256'],(folder,name)
    checkpoint=NATIVE/'checkpoints/stage2a/post_boot'
    files=[{'path':str(p.relative_to(checkpoint)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(checkpoint.rglob('*')) if p.is_file()]
    assert files
    checkpoint_bytes=sum(p['bytes'] for p in files)
    (OUT/'checkpoint_inventory.json').write_text(json.dumps({'path':str(checkpoint),'bytes':checkpoint_bytes,'files':files},indent=2))
    assert compileall.compile_dir(ROOT/'scripts',quiet=1)
    assert compileall.compile_dir(ROOT/'configs/experiments/stage2a',quiet=1)
    subprocess.run(['bash','-n',str(ROOT/'scripts/run/run_stage2a.sh')],check=True)
    resources=json.loads((RAW/'setup/resources.json').read_text())
    costs={'resource_download_bytes':sum(r['download_bytes'] for r in resources),'unpacked_resources_bytes':sum(r['unpacked_bytes'] for r in resources),'download_unpack_hash_seconds':sum(r['fetch_unpack_hash_seconds'] for r in resources),'linux_boot_seconds_excluding_instantiation':boot['linux_boot_seconds'],'boot_to_exit_including_instantiation_seconds':boot['linux_boot_seconds']+boot['restore_or_instantiate_seconds'],'checkpoint_creation_seconds':boot['checkpoint_creation_seconds'],'checkpoint_bytes':checkpoint_bytes,'restore_instantiate_seconds':restore['restore_or_instantiate_seconds'],'aggregate_o3_host_seconds':boot['o3_host_seconds'],'off_o3_host_seconds':restore['o3_host_seconds'],'aggregate_over_off_ratio_single_trial':boot['o3_host_seconds']/restore['o3_host_seconds'],'aggregate_o3_instructions':boot['o3_total_instructions'],'aggregate_o3_instructions_per_host_second':boot['o3_instructions_per_host_second'],'boot_peak_rss_kib':boot['peak_rss_kib'],'restore_peak_rss_kib':restore['peak_rss_kib'],'targeted_run_peak_rss_kib':target['peak_rss_kib'],'targeted_o3_host_seconds':target['o3_host_seconds'],'targeted_trace_host_interval_seconds':trace['host_trace_interval_seconds'],'trace_uncompressed_bytes':trace['uncompressed_bytes'],'trace_gzip_bytes':trace['gzip_bytes'],'extrapolated_host_seconds_at_measured_aggregate_rate':{str(n):n/boot['o3_instructions_per_host_second'] for n in [10_000_000,100_000_000,1_000_000_000]},'caveats':['Single trial per mode; overhead includes framework statistics/console costs.','KVM usePerf=False: boot instruction/cycle counts are unavailable, not zero measurements.','Instruction-rate extrapolations are not measured durations and do not transfer automatically to other workloads.','KVM calibrated guest TSC and O3 time need not share a frequency; ftrace timestamps are used for ordering, not cycle cost.']}
    (OUT/'computational_costs.json').write_text(json.dumps(costs,indent=2))
    checks=[
        f"{len(previous['files'])} prior tracked files, two executables, sixteen Stage 1 trace archives and both clean source trees verified unchanged",
        'Official Linux 5.4.49 / Ubuntu 18.04 image boots and guest shell commands complete under the existing executable',
        'O3 take-over, one core, TournamentBP, 32/32/512 KiB, eight ways, 64-byte lines and LRU verified in generated configuration and native counters',
        f"Two fork-created guest processes (PIDs 1136 and 1137), CPU affinity zero, twelve deterministic turns, {boot['scheduler_markers']} independently correlated scheduler markers",
        'PID/address-space/kernel semantics documented; actual CR3 write observed; hardware ThreadID and ExecAsid explicitly rejected as process identifiers',
        '24 ordered guest work markers and native retired-user counters checked; twelve bodies retire 4600 user instructions in 5273 cycles',
        'Boot plus two restored runs reproduce all marker counters; two comparisons of 43184 non-host counters each have zero differences',
        'Download, boot, checkpoint, restore, O3, memory, instrumentation and bounded trace costs measured and recorded separately from extrapolations',
    ]
    status={'stage':'2A','status':'PASS','criteria':[{'number':i+1,'status':'PASS','evidence':s} for i,s in enumerate(checks)],'successful_full_system_runs':3,'preserved_other_attempts':len(data['runs'])-3,'methodology':'Full-system Linux scheduler context switches between fork-created process domains; separate shared kernel domain for future ownership semantics. No isolation implemented.','source_changes_required':False,'new_simulator_builds':0,'previous_stages_preserved':True,'stage2b_started':False,'remaining_stage2a_blockers':[],'limitations':['Only one targeted CR3 write directly sampled; no complete CR3-to-PID map or automatic fetch-time domain owner is implemented.','No per-domain predictor ownership mechanism or security isolation claim.','Guest kernel uses mem=512M over the original 16 GiB DDR4 backing; restoration therefore touches roughly 16 GiB host memory.','Checkpoint restores architecture, devices and memory, not classic cache lines/LRU or Tournament state.','Per-body retired user instructions are measured; exact retired-user counts between every raw scheduler switch are not available.','Outstanding predictions/fetches at each domain boundary have not been individually enumerated in FS; Stage 1 lifetime handling remains applicable.','No statistically precise host overhead or final workload performance claim.'],'costs_file':'results/processed/stage2a/computational_costs.json'}
    (ROOT/'reports/STAGE2A_STATUS.json').write_text(json.dumps(status,indent=2))
    rows='\n'.join(f"| {r['name']} | {r['host_wall_seconds']:.3f} | {r['o3_host_seconds']:.3f} | {r['peak_rss_kib']} | {r['body_user_instructions_total']} | {r['body_cycles']} |" for r in good.values())
    report=f'''# Stage 2A report

**PASS: full-system execution-domain feasibility established.** All eight criteria pass. No gem5 source changes, new simulator builds, predictor isolation, replacement-policy changes, application combinations or Stage 2B work were performed. The validated Stage 1 executable is reused without modification. See `STAGE2A_STATUS.json` for explicit scope and limitations.

## Validation results

{chr(10).join(f'{i+1}. PASS — {s}.' for i,s in enumerate(checks))}

Guest domain A is PID 1136 and B is PID 1137, with distinct address spaces created by `fork()`; B's parent is A. Both run on CPU 0, named `s2a-A/B`. Blocking pipes enforce A0,B0,...,A5,B5. Independent Python arithmetic validates every cumulative output: final A=588 and B=15295377651975089524. Linux ftrace validates the current scheduled PID at every guest trace marker; it records {boot['scheduler_switches']} switches overall and {boot['direct_switches_between_domains']} direct switches between these PIDs. These are real guest scheduler events, rather than changes to gem5 hardware thread IDs. All 24 workbegin/workend markers occur in the expected order. The twelve bodies retire exactly {boot['body_user_instructions_total']} user instructions and {boot['body_cycles']} O3 cycles in every accepted run. Per-body counts are in `results/processed/stage2a/validation.json`; inter-marker transition gaps include kernel work and user-side synchronization, and are not labeled pure context-switch overhead.

The two restored runs reproduce the booted run exactly on 43,184 non-host counter comparisons each, with zero differences. Host-dependent counters are excluded. This includes instruction/cycle/cache behavior at all ROI markers. Reproducibility is conditional on the pinned checkpoint, kernel, disk, configuration, workload, seed and CPU path. It demonstrates repeatable cold-start/prefix warm-up, not saved predictor or resident-cache state.

## Measured costs

| Run | Total host s | O3 host s | Peak RSS KiB | Body user instructions | Body cycles |
| --- | --- | --- | --- | --- | --- |
{rows}

Resource downloads total {costs['resource_download_bytes']:,} bytes: disk gzip 688,119,691 and kernel 26,557,912. Unpacked disk is 2,147,483,648 bytes. Fetch, unpack and checksum work took {costs['download_unpack_hash_seconds']:.3f} s combined. Boot reached the guest checkpoint exit in {costs['boot_to_exit_including_instantiation_seconds']:.3f} s including instantiation ({costs['linux_boot_seconds_excluding_instantiation']:.3f} s after instantiation); checkpoint creation took {costs['checkpoint_creation_seconds']:.3f} s and stores {checkpoint_bytes:,} bytes. Restored instantiation took {costs['restore_instantiate_seconds']:.3f} s. The original DDR4_2400_16x4 one-rank 16 GiB geometry is retained, but Linux sees only 512 MiB via `mem=512M`; the high restored RSS reflects serialization of the entire backing range.

Aggregate O3 execution retired {boot['o3_total_instructions']:,} instructions in {boot['o3_host_seconds']:.3f} host s ({boot['o3_instructions_per_host_second']:,.1f} instructions/s), including setup, synchronization, kernel, ftrace and serial-console collection. Aggregate/off ratio is {costs['aggregate_over_off_ratio_single_trial']:.4f} in one trial, not a statistically established overhead estimate. Boot instruction rate is unavailable with KVM `usePerf=False`; its zero counters are not used as measurements. A preceding Atomic trial measured 1,639,828 instructions/s at a 101.40 s snapshot (166,283,412 instructions, 0.100218 simulated s), and was stopped after 165.276 host s to use verified KVM acceleration.

The targeted first A-to-B handoff trace stores {trace['uncompressed_bytes']:,} raw bytes, compressed losslessly to {trace['gzip_bytes']:,}; its bounded interval took {trace['host_trace_interval_seconds']:.3f} host s. It contains a CR3 write to `0x19f44000` at tick 2867253202674, commit sequence 3287358, kernel PC `0xffffffff8104253c` (`load_new_mm_cr3`, mapped with `addr2line`). ExecAsid remains zero: the generic X86 implementation does not provide a useful process ASID. This single trace supports the address-space transition, not a complete CR3/PID mapping. Exact records and hashes are in `targeted_trace.json` and the raw gzip archive.

At the measured aggregate rate, extrapolated times are {10_000_000/boot['o3_instructions_per_host_second']:.1f} s for ten million instructions, {100_000_000/boot['o3_instructions_per_host_second']:.1f} s for one hundred million, and {1_000_000_000/boot['o3_instructions_per_host_second']/60:.1f} min for one billion. These are arithmetic estimates, not measured workload durations. Use one reusable post-boot checkpoint, serial restores to stay within host RAM, a controlled O3 warm-up prefix, aggregate measurements and only narrowly bounded traces for Stages 2B–2D. Avoid verbose console collection in later timed regions. Capacity changes require a separately documented baseline.

## Failures and resolved issues

All six other attempts remain under `results/raw/stage2a`: an initial invalid Python `None` prefetcher (fixed to SimObject `NULL`); a 16 GiB exposed-memory Atomic initialization trial stopped at 102.626 s; the reduced-memory Atomic cost trial; two KVM trials with `nosmp` that disabled I/O APIC setup and stalled at IDE probing; and the first restore, which asserted `Fetch::startupStage priorityList.empty()` when switching before pending startup callbacks. Calling `m5.simulate(0)` after restore and before take-over fixes startup ordering without a source change. One interrupted KVM trial ended with signal 11; the restore assertion ended with signal 6. These are failed attempts, not accepted samples. WSL core-capture handling increased failure cleanup time; later runs restrict their process core dump settings. A nested inline source-reading command also failed shell quoting and was replaced with file-based analysis. `logs/stage2a/INCIDENTS.md` lists these distinctions.

KVM exists but was inaccessible to the user's ordinary groups. A root launcher adds the device group only to its process group list, drops to UID 1000 before gem5, and makes no persistent account/device changes. `usePerf=False` avoids unavailable perf counters. A single event queue with `sim_quantum=0` avoids the library's parallel-KVM quantum adding one millisecond to classic ROI exit events. Removing `nosmp`, while retaining one configured core and `maxcpus=1`, restored normal APIC/IDE boot. No packages, kernels, disks or simulator binaries were compiled for these fixes.

## Domain semantics, limitations and next-stage recommendation

Use **actual full-system Linux scheduling**, with PID/task identity primary and address-space identity tracked separately. Reserve a distinct kernel owner for future predictor work; do not assign all kernel branches to the last user process. Kernel threads may borrow an address space; threads may share one; KPTI can introduce extra CR3 writes. This experiment disables KPTI and KASLR for validation, and does not claim arbitrary Linux configurations are already supported. Ftrace supplies scheduler order; its guest clock is not assumed identical to gem5 ticks, particularly across KVM/O3 TSC calibration changes. Native gem5 ticks/cycles are used for CPU measurements.

The framework currently identifies the scheduled test process at guest markers and bounded trace events. Automatic fetch-time ownership of every branch, full PID/CR3 mapping, exact per-switch user-instruction boundaries and enumeration of all outstanding speculation/cache requests at FS switches remain future instrumentation work. They are not approximated from ThreadID, ASID zero or branch PC alone. Stage 1 established that speculative requests can outlive squash; future ownership must be snapshotted on prediction/request creation and survive kernel entry, scheduling and delayed completion. `docs/execution_domain_semantics.md` identifies precise existing source hooks. No explicit modeled-transition substitute was needed because real full-system operation is validated.

## Reproduction and preserved artifacts

Use `docs/full_system_setup.md` for actual commands and resource URLs. Essential artifacts: this report/status, the two requested documents, `configs/experiments/stage2a/full_system.py`, `benchmarks/source/stage2a/alternating.c`, run/setup/analysis scripts, all raw run manifests/configurations/statistics/guest consoles, `results/processed/stage2a/validation.json`, `computational_costs.json`, `targeted_trace.json`, and `checkpoint_inventory.json`. Large resources/checkpoint stay in native WSL paths identified by inventories; the 11.91 MB lossless targeted trace is preserved in project raw results. No `patches/stage2a` directory is needed because source was unchanged. Previous 570 tracked artifacts, two binaries, sixteen old trace archives and both pinned source trees were hash/status verified. Changes are committed locally only.
'''
    (ROOT/'reports/STAGE2A_REPORT.md').write_text(report)
    audit={'previous_tracked_files_verified':len(previous['files']),'previous_trace_archives_verified':len(old_traces),'previous_binaries_verified':2,'source_heads':heads,'all_run_config_snapshots_and_output_hashes_verified':True,'python_compilation_passed':True,'shell_syntax_passed':True,'checkpoint_files':len(files),'all_passed':True}
    (OUT/'final_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps({'status':'PASS','criteria':8,'successful_runs':3,'checkpoint_bytes':checkpoint_bytes,'costs':costs}))
if __name__=='__main__':main()
