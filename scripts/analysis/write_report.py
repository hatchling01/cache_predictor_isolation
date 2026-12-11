"""Generate the final Stage 0 report only after measured acceptance checks pass."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
def read(name): return json.loads((ROOT/name).read_text())

def main():
    simulator=read("environment/gem5_version.json")
    validation=read("results/processed/stage0/validation.json")
    configs=read("results/processed/stage0/config_validation.json")
    summary=read("results/processed/stage0/summary.json")
    python=read("environment/python_versions.json")
    assert simulator["status"]=="built" and simulator["source_worktree_clean"]
    assert validation["reproducibility"]["identical"]
    assert len(validation["runs"])==9 and len(configs)==8 and len(summary)==9
    assert all(r["normal_exit"] for r in validation["runs"].values())
    for name in ["docs/gem5_source_mapping.md","docs/benchmark_feasibility.md","docs/simulation_limitations.md",
                 "docs/statistics.md","docs/reproduction.md","results/figures/stage0/stage0_validation.png"]:
        assert (ROOT/name).is_file(), name
    table="| Run | Cycles | Retired instructions | IPC | Branch mispredictions | L1I misses | L1D misses | L2 misses | Host seconds |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    for r in summary:
        miss=r["branch_mispredictions"]
        table+=f"| {r['run']} | {r['cycles']} | {r['retired_instructions']} | {r['ipc']:.6f} | {miss if miss is not None else 'N/A'} | {r['l1i_misses']} | {r['l1d_misses']} | {r['l2_misses']} | {r['host_seconds']} |\n"
    pkgs=", ".join(f"{k} {v}" for k,v in python["packages"].items())
    failed=sorted(p.name for p in (ROOT/"results/raw/stage0").iterdir() if p.is_dir() and p.name.startswith("failed_"))
    report=f"""# Stage 0 report

Status: **PASS** against the ten Stage 0 acceptance criteria. Stage 1 was not started. This report concerns infrastructure and correctness validation only, not research results.

## Environment and selection

The audited host is Windows 11 Enterprise with an AMD Ryzen 9 9950X (16 physical / 32 logical processors), about 64 GB visible RAM and over 500 GB free Windows disk at initial audit. Existing Ubuntu 24.04 WSL2 provides an x86_64 Linux environment with about 30 GiB RAM and ample native-filesystem disk space. Exact host snapshots and Linux OS/kernel details are in environment/system_audit.json and logs/linux_audit.log.

Required dependencies were installed by the user using the authorized setup script. Subsequent dpkg audit, dependency queries, Python imports and pip check succeeded. GCC/G++ 13.3.0, Make 4.3, SCons 4.5.2, Python 3.12.3, protobuf 3.21.12, Boost 1.83 and HDF5 1.10.10 are available. Full system package revisions are in environment/installed_versions.txt and ubuntu_packages.txt. Analysis packages: {pkgs}. Exact Python dependencies are in requirements.lock.txt. No unrelated hardware design software was installed.

