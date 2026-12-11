"""Assemble the Stage 1 report from preserved measured artifacts; no simulation."""
import csv
import json
from common import ROOT

P = ROOT / 'results/processed/stage1'
def read(name):
    return json.loads((P / name).read_text())
def table(rows, columns):
    labels = [label for key, label in columns]
    lines = ['| ' + ' | '.join(labels) + ' |', '| ' + ' | '.join(['---']*len(labels)) + ' |']
    for row in rows:
        values=[]
        for key, label in columns:
            value=row.get(key, '')
            if isinstance(value, float): value=f'{value:.6g}'
            values.append(str(value))
        lines.append('| ' + ' | '.join(values) + ' |')
    return '\n'.join(lines)

def main():
    integrity=json.loads((ROOT/'environment/stage1_integrity.json').read_text())
    reconstruction=json.loads((ROOT/'environment/stage1_patch_reconstruction.json').read_text())
    patch=json.loads((ROOT/'patches/stage1/current.json').read_text())
    equivalence=read('equivalence.json'); accounting=read('accounting_checks.json')
    software=read('software_checks.json'); directed=read('directed_v2_validation.json')
    traces=read('trace_summary.json'); native=read('native_application_checks.json')
    summary=read('summary.json')
    assert integrity['all_passed'] and integrity['original_stage0_preserved']
    assert reconstruction['patch_applies_to_clean_pinned_source'] and reconstruction['reconstructed_sources_match']
    assert equivalence['all_equal'] and equivalence['accounting_passed']
    assert len(equivalence['comparisons'])==12 and all(c['equal'] for c in accounting)
    assert software['all_passed'] and software['stage1_tests_passed']==8
    assert directed['all_required_behaviors_observed'] and len(native)==3
    assert integrity['successful_run_manifests_verified']==30 and len(traces)==15
    apps=[r for r in summary if r['name'].startswith('applications/')]
    directed_rows=[r for r in summary if r['name'].startswith(('directed/','directed_v2/'))]
    columns=[('name','Workload'),('retired_instructions','Retired instructions'),('cycles','Cycles'),('ipc','IPC'),('branch_mpki','Branch MPKI'),('l1i_mpki','L1I MPKI'),('l1d_mpki','L1D MPKI'),('l2_mpki','L2 MPKI'),('l1i_replacements','L1I valid evictions')]
    app_table=table(apps,columns)
    benchmark='''# Preliminary application characterization

These are whole-program, single-core X86 O3 feasibility measurements, including static libc, initialization, algorithm execution, output and termination. They use aggregate instrumentation and seed 5489. MPKI is the relevant native count divided by retired instructions times 1000; IPC is retired instructions / cycles. Per-level replacement counts, raw denominators, commands and hashes are in `results/processed/stage1/summary.csv` and each run manifest.

'''+app_table+'''

Source: MiBench public mirror https://github.com/embecosm/mibench, pinned revision `0f3cbcf6b3d589a2b0753cfb9289ddf40b6b9ed8`. Sparse retrieval and exact static GCC commands are preserved in the fetch/build scripts and `benchmarks/source/stage1/application_sources.json`. Upstream notices are preserved under `benchmarks/source/stage1/licenses/`; the Patricia notice is terse and should not be interpreted as a stronger licensing assurance. The original mirror is unchanged. A separate Patricia copy removes one unused obsolete RPC header, with a saved patch and original compile failure.

Native validation independently checked 10,000 descending qsort results, 20 Dijkstra shortest paths against a heap-based reference and path sums, and 10,440 Patricia membership results over 451 distinct keys including the default key. Simulator stdout and stderr match native execution byte for byte. Patricia unconditionally returns exit 1 upstream: that expected guest status is recorded explicitly, not hidden as a normal exit 0.

Whole-run distinct committed 64-byte virtual code lines are qsort 784 (49 KiB), Dijkstra 810 (50.625 KiB), and Patricia 1067 (66.6875 KiB). These are unique code footprints, not temporal working sets or simultaneous cache residency. Patricia has substantial observed instruction-cache pressure (1,060,298 L1I misses and 1,033,368 valid evictions) and merits later algorithm-ROI analysis. Qsort is dominated more by data misses and branch difficulty; Dijkstra provides a useful low-L1I-pressure comparison. Diversity and feasibility motivate retaining all three. No application trace provenance or speculative pollution causality is inferred from these aggregate runs. Runtime/library/IO effects and small inputs limit generalization; these are preliminary workloads, not final research results.
'''
    (ROOT/'docs/benchmark_characterization.md').write_text(benchmark)
    evidence=[
        '138 original tracked artifacts and reference executable hashes preserved; environment/stage1_integrity.json',
        'Separate instrumented worktree compiled successfully; logs/stage1/build.log; clean-patch reconstruction matches ten source files',
        '12 original/off/aggregate/trace comparisons across four Stage 0 workloads; no architectural or output differences',
        'Prediction, IEW resolution, recovery, retirement and discard populations reconciled; eight independent Python tests',
        'All cache levels reconcile against compatible native counters; L1I independent unfiltered LRU replay',
        'Request-level ancestry and consumer provenance established; baseline L1I coverage 93.9458%; mixed and unknown retained',
        f'{len(accounting)} native accounting checks; 495 event partitions; 90 metadata partitions; 16 lossless trace checks',
        'A-F original directed tests and G/H version 2 demonstrate all eight intended behaviors; original G/H negatives retained',
        'Three dumps and exact ROI markers validated; resident cache state preserved and crossing requests explicitly retained',
        'Full-system Linux actual scheduler transitions recommended; source-grounded explicit-transition alternative documented',
        'Three MiBench applications compiled, simulated and independently output-validated',
        'Scripts, patches, manifests, raw statistics, local lossless traces, figures, reports and inventory preserved',
    ]
    status={
        'stage':1,'status':'PASS','scope':'Validated single-core X86 classic-cache request-level ancestry and consumer provenance; mixed/unknown explicitly excluded from attributable fraction.',
        'criteria':[{'number':i+1,'status':'PASS','evidence':e} for i,e in enumerate(evidence)],
        'upstream_commit':patch['upstream'],'instrumented_commit':patch['commit'],
        'reference_executable_sha256':integrity['reference_sha256'],
        'instrumented_executable_sha256':integrity['instrumented_sha256'],
        'successful_runs':30,'preserved_failed_simulation_attempts':1,
        'architectural_comparisons':12,'native_accounting_checks':len(accounting),
        'successful_detailed_traces':15,'independent_python_tests':8,
        'remaining_stage1_blockers':[],
        'limitations':['No byte-exclusive wrong-path classification for all traffic; mixed/unknown and merged origins retained.',
          'No avoidable-miss or execution-cost counterfactual; unfiltered LRU validation only.',
          'No full-system boot, real scheduler experiment, domain isolation, multicore or alternative policy implemented.',
          'Applications measured whole-program in aggregate mode; no application-level speculative attribution.',
          'Single-trial host overhead; no confidence intervals or statistically established speedups.',
          'Patch reconstructed against clean pinned source; a second full clean compilation was not performed.',
          'Large gzip event traces are local artifacts excluded from Git; their sizes and hashes are inventoried.'],
        'stage0_preserved':True,'stage2_started':False,
    }
    report='''# Stage 1 consolidated report

Stage 1: **PASS within the explicitly validated request-level provenance scope**. All twelve acceptance criteria are supported below. This is not a claim of exclusive byte-level wrong-path classification, causal cycle cost, security isolation or general workload performance. Mixed, merged and unknown origins remain visible. Stage 0 remains preserved. Stage 2 has not begun.

## Implementation and source provenance

Pinned gem5 v26.0.0.0 upstream: `'''+patch['upstream']+'''`.
Instrumented source: `'''+patch['commit']+'''`.
Reference executable SHA256: `'''+integrity['reference_sha256']+'''`.
Instrumented executable SHA256: `'''+integrity['instrumented_sha256']+'''`.
The full patch and its hash are in `patches/stage1/current.json`. A separate worktree and independently stored build directory preserve the original binary. Modified-dependent compilation succeeded; reconstructing the complete saved patch against clean pinned source produced identical hashes for all ten modified source files. A second full clean compilation was not performed. `scripts/build/build_stage1.sh` supports a source-directory override for reproduction.

Host-only off/aggregate/trace instrumentation observes BPredUnit prediction, IEW actual resolution, fetch recovery/completion and instruction consumers, O3 commit, classic cache command outcomes, MSHR allocation/merge, accepted lower transactions, response/fill, victim selection, invalid allocation, valid eviction, invalidation and replacement touch/reset. A Request extension carries stable IDs and parent IDs across clones. Read-only LRU snapshots distinguish value-changing writes from idempotent operations. Exact ROI host markers add no simulated events. No policy, RNG, predictor update semantics or architectural instruction behavior was changed. Detailed source/file/function/lifetime mappings and the event diagram are in `docs/microarchitectural_event_lifecycle.md`; observer operation and limitations are in `docs/instrumentation_design.md` and `docs/speculative_provenance.md`.

## Acceptance evidence

'''+ '\n'.join(f'{i+1}. **PASS** — {e}.' for i,e in enumerate(evidence))+'''

## Equivalence and independent accounting

Thirty simulations completed successfully, plus one preserved failed enabled Hello probe. The four Stage 0 branch/cache workloads were run with the original executable and instrumented off, aggregate and trace modes. All twelve complete non-host counter and output comparisons pass; branch comparisons include 1,700 counters. The fresh reference outputs also match preserved Stage 0 measurements. A corrected Hello probe matches all 1,702 comparable counters. Host time is excluded from architectural equivalence.

All 342 main native accounting checks pass, in addition to 112 equivalence-run accounting checks. Fifteen successful detailed traces reconcile aggregate/event counters, request identities and the independent unfiltered set/way/timestamp LRU model. Integrity checks pass for 495 exhaustive event partitions, 90 metadata-value partitions, 30 manifest hash sets and eight distinct workload binaries. Eight Python tests pass; Python compilation and syntax checks on thirteen shell scripts pass. Native `overallHits/Misses` sum selected demand/prefetch classes, while observer accesses cover all commands: reconciliation uses compatible per-command native totals. A zero-suppressed registered count is derived as zero only when registration is independently established in another dump of that run; such keys are explicitly listed. No arbitrary missing metric is silently replaced with zero.

## Actual speculative and cache observations

The whole-program reference branch trace contains 6,496,103 events, 519,448 virtual fetch-request creations and 519,423 L1I accesses. It records 519,132 predictions, 410,422 executed resolutions, 383,617 committed branches and 135,514 discarded predictions, with one pending prediction. These populations differ and are not interchangeable. Maximum observed unresolved branches is 27. Prediction-to-IEW-resolution pairing coverage is 79.0593%; mean paired latency is 3,659.067338 ticks (10.988 CPU cycles at 333 ticks/cycle), and the maximum is 443,223 ticks. Committed-pair mean is 3,750.449425 ticks (11.263 cycles). Latency figures separately label whole-run and ROI-contained pairs.

L1I ancestry attribution coverage is 93.9458%, leaving 6.0542% mixed/unknown. Eligible request-level categories include no relevant ancestry, subsequently confirmed ancestry and mispredicted-branch-associated origins; they do not certify every byte in a fetch exclusively wrong-path. The branch trace contains 195 wrong-associated L1I fill calls and 58 valid evictions. In a stricter nonmerged subset, 175 of those fills and 51 evictions occur after the matching actual fetch squash, although their originating request was created earlier. `post_squash_effects.json` preserves twelve concrete request/ancestor/event/tick examples. This verifies requests and cache effects can outlive recovery.

There are 126,645 wrong-associated L1I metadata touch operations; actual timestamp changes and same-value writes are separately tabulated. Later committed instruction requests hit 8,643 times on 92 unique physical line addresses while observed wrong-associated allocations remain resident. One first later miss targets a previously wrong-associated victim. These establish observed association, residency and reuse, not that an eviction caused an avoidable miss or a measurable cycle penalty. No filtered shadow-cache counterfactual was used. The independent shadow model validates the identical unfiltered stream only; timing and execution feedback would limit any later replay counterfactual.

## Directed validation and ROI

All rows below measure only the marked ROI. Native outputs match simulated outputs. MPKI denominators are retired ROI instructions; the full raw-count columns are in `summary.csv`.

'''+table(directed_rows,columns)+'''

A/B distinguish predictable and difficult conditional branches (43 versus 4,127 ROI mispredictions). C observes distinct placed paths. D requests 1,024 distinct instruction lines in its ROI, exceeding the 512-line L1I capacity, with 12,319 native L1I misses. E observes 1,024 valid set-zero evictions with incoming requests tied to nine page-aligned conflict functions. F observes 157 wrong-associated ROI L1I accesses, all hits; zero new misses does not imply zero speculative activity.

Original G/H did not demonstrate the stricter intended nested ancestry / reuse-after-recovery behavior. Their negative validation and raw outputs remain. Separate version 2 uses a dependent load chain and two aligned assembly conditionals. G observes both explicit conditional ancestors concurrently, maximum twelve unresolved branches, and 510 controlled recoveries. H observes both conditional ancestors, maximum six unresolved, 505 controlled recoveries, and 768 useful reuse requests after recovery. Independent expected checksums G=3104 and H=14016 match. Combined A-F plus G/H-v2 validation passes. Original `validate_directed.py` intentionally still reports its negative G/H checks; the consolidated validator is `validate_directed_v2.py`.

ROI attribution coverage ranges from 87.3255% (G-v2) to 99.8775% (D); mixed/unknown fractions are retained per event type. Resetting counters preserves warm cache/predictor state and does not drain outstanding traffic. For A, resident L1I lines remain 458 across the start reset and 459 across the end reset. Two accepted outstanding fetches cross the start and one crosses the end; two unresolved branches cross the start. One L1I allocation/fill in the ROI originates before the ROI. All three statistics dumps and exact trace markers are retained. Virtual request creations never observed entering L1I have explicitly unknown completion lifetimes and are not counted as accepted outstanding cache requests. See `docs/roi_methodology.md`.

## Applications

'''+app_table+'''

All application rows are **whole-program aggregate** measurements. Three independent native validators pass; simulator outputs match native outputs. Source, build options, expected guest exit, input and binary hashes are preserved. Patricia has 1,060,298 L1I misses and 1,033,368 valid evictions; qsort has high data-cache and branch MPKI; Dijkstra has low instruction-cache MPKI. Whole-run distinct committed code footprints are 784, 810 and 1,067 lines for qsort, Dijkstra and Patricia respectively. These unique footprints are not temporal working sets. `docs/benchmark_characterization.md` explains selection, legitimate public source, notices, portability, library/IO effects and suitability limits. No aggregate application correlation is treated as speculative pollution causality.

## Execution-domain methodology

Recommend full-system X86 Linux with actual scheduler transitions as the primary later method for OS-domain claims. Explicit modeled transitions are feasible for a separately scoped controlled experiment, but require defined domain identity, address-space identity, transition order, outstanding speculation, predictor table/history ownership and shared-cache semantics. Thread/context IDs and changing an SE process do not establish an OS context switch. The inspected X86 CR3 path flushes non-global ITB/DTB entries; this is neither predictor isolation nor a complete domain-transition detector. No full-system boot or domain implementation is claimed. `docs/domain_isolation_feasibility.md` compares both approaches and costs.

## Host cost, storage and figures

Single-trial host timings are recorded separately, excluding compression/hash time. On the branch workload, original/off/aggregate/trace times are 4.404/4.387/4.757/29.873 seconds: aggregate is approximately 1.08 times reference and trace 6.78 times. Other workloads vary; ratios below one are measurement variation, not established speedups. There are no confidence intervals.

Sixteen locally retained gzip traces, including the failed partial probe, total 588,902,158 bytes from 5,170,921,787 uncompressed bytes. All compressed and decompressed SHA256 checks pass. Large gzip traces are deliberately excluded from Git, but remain under `results/raw/stage1`; `trace_storage.json/csv` inventories paths, sizes and both hashes. Reproduction must retain/copy these local artifacts or regenerate them. Per-run statistics, commands, seeds, executable/config/benchmark hashes and outputs are preserved alongside them.

Ten scientific figures are available as PNG and SVG under `results/figures/stage1`, with supporting CSVs: branch behavior, latency, misses/evictions, provenance, effects relative to resolution, metadata activity, coverage, equivalence, host overhead and applications. A standalone source-grounded event pathway is also included. Tables and plots explicitly label whole-program versus ROI populations. The before/after-resolution figure differs intentionally from the stricter after-fetch-squash evidence above.

## Errors, limitations and reproduction

`logs/stage1/INCIDENTS.md` preserves shell quoting and patch-anchor errors, failed upstream fetches, Patricia's obsolete unused RPC header, its expected exit 1, the failed first enabled probe caused by an unset instruction-size query, original G/H negative attempts and the zero-suppressed-statistics parser correction. The safe X86 PC-state size accessor replaced the failing observer query before all accepted runs. No failed result was silently relabeled as successful.

There are no remaining blockers to this Stage 1 scope. Precise exclusive byte-level wrong-path provenance remains unavailable for some requests; mixed/unknown classification, shared buffers, merges, unfinished consumers and unrelated squashes limit stronger claims. Secondary-cache accounting is established, but complete secondary-effect provenance is not. Multicore, complete security isolation, execution-domain implementation, final research benchmark selection and avoidable-cost counterfactuals remain outside this stage. The meaningful quantified eligible request-level provenance satisfies criterion 6; any subsequent claim requiring all-event exclusive wrong-path identity must be treated as unresolved.

Use `docs/STAGE1_README.md` for exact build, run, analysis, validation and reconstruction commands. `reports/STAGE1_STATUS.json` is the machine-readable acceptance record. `reports/STAGE1_DELIVERABLES.txt` inventories Stage 1 artifacts including local traces. Detailed methodology is in the nine Stage 1 documents; the original Stage 0 README, reports, source and raw results are unchanged. No Stage 2 isolation mechanism, new replacement policy or mitigation was implemented.
'''
    (ROOT/'reports/STAGE1_REPORT.md').write_text(report)
    (ROOT/'reports/STAGE1_STATUS.json').write_text(json.dumps(status,indent=2)+'\n')
    paths=[]
    for p in ROOT.rglob('*'):
        if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts:
            rel=p.relative_to(ROOT).as_posix()
            if 'stage1' in rel.lower(): paths.append(rel)
    (ROOT/'reports/STAGE1_DELIVERABLES.txt').write_text('\n'.join(sorted(set(paths+['reports/STAGE1_DELIVERABLES.txt'])))+'\n')
    print(json.dumps({'status':'PASS','criteria':12,'successful_runs':30,'native_checks':len(accounting),'inventory_files':len(paths)}))

if __name__=='__main__': main()