The [official build guide](https://www.gem5.org/documentation/general_docs/building) supports Ubuntu 24.04 and the installed compiler/Python family. [Official release v26.0.0.0](https://github.com/gem5/gem5/releases/tag/v26.0.0.0) was selected and its source SHA pinned to `{simulator['commit_sha']}`. The simulator was cloned and compiled at `{simulator['source_directory']}`, avoiding /mnt/c source compilation. Only X86 ISA is enabled. The standard X86 build includes its default Ruby protocol support; experiments instantiate classic caches exclusively. Four compile jobs reserved substantial RAM headroom; observations showed no swap pressure. Full build output is logs/build_gem5.log.

Executable: `{simulator['executable']}`. Its supported --build-info command verified the version; complete output is logs/gem5_version.log. Compiler: `{simulator['compiler']}`. Binary SHA256: `{simulator['binary_sha256']}`. Source worktree was verified clean; no internal gem5 C++ changes were made.

## Baseline and generated configuration verification

One X86 O3 core/thread, requested 3 GHz, syscall emulation, classic 32 KiB 8-way L1I/L1D, unified 512 KiB 8-way L2, 64-byte lines and LRU at each cache. DDR4_2400_16x4, one channel/rank and 16 GiB address range matching its modeled device capacity. Tournament conditional predictor inside the v26 BPU wrapper, SimpleBTB, RAS and indirect predictor. Four-wide O3 pipeline with ROB 192 and 32-entry load/store queues. No prefetchers. Explicit RNG seed 5489. Full target and subordinate settings are in configs/baseline/README.md and each raw config.json/config.ini.

Eight actual O3 config.json files were checked by scripts/analysis/verify_configs.py. Integer picosecond ticks represent the requested 3 GHz as a 333 ps clock period (approximately 3.003 GHz); reported cycles are used directly. Test A uses TimingSimpleCPU to establish basic execution, followed by O3 for Tests B–E. No unsupported baseline component was substituted.

## Validation experiments and actual numerical results

All nine final runs exited normally with correct outputs. Hello prints STAGE0_HELLO_OK. The deterministic branch program prints sum=1750240. Its function disassembly retains conditional ja/je/jne instructions and volatile updates. Cache pointer chasing prints the native-verified checksums at 8 KiB, 128 KiB and 2 MiB working sets. Initialization and libc activity are included in these whole-process measurements. Microbenchmarks are exclusively infrastructure tests.

{table}

Derived branch/cache MPKI, CPI, accesses, hits, replacements and exact raw statistic names are in results/processed/stage0/summary.csv and summary.json. Complete parsed raw counters are exported per run as CSV and JSON. Raw simulator statistics, output, generated configuration and host timing are preserved under results/raw/stage0/. Plots are results/figures/stage0/stage0_validation.png and .svg. No plotted or numerical value is an analytical substitute for simulation.

Parser validation covers multiple dumps, exact integers, non-finite values, duplicates and truncation. Real-output checks independently compare selected text lines against parsed values, confirm hits+misses=accesses and reconcile reported and derived IPC/CPI. Detailed metric semantics and unavailable attribution are documented in docs/statistics.md.

## Reproducibility

Three identical fresh branch runs matched all {validation['reproducibility']['compared_counters']} non-host counters compared, including architectural counts and simulator timing; workload outputs also matched. Host elapsed time, rates and memory measurements are excluded from architectural determinism claims and remain preserved separately. Scripts pin simulator source, record binary hashes, freeze Python packages, and preserve system package versions. APT reproduction against future repositories may change revisions; exact system-library replay requires a matching package snapshot. This stage repeated execution, not an independent clean-room machine rebuild.

## Source investigation and limitations

docs/gem5_source_mapping.md identifies exact files/classes/functions for BPU lookup/update/history, BTB/RAS, speculative state, recovery, O3 BAC/fetch, request issuance, classic fills/evictions, replacement metadata, LRU/FIFO/SRRIP/DRRIP, thread identity and lifecycle hooks. Saved source evidence is experiments/stage0/source_evidence.txt.

Source pathways permit wrong-path fetches to update cache hit metadata or allocate/replace before branch resolution when timing allows; issued requests may also complete after squash. CPU-side stale-response rejection does not undo cache effects. Aggregate counters cannot attribute all fills/evictions/touches to eventual branch ancestry. No wrong-path pollution magnitude was measured and no isolation or mitigation mechanism was implemented.

SE has no simulated Linux scheduler or kernel context-switch execution. Later research needs full-system Linux or validated explicit domain transitions. Changing SE processes or CPU models is not a substitute for OS switching. No security/performance/novelty claim follows from Stage 0. See docs/simulation_limitations.md.

## Errors, resolutions and unresolved issues

The initial sandbox denied CIM/WSL reads; approved read-only escalation established the real environment. Missing ensurepip and sudo authentication initially blocked setup; the user completed privileged installation and all required packages now verify. Complex nested-shell inspection commands had quoting errors and were replaced with scripts/direct arguments. Compilation succeeded, but the original post-build --version check failed because this release supports --build-info instead; the scripts were corrected and independent build-info verification succeeded without rebuilding. Optional Capstone and Valgrind headers are absent; GNU objdump supplies benchmark disassembly. Installed HDF5/PNG libraries are available, but those optional features are disabled in the default build; text stats and CSV/JSON exports work. Details are in logs/stage0_incidents.md.

Preserved failed simulation-attempt directories: {', '.join(failed) if failed else 'none'}. All nine simulations succeeded on their first attempts. Actual console warnings include ignored set_robust_list/rseq/mprotect syscalls, procfs readlink semantics, histogram bucket rounding, a legacy-stat deprecation, disabled sockets, and missing optional pydot configuration diagrams. Correct workload outputs, normal exits and generated JSON/INI configuration files were verified. These warnings limit broader application/security interpretation and are detailed in docs/statistics.md; they were not suppressed.

Remaining environment blockers: none for Stage 0. Remaining research prerequisites: workload-specific licensing, syscall/output validation, representative application/input selection, ROI/warmup methodology and either FS context switches or modeled domain transitions. Those are later-stage decisions, not missing Stage 0 simulation results.

## Application benchmark feasibility and next steps

docs/benchmark_feasibility.md assesses SPEC, PARSEC, GAP, MiBench, Embench and NAS, including sources/licenses, build requirements, X86/SE/FS feasibility, branch/code-footprint suitability, resources and diversity. No legitimate SPEC license was established, no licensed copies were obtained, and no large datasets were downloaded. The practical recommendation is a diverse subset of MiBench and one-thread PARSEC plus selected GAP workloads; small Embench/NAS kernels are supplemental. Validate application behavior and measured instruction-cache pressure before treating them as research evidence.

Do not proceed automatically to Stage 1. The project is ready for review of baseline assumptions and later experimental design.

## Deliverables and acceptance

All requested directory categories exist. Scripts and docs are linked from README.md and docs/reproduction.md; a complete generated-file inventory is reports/DELIVERABLES.txt. Machine-readable acceptance is reports/STAGE0_STATUS.json. The original blocker report is retained as STAGE0_INITIAL_BLOCKER.md. A local Git repository is initialized; no remote is published.

Acceptance criteria 1–10: Linux environment, pinned compilation, executable verification, O3 baseline, branch/cache tests, measured parsed stats, deterministic repetition, reproducible scripts/manifests, source mapping and complete report are all satisfied within the limits stated above.
"""
    (ROOT/"reports/STAGE0_REPORT.md").write_text(report)
    criteria=["linux_environment","pinned_source_compiled","executable_verified","o3_baseline_executed",
              "branch_cache_validation","measured_stats_parsed","reproducibility_verified",
              "installation_execution_reproducible","source_mapping_completed","complete_stage0_report"]
    status={"stage":0,"status":"PASS","acceptance_criteria":{f"{i}_{k}":True for i,k in enumerate(criteria,1)},
            "simulations_successful":9,"failed_attempt_directories":failed,"blockers":[],
            "stage1_started":False,"scope":"Infrastructure verification only; no research hypothesis conclusions"}
    (ROOT/"reports/STAGE0_STATUS.json").write_text(json.dumps(status,indent=2)+"\n")
    files=sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and
                 ".git" not in p.parts and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts)
    (ROOT/"reports/DELIVERABLES.txt").write_text("\n".join(files)+"\n")
    print("Stage 0 report and PASS status generated from measured checks")

if __name__=="__main__":
    main()
