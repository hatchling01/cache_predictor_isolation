"""Offline closure: existing processed data only; no simulator/build invocation."""
from pathlib import Path
import argparse,csv,hashlib,json,re,shutil,subprocess,time,zipfile
R=Path(__file__).resolve().parents[3];D=R/'docs';DATA=D/'data';FIG=D/'figures'
def read(p):return json.loads((R/p).read_text())
def save(p,text):
 p=R/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(re.sub('USER','USER',text,flags=re.IGNORECASE),encoding='utf-8')
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(str(v) for v in row)+' |' for row in rows])
def csvout(name,rows):
 with (DATA/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def data():
 cp=read('results/processed/stage2c/processor_metrics.json');bp={r['label']:r for r in read('results/processed/stage2c/predictor_metrics.json')};ca={r['label']:r for r in read('results/processed/stage2c/cache_metrics.json')};wv={r['label']:r for r in read('results/processed/stage2c/workload_validation.json')};rows=[]
 for r in cp:
  for scope,q in r['intervals'].items():
   z=dict(label=r['label'],condition=r['condition'],mode=r['mode'],seed=r['seed'],interval_units=r['interval_units'],total_units=r['total_units'],role=r['role'],scope=scope,cycles=q.get('elapsed_cycles',q['cycles']),native_cycles=q['cycles'],instructions=q['instructions'],user_instructions=q['user_instructions'],kernel_instructions=q['kernel_instructions'],ipc=q['ipc'],cpi=q['cpi'],turn_user_instructions_median=wv[r['label']]['actual_turn_user_instructions']['median'],conditional_control_mpki=bp[r['label']]['intervals'][scope]['conditional_control_mpki'])
   for cache,name in [('l1icaches','l1i'),('l1dcaches','l1d'),('l2cache','l2')]:
    x=ca[r['label']]['intervals'][scope][cache]
    for key,val in [('accesses',x['overallAccesses']),('misses',x['overallMisses']),('mpki',x['miss_mpki']),('replacements',x['replacements'])]:z[name+'_'+key]=val
   rows.append(z)
 csvout('stage2c.csv',rows)
 s3=read('results/processed/stage3a/consolidated_summary.json');csvout('stage3a.csv',s3['measurements']);interactions=[]
 for cond,expected in [('C',[1795,-5753,-5701]),('D',[62,-18,-194])]:
  for i,scope in enumerate(['roi','total_main','end_to_end']):
   g={(r['policy'],r['mode']):r for r in s3['measurements'] if r['condition']==cond and r['scope']==scope};t0=g['LRU','P0M']['cycles'];tr=g['SRRIP_FP_2bit','P0M']['cycles'];tp=g['LRU','P2']['cycles'];trp=g['SRRIP_FP_2bit','P2']['cycles'];dr=tr-t0;dp=tp-t0;inter=trp-tr-tp+t0
   assert inter==expected[i] and t0+dr+dp+inter==trp
   interactions.append(dict(condition=cond,scope=scope,T0=t0,delta_r=dr,delta_p=dp,interaction=inter,normalized_interaction=inter/t0,T_srrip_p2=trp,lru_isolation_fraction=dp/t0,srrip_isolation_fraction=(trp-tr)/tr,outside_roi_interaction=inter-expected[0]))
 csvout('interaction.csv',interactions);recovery=[]
 for r in read('results/processed/stage2c/post_transition_recovery.json'):
  for w in r['windows']:
   if w['empty_calibration']:continue
   q=w['metrics'];recovery.append(dict(label=r['label'],condition=r['condition'],mode=r['mode'],interval_units=r['interval_units'],seed=r['seed'],domain=w['domain'],turn=w['turn'],window=w['window'],useful_units=w['useful_units'],user_instruction_offset=w['user_instruction_offset_from_outer_marker'],user_instructions=q['user_instructions'],kernel_instructions=q['kernel_instructions'],cycles=q['cycles'],conditional_control_errors=q['conditional_control_mispredictions'],conditional_predictions=q['conditional_predictions'],l1i_misses=q['cache_systemwide']['l1icaches']['overallMisses'],reset_aligned=False))
 csvout('recovery.csv',recovery)
 for stage in ['stage0','stage1']:
  src=R/f'results/processed/{stage}/summary.csv'
  if src.exists():shutil.copyfile(src,DATA/(stage+'.csv'))
 save('docs/data/README.md','# Compact evidence extracts\n\nNew extracts only; original experimental data is unchanged. stage2c.csv contains 66 cases and three scopes; recovery.csv excludes empty calibration windows and is not reset aligned; stage3a.csv contains eight policy/case cells per scope; interaction.csv independently recomputes all six exact contrasts. Stage 0/1 CSVs are original summary copies. No confidence intervals are fabricated. Source: existing stage2c processor/predictor/cache/workload/recovery JSON and stage3a consolidated_summary.json. Generator: scripts/analysis/closure/build.py data.\n')
 print(json.dumps(dict(stage2c_rows=len(rows),validated_cases=len(cp),interaction_checks=6,recovery_windows=len(recovery))))

def docs():
 import importlib.util
 sp=importlib.util.spec_from_file_location('closure_content',Path(__file__).with_name('content.py'));mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
 for name,text in mod.PAGES.items():save(f'docs/{name}/README.md',text)
 names=[('stage0','Baseline'),('stage1','Speculative provenance'),('stage2a','Full-system Linux'),('stage2b','Predictor ownership/isolation'),('stage2c','Controlled characterization'),('stage3a','Replacement interaction'),('architectural_analysis','Architectural implications'),('interaction_model','Exact interaction model'),('mitigation_design','Proposed adaptive design'),('reproducibility','Reproduction'),('limitations','Limitations')]
 nav='\n'.join(f'* [{title}]({name}/README.md)' for name,title in names)
 save('docs/README.md','# Technical documentation\n\n'+nav+'\n\n[Root report](../README.md) · [Figure captions](figures/README.md) · [Compact data](data/README.md). Historical stage reports describe the stage-local scope at the time written; closure pages add later qualifications.\n')
 arch=(D/'predictor_isolation_architectures.md').read_text().replace('# Conditional-direction Tournament configurations','## Actual organization')
 save('docs/stage2b/README.md','# Stage 2B — implemented ownership and isolation\n\n'+arch+'''

![Ownership lifecycle](../figures/03_ownership.svg)
![Five architectures](../figures/04_modes.svg)

Figures 3–4: immutable original-owner lifecycle and logical bank organizations; not physical SRAM layout. Cooperative registration associates verified A/B identities with CR3 before protected work. Privilege classifies kernel separately; PC/privilege disagreement is unknown. ThreadID is never a domain ID. Local-history index is `PC & (entries-1)`; global/choice indices are history-only.

```text
owner = classify(privilege, CR3, verified_registration)
if ambiguous: owner = UNKNOWN
bank = route(mode, owner)
if P1 and protected user changes:
    clear user counters/histories; generation += 1
saved = immutable(owner, bank, generation, pre_prediction_histories)
lookup and speculate using saved bank
train / correct / squash using original saved owner and indices
if P1 generation is stale: suppress writes, release on terminal action
```

Full-bank formula: `2*2048 + 11*2048 + 2*8192 + 2*8192 + 13 = 59405` bits. Half-bank formula: `2*1024 + 10*1024 + 2*4096 + 2*4096 + 12 = 28684`. Two halves match entry budget, not exact bits. Physical packing, ECC, decoder/mux/wire cost and clearing latency are not measured.

Production component verification counted 3,399 assertions, including 3,200 independent reference events, fixed-A/varying-B noninterference, full resets, stale-generation rejection, reverse squash and lifetime closure. Five integration cases validate outputs and 4,600 marked user instructions. P0 matches 43,184 non-host counters. Body cycles P0/P0M/P1/P2/P3: 5,273/5,353/6,744/5,478/5,526, correctness-run observations rather than representative performance.

The old 14 resets versus 11 direct scheduler switches remains qualified: registered-task projection gives 12, and an older baseline trace shows post-exit protected labels on PIE-range PCs, consistent with CR3 reuse. It is not the old P1 ledger; additional resets are not uniquely explained. Stage 2C avoids that export-time reuse by keeping both address spaces alive.

[Report](../../reports/STAGE2B_REPORT.md), [ownership contract](../execution_domain_ownership.md), [production core](../../patches/stage2b/isolation_core.hh), [patch](../../patches/stage2b/isolation/isolation.patch), [tests](../../tests/stage2b/test_isolation.py), [validation](../../results/processed/stage2b/isolation/).
''')
 with (DATA/'stage2c.csv').open() as f:rows=list(csv.DictReader(f))
 primary=[r for r in rows if r['scope']=='roi' and r['seed']=='11' and 'repeat' not in r['label']];measured=[];costs=[]
 for cond in 'ABCD':
  for interval in sorted({int(x['interval_units']) for x in primary if x['condition']==cond}):
   g={x['mode']:x for x in primary if x['condition']==cond and int(x['interval_units'])==interval};ref=float(g['P0M']['cycles'])
   measured.append([cond,interval,f"{float(g['P0M']['turn_user_instructions_median']):,.0f}",*[f"{float(g[m]['cycles']):,.0f}" for m in ['P0','P0M','P1','P2','P3']]])
   costs.append([cond,interval,*[f"{100*(float(g[m]['cycles'])/ref-1):+.4f}%" for m in ['P0','P1','P2','P3']]])
 save('docs/stage2c/README.md','''# Stage 2C — aggregate characterization complete

**Detailed full-system speculative provenance and exact reset-aligned recovery remain unresolved.** 60 primary cases (four conditions × three intervals × five modes), five reversed-polarity B cases and one deterministic repeat: 66 validated simulations, 13 complete five-mode points, 195 matched contrasts. Planned selected detailed traces were not executed; Stage 1 SE evidence does not replace them.

A derived loader accepts a new payload instead of resuming the old fixed continuation. Each condition/interval/input uses one payload-ready KVM checkpoint, identical across modes, with cold O3 predictor/cache state and fixed warm-up. Both processes register before warm-up and remain alive during direct evidence export. Measured arithmetic resets independently of warm-up. Blocking pipes alternate actual guest processes; ftrace corroborates scheduling.

| Condition | Branch construction | Units/process | Intervals | Warm-up |
|---|---|---:|---|---:|
| A | Eight same-outcome branches, 100 bytes | 2,048 | 32 / 256 / 2,048 | 256 |
| B | Eight shared-PC opposing outcomes, 108 bytes | 2,048 | 32 / 256 / 2,048 | 256 |
| C | 32 LFSR branches, 1,813 bytes, period 8,191 | 1,024 | 2 / 32 / 512 | 256 |
| D | 1,024 branches/64-byte blocks, 65,540 bytes | 64 | 1 / 8 / 64 | 1 |

Exact cross-domain local-history PC indices collide. D also aliases within domains: 64 BTB indices, 32 full-bank local-history indices and 16 half-bank indices. It is combined cache/frontend pressure, not a footprint-only experiment. Global indices depend on history, not PC XOR.

## Actual measured turn instructions and ROI cycles

'''+table(['Condition','Units/turn','Median user instructions P0M','P0 cycles','P0M','P1','P2','P3'],measured)+'''

Requested units are not instructions. Fixed completed arithmetic work does not remove loop/marker overhead. First/last nested windows add instrumentation. ROI sums disjoint marked computation including any kernel interruption; main spans first begin to last end including switching; end-to-end adds initialization, registration, warm-up and final handshake, excluding export.

## ROI relative cycle differences against P0M

'''+table(['Condition','Interval','P0','P1','P2','P3'],costs)+'''

Four observed regimes: A exposes reset/relearning and switching under low intended interference; B's shared opposing patterns show aggregate control-error sharing sensitivity, without direction-only FS confirmation; C exposes reduced history/geometry cost; D combines high instruction miss pressure and frontend aliases. P2 can outperform P3 on some finite patterns: narrower history changes aliasing/learning, so capacity alone is not the mechanism. Preserve null and nonmonotonic outcomes.

B long P0M includes 24,586 kernel instructions and 1,231 L1I misses inside B's ROI versus no kernel instructions in medium turns. This interruption cannot be called pure predictor-learning cost. Four nonempty first/last-turn subwindows measure post-marker trajectories, not first instructions after a reset; empty windows are calibration only. Missing instrumentation is reset domain/generation/sequence and retired-user count plus per-owner direction/cache deltas.

Both polarities are retained; the repeat matches outputs, ROI/main/end-to-end metrics, phase bounds, ownership, banks and all per-turn/windows exactly. This establishes deterministic replay, not independent statistical replication. Native conditional-control errors include target/BTB effects; aggregate data cannot establish exclusive direction interference or causal wrong-path pollution.

![Overhead](../figures/06_overhead.svg)
![Interval sensitivity](../figures/07_intervals.svg)
![Predictor errors](../figures/08_errors.svg)
![Cache MPKI](../figures/09_cache.svg)
![Recovery/polarity](../figures/13_regimes.svg)

[Captions](../figures/README.md), [full compact matrix](../data/stage2c.csv), [post-marker windows](../data/recovery.csv), [aggregate summary](../../results/processed/stage2c/summary.json), [195 contrasts](../../results/processed/stage2c/isolation_cost_contrasts.json), [methodology](../controlled_isolation_methodology.md), [workload](../../benchmarks/source/stage2c/controlled.c), [assembly](../../benchmarks/source/stage2c/units.S), [configuration](../../configs/experiments/stage2c/full_system.py), [runner](../../scripts/analysis/stage2c/experiment.py). No absent Stage 2C report/status is fabricated; this page consolidates the actual saved aggregate evidence.
''')
 s3=(R/'reports/STAGE3A_REPORT.md').read_text()
 save('docs/stage3a/README.md','''# Stage 3A — measured replacement interaction

**Four validated SRRIP experiments:** C interval 32, D interval 8; P0M/P2 each, matched to existing LRU reference. Same binary, input, work, checkpoint, warm-up, CPU and predictor; only L1I policy changes. L1D/L2 stay LRU to hold secondary replacement fixed.

Native RRIPRP inherits BRRIPRP: two-bit RRPV, btp=100, hit_priority=false. Validity plus RRPV 0–3; insert at 2, decrement toward 0 on hit (frequency priority), prefer invalid/max-RRPV candidates and age candidates toward 3. This is not hit-priority reset-to-zero. LRU uses recency timestamps. Native insertion still draws RNG, but btp=100 makes its insertion selection deterministic.

Classic-cache serialization (`src/mem/cache/base.cc:2080–2108`) stores bad_checkpoint, not cache data/timestamps. Accepted flags are false; policy checkpoint sections are empty, and base_set_assoc.cc:70–84 constructs fresh metadata. Changed-policy cold restore is source-supported and now exercised by four successful cases, not a general warm-state conversion. Stage 1 LRU snapshot calls are guarded by dynamic type checks (base_set_assoc.hh:152–158,222–228); SRRIP reports known_lru=false. The offline LRU victim oracle is not used as an SRRIP oracle.

'''+s3.replace('# Stage 3A controlled L1I replacement pilot','## Complete measured comparison')+'''

![Miss comparison](../figures/10_replacement_misses.svg)
![Execution comparison](../figures/11_replacement_cycles.svg)
![Interaction](../figures/12_interaction.svg)

C misses drop 1,848→848 and 2,145→935, shrinking isolated-minus-shared miss contrast 297→87 (−210). Both ROI times improve, yet relative isolation overhead rises 16.838%→17.184% because P0M improves proportionally more. Main overhead falls 7.727%→7.597%. Miss minimization and relative overhead minimization differ.

D has about 142 L1I MPKI but +7/+69 ROI cycles, near-null sensitivity. Streaming/aliasing with limited retainable reuse is a mechanism-consistent interpretation, not proven causality. L1D ROI misses remain 213 and L2 43 in all D cells. C L1D misses remain zero; L2 is 5→4 for P0M and 4→4 for P2. High pressure alone does not predict replacement effectiveness.

One initial KVM attempt failed because the ordinary group context lacked /dev/kvm access. The user authorized group membership, API-12 non-root verification and one distinct replacement linked to attempt 1; ceiling increased explicitly to five. Original failure remains FAILED, not experimental data. Four accepted runs consume the remaining attempts. Timeouts (120/20/150 s), group cleanup, locking, immutable failure evidence, journal reservation and preflight remain enforced.

[Original report](../../reports/STAGE3A_REPORT.md), [all numeric fields/scopes](../data/stage3a.csv), [exact derivation](../interaction_model/README.md), [configuration](../../configs/experiments/stage3a/full_system.py), [analyzer](../../scripts/analysis/stage3a/analyze.py), [runner copy](../../scripts/run/stage3a_pilot.py). One input per condition, no confidence intervals or detailed FS causal attribution.
''')
 ints=list(csv.DictReader((DATA/'interaction.csv').open()))
 tr=[[x['condition'],x['scope'],*[f"{float(x[k]):+,.0f}" for k in ['T0','delta_r','delta_p','interaction']],f"{100*float(x['normalized_interaction']):+.6f}%"] for x in ints]
 save('docs/interaction_model/README.md','''# Exact measured factorial identity

**Measured contrast decomposition, not predictive regression or causal identification.** For one fixed scope, define T0=T(LRU,P0M), Delta_r=T(r,P0M)−T0, Delta_p=T(LRU,p)−T0. Then:

```text
I(r,p) = T(r,p) - T(r,P0M) - T(LRU,p) + T0
T(r,p) = T0 + Delta_r + Delta_p + I(r,p)
normalized interaction = I(r,p) / T0
```

'''+table(['Condition','Scope','T0 cycles','Delta_r','Delta_p','I cycles','I/T0'],tr)+'''

Six independently recomputed identities exactly reconstruct the SRRIP/P2 cell. Relative isolation overhead uses each policy's own P0M denominator, unlike I/T0. Both absolute times can improve while relative overhead rises.

C ROI gains −7,055/−5,260 cycles yield I=+1,795. Main gains −41,376/−47,129 yield I=−5,753. Outside-ROI main interaction is −7,548; end-to-end outside ROI is −7,496. D outside-ROI values are −80 and −256. These are arithmetic scope differences, not causal assignments to kernel/cache events. Equal application work need not equal asynchronous kernel instruction counts.

Miss interaction C: (935−848)−(2145−1848)=−210. D: (197845−197838)−(197823−197819)=+3. CPI=native O3 cycles/retired instructions; MPKI=1000×misses/instructions in the same scope. Main/end-to-end costs use elapsed cycles and separately retain native IPC. Miss counts do not specify overlap, memory parallelism, frontend bottlenecks or recovery cost. Never divide cycle differences by miss differences and call the quotient a causal miss penalty. No four-point regression or fabricated error bars are fitted.

[Full precision](../data/interaction.csv), [source measurements](../data/stage3a.csv), [generator](../../scripts/analysis/closure/build.py), [architectural interpretation](../architectural_analysis/README.md).
''')
 save('docs/reproducibility/README.md','''# Reproduction and local artifacts

**Future commands only; no builds or runs executed at closure.** Current Stage 3A journal is exhausted; never reset it. A new authorized environment/namespace is needed to reproduce experiments.

Ubuntu 24.04 WSL2; Python 3.12.3; GCC/G++ 13.3.0; SCons 4.5.2; Boost 1.83; protobuf 3.21.12. Versions/locks: environment/ and requirements.lock.txt. Upstream gem5 v26 commit fed0e07e930fecf1e73dce94dd44e69a5bf70c46; Stage 1 6beab15986c8198fadbc4c7fb0eb1d6ba6b72242; Stage 2B 030b98be3d6f436035be178e8b9b3072aca64250. Final executable SHA-256 69237a19bdca8e1cec598bbee9823043d229746f410372b1d860a48c7cef9292. Full source modifications are retained as patches with manifests.

Native layout: ~/cache_predictor_isolation/{simulator,resources,checkpoints,benchmarks,.venv}. Keep builds off /mnt/c. Serial FS restores require approximately 16–17 GiB RSS despite guest mem=512M. Third-party MiBench notices remain; SPEC licensing was not established. Disk/kernel redistribution terms must be checked independently.

```bash
# Expensive future reproduction — DO NOT run on accepted result directories
bash scripts/build/build_gem5.sh
bash scripts/build/build_benchmarks.sh
bash scripts/run/run_stage0.sh
python3 scripts/build/apply_stage1_patch.py
bash scripts/build/build_stage1.sh
bash scripts/run/run_stage1.sh equivalence
bash scripts/run/run_stage1.sh applications
# Full-system command details/options and resource hashes are in manifests:
bash scripts/run/run_stage2a.sh --help
bash scripts/run/run_stage2b.sh --help
bash scripts/run/run_stage2c.sh NEW_REVIEWED_PLAN.json
```

Stage 0 expects checksum 1750240 and 1,700-counter equality. Stage 1 native application checks, partition/replay validation and final-patch reconstruction commands are in [the original guide](../STAGE1_README.md). Stage 2A expects twelve turns/24 markers, 4,600 user instructions/5,273 body cycles in the historical short workload; see [FS setup](../full_system_setup.md). Stage 2B uses [production tests](../../tests/stage2b/test_isolation.py) and [patch manifest](../../patches/stage2b/isolation/source.json).

Stage 2C plans pin seed 11 primary, seed 12 polarity, totals/warm-up and per-point checkpoints. Existing workload_build.json records binary SHA/geometry. Never rebuild a binary before restoring a checkpoint that embeds its old version. Missing checkpoint preparation is expensive execution, not offline analysis. Full raw data/checkpoints are local; compact CSVs suffice to reproduce submission plots, not to independently revalidate every omitted raw event.

The [Stage 3A runner](../../scripts/run/stage3a_pilot.py) and sibling lightweight tests are preserved copies. Historical consolidation expects the helper one directory above the repository; preserve that layout on a future authorized reproduction. The first successful command used `run C_i32_P0M_s11 --reviewed --authorize-one-run --replace-attempt-1`; later cases used one label and the first two flags. **No next execution is authorized and no budget reset is supported.** KVM must be accessible non-root O_RDWR with API 12. Approved group membership needs a refreshed group context; never chmod 777, run gem5 as root or substitute Atomic for a failed KVM restore.

```bash
# Offline figure/table reproduction only
 timeout --signal=KILL 30s python3 scripts/analysis/closure/build.py data
 timeout --signal=KILL 30s python3 scripts/analysis/closure/build.py docs
 timeout --signal=KILL 30s "$HOME/cache_predictor_isolation/.venv/bin/python" scripts/analysis/closure/build.py figures
```

Sources: [compact extracts](../data/README.md), [figure captions](../figures/README.md), historical reports/manifests, patch hashes and recorded package versions. Images, checkpoints, executables/builds and large traces remain local due size and third-party licensing review. This is documented reproducibility, not a new clean-room rebuild.
''')
 mid={'A':256,'B':256,'C':32,'D':8};metricrows=[]
 for c in 'ABCD':
  for m in ['P0','P0M','P1','P2','P3']:
   q=next(r for r in primary if r['condition']==c and r['mode']==m and int(r['interval_units'])==mid[c])
   metricrows.append([c,m,*[f"{float(q[k]):.6f}" for k in ['ipc','conditional_control_mpki','l1i_mpki','l1d_mpki','l2_mpki']]])
 save('docs/stage2c/metrics.md','# Middle-interval ROI metrics\n\nSeed 11; A/B interval 256, C 32, D 8 units. Actual instruction medians are in the stage README. IPC uses native O3 cycles; MPKI uses retired ROI instructions. Cache counts are system-wide; control errors include targets. Source: [complete compact CSV](../data/stage2c.csv).\n\n'+table(['Condition','Mode','IPC','Control MPKI','L1I MPKI','L1D MPKI','L2 MPKI'],metricrows)+'\n')
 with (D/'stage2c/README.md').open('a') as f:f.write('\n[Middle-interval IPC and all-cache MPKI table](metrics.md).\n')
 root=(Path(__file__).with_name('root_readme.txt')).read_text();save('README.md',root+'\n\n## Documentation navigation\n\n'+nav.replace('](','](docs/')+'\n\n[Figure gallery](docs/figures/README.md) · [Compact datasets](docs/data/README.md) · [Reports](reports/) · [Patches](patches/) · [Configurations](configs/) · [Tests](tests/).\n')
 print('Documentation hierarchy written; experimental results untouched.')

def figures():
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 from xml.sax.saxutils import escape
 plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','savefig.bbox':'tight'})
 palette=['#526777','#007d87','#c55d23','#6a54a3','#278447'];modes=['P0','P0M','P1','P2','P3'];captions=[]
 def diagram(name,title,boxes,caption):
  width=1120;height=110+len(boxes)*72
  parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/><style>text{{font-family:DejaVu Sans,sans-serif;fill:#173042}} .t{{font-size:23px;font-weight:bold}} .b{{font-size:16px}}</style><text x="35" y="40" class="t">{escape(title)}</text>']
  for i,(head,body) in enumerate(boxes):
   y=65+i*72;parts += [f'<rect x="35" y="{y}" width="1050" height="58" rx="7" fill="#edf4f8" stroke="#52758a"/><text x="50" y="{y+23}" class="b">{escape(head)}</text><text x="50" y="{y+45}" font-size="13">{escape(body)}</text>']
   if i+1<len(boxes):parts.append(f'<path d="M560 {y+58}v14m-5 -5l5 5 5 -5" fill="none" stroke="#52758a"/>')
  parts.append('</svg>');(FIG/(name+'.svg')).write_text(''.join(parts));captions.append((name,title,caption,'Conceptual/source-grounded; boxes not to scale. Source: stage reports and architecture documents.'))
 diagram('01_workflow','Evidence chain and submission boundary',[('Stage 0: pinned O3 baseline','Outputs, configurations, cache sensitivity and deterministic replay'),('Stage 1: request/cache observation','Ancestry, mixed/unknown categories, lifetime and unfiltered LRU replay'),('Stage 2A / 2B: full-system domains and conditional isolation','Real scheduler evidence → original owner → P0 / P0M / P1 / P2 / P3'),('Stage 2C: completed aggregate characterization','66 cases / 13 five-mode points / 195 contrasts; exact recovery and FS provenance unresolved'),('Stage 3A: completed static-policy interaction','C/D × P0M/P2 × LRU/SRRIP; proposed adaptive design is NOT implemented')],'Investigation dependencies, not performance data or additional completed stages.')
 diagram('02_instrumentation','Request ancestry survives cache/CPU lifetime boundaries',[('Predict → issue instruction fetch → request/clone IDs','Record original prediction ancestry; mixed/unknown origins remain explicit'),('L1I lookup → MSHR allocation / merge → lower transaction','Observe hit touches, misses, metadata, fills, invalid allocation and valid eviction'),('Resolve / squash → delayed completion → retire / discard','Accepted requests may outlive recovery; outcome classification uses observed consumers'),('Independent accounting and unfiltered timestamp-LRU replay','Validate stream consistency; association does not establish exclusive wrong-path or causal cost')],'Source-grounded observer pathway; no queue occupancies or causal arrows inferred.')
 diagram('03_ownership','Immutable prediction ownership through recovery',[('Before lookup: verified registration + privilege + CR3','A / B / kernel / unknown; never use hardware ThreadID as a process identity'),('Capture owner, bank, generation and pre-prediction histories','Conditional and unconditional history creation use the coupled frontend capture'),('Speculate → resolve → train / recover / reverse squash','Route using ORIGINAL saved bank, not whichever process is now active'),('P1 stale-generation rejection','Suppress stale writes; release terminal history; unknown never silently becomes A/B')],'Source-derived lifecycle, not a security proof or support for arbitrary Linux.')
 diagram('04_modes','Five conditional-direction bank architectures',[('P0: A=B=K=U → legacy bank 0','One full bank; BTB/RAS/indirect prediction remains outside this isolation'),('P0M: A=B → full bank 0; K→1; U→2','Matched shared-user control'),('P1: A=B → reset full bank 0; K→1; U→2','Protected A/B transition increments generation; no physical reset latency'),('P2: A→half 0; B→half 1; K→full 2; U→full 3','Entry-budget split; narrower histories change logical bits and geometry'),('P3: A→full 0; B→full 1; K→full 2; U→full 3','Full private user capacity')],'Logical routing diagram, not physical area. Kernel/unknown banks identical across banked modes.')
 diagram('14_proposed','PROPOSED ONLY: isolation-aware replacement controller',[('Online, past/current observable inputs','Committed-code reuse, evicted-code refetch, fetch starvation, recovery and owner transitions'),('Protected per-owner counters + slow epoch decision','Unknown handling, hysteresis, sample threshold and bounded dwell time'),('L1I replacement interface','Adjust insertion/ranking; maintain dual metadata or explicit transition initialization'),('Fixed predictor isolation guarantee','Never weaken isolation for performance; controller/cache channels require future security evaluation')],'Conceptual candidate, not implemented, simulated or validated; no measured benefit assigned.')
 def emit(fig,name,title,caption,source):
  fig.suptitle(title,fontsize=13);fig.tight_layout();fig.savefig(FIG/(name+'.svg'))
  if name in ['10_replacement_misses','12_interaction']:fig.savefig(FIG/(name+'.png'),dpi=300)
  plt.close(fig);captions.append((name,title,caption,source))
 with (DATA/'stage2c.csv').open() as f:rows=list(csv.DictReader(f))
 with (DATA/'stage3a.csv').open() as f:s3=list(csv.DictReader(f))
 def subset(cond,mode,scope='roi',seed='11'):
  return sorted([r for r in rows if r['condition']==cond and r['mode']==mode and r['scope']==scope and r['seed']==seed and 'repeat' not in r['label']],key=lambda r:int(r['interval_units']))
 fig,ax=plt.subplots(figsize=(7,4));vals=[59405,178345,178411,176308,237750];ax.bar(modes,[v/1024 for v in vals],color=palette);ax.set_ylabel('Persistent logical storage (Kibits)');ax.set_xlabel('Conditional-direction organization')
 for i,v in enumerate(vals):ax.text(i,v/1024+2,f'{v:,}',ha='center',fontsize=8)
 ax.set_ylim(0,255);emit(fig,'05_storage','Conditional-direction persistent storage','Common registry and K/U included; variable per-live-prediction tags excluded. P0 counted once. Logical bits, not area.','docs/stage2b/README.md; reports/STAGE2B_REPORT.md')
 mid={'A':256,'B':256,'C':32,'D':8};matrix=[]
 for c in 'ABCD':
  g={m:next(r for r in subset(c,m) if int(r['interval_units'])==mid[c]) for m in modes};ref=float(g['P0M']['cycles']);matrix.append([100*(float(g[m]['cycles'])/ref-1) for m in modes])
 fig,ax=plt.subplots(figsize=(8,4));a=np.array(matrix);lim=max(abs(a.min()),abs(a.max()));im=ax.imshow(a,cmap='RdBu_r',vmin=-lim,vmax=lim,aspect='auto');ax.set_xticks(range(5),modes);ax.set_yticks(range(4),[f'{c}: interval {mid[c]} units' for c in 'ABCD']);ax.set_xlabel('Predictor mode');fig.colorbar(im,ax=ax,label='ROI cycle difference from P0M (%)')
 for i in range(4):
  for j in range(5):ax.text(j,i,f'{a[i,j]:+.2f}%',ha='center',va='center',color='white' if abs(a[i,j])>.6*lim else 'black')
 emit(fig,'06_overhead','Middle-interval isolation contrasts','Seed 11; fixed completed work; same-condition P0M ROI baseline; no statistical error bars.','docs/data/stage2c.csv')
 for name,title,field,ylabel,scope in [('07_intervals','Execution-interval sensitivity','cycles','Main cycles / matched P0M','total_main'),('08_errors','Conditional-control prediction errors','conditional_control_mpki','Conditional-control errors / 1k retired instructions','roi'),('09_cache','Instruction-cache pressure','l1i_mpki','L1I misses / 1k retired instructions','roi')]:
  fig,axes=plt.subplots(2,2,figsize=(11,7))
  for ax,c in zip(axes.flat,'ABCD'):
   for m,color in zip(modes,palette):
    data=subset(c,m,scope);x=[float(r['turn_user_instructions_median']) for r in data];y=[]
    for r in data:
     val=float(r[field]);ref=next(z for z in subset(c,'P0M',scope) if z['interval_units']==r['interval_units']);y.append(val/float(ref[field]) if name=='07_intervals' else val)
    ax.plot(x,y,'o-',label=m,color=color,markersize=4)
   ax.set_xscale('log');ax.set_title('Condition '+c);ax.set_xlabel('Measured median user instructions / turn');ax.set_ylabel(ylabel);ax.grid(alpha=.2)
   if name=='07_intervals':ax.axhline(1,color='gray',linestyle=':',linewidth=.8)
  axes.flat[0].legend(ncol=3,fontsize=8);emit(fig,name,title,'Seed 11; each interval completes fixed useful work. Cache counts are system-wide. Conditional-control errors include target effects. No confidence intervals.','docs/data/stage2c.csv')
 cells=[('C','P0M'),('C','P2'),('D','P0M'),('D','P2')];labels=[c+'/'+m for c,m in cells];x=np.arange(4)
 for name,title,field,ylabel in [('10_replacement_misses','LRU versus frequency-priority SRRIP','l1i_misses','System-wide L1I ROI misses'),('11_replacement_cycles','Replacement-policy execution effects','cycles','ROI cycles / matched LRU')]:
  fig,axes=plt.subplots(1,2,figsize=(10,4)) if name=='10_replacement_misses' else (None,None)
  if fig is None:fig,ax=plt.subplots(figsize=(8,4));axes=[ax]
  for ai,ax in enumerate(axes):
   selected=cells[ai*2:ai*2+2] if len(axes)==2 else cells;xx=np.arange(len(selected))
   for pi,policy in enumerate(['LRU','SRRIP_FP_2bit']):
    vals=[]
    for c,m in selected:
     row=next(r for r in s3 if r['condition']==c and r['mode']==m and r['scope']=='roi' and r['policy']==policy);v=float(row[field])
     if name=='11_replacement_cycles':v/=float(next(r for r in s3 if r['condition']==c and r['mode']==m and r['scope']=='roi' and r['policy']=='LRU')[field])
     vals.append(v)
    ax.bar(xx+(pi-.5)*.34,vals,.34,label='LRU' if pi==0 else 'SRRIP-FP',color=['#526777','#007d87'][pi])
    if name=='10_replacement_misses':
     for xx0,v in zip(xx+(pi-.5)*.34,vals):ax.text(xx0,v,f'{v:,.0f}',ha='center',va='bottom',fontsize=8)
   ax.set_xticks(xx,[c+'/'+m for c,m in selected]);ax.set_xlabel('Workload / predictor');ax.set_ylabel(ylabel);ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
   if name=='11_replacement_cycles':ax.set_ylim(.985,1.005);ax.axhline(1,color='black',linewidth=.7)
  emit(fig,name,title,'ROI; matched checkpoint/input/work. Split workload panels preserve D scale without hiding C. Normalized cycles use each cell’s LRU baseline.','docs/data/stage3a.csv')
 with (DATA/'interaction.csv').open() as f:inter=list(csv.DictReader(f))
 fig,ax=plt.subplots(figsize=(8,4));xx=np.arange(3)
 for i,c in enumerate(['C','D']):ax.bar(xx+(i-.5)*.34,[100*float(next(r for r in inter if r['condition']==c and r['scope']==scope)['normalized_interaction']) for scope in ['roi','total_main','end_to_end']],.34,label='Condition '+c,color=['#007d87','#c55d23'][i])
 ax.set_xticks(xx,['Computation ROI','Main interval','End-to-end']);ax.set_xlabel('Measurement scope');ax.set_ylabel('Interaction / same-scope LRU P0M (%)');ax.axhline(0,color='black',linewidth=.7);ax.legend();ax.grid(axis='y',alpha=.2);emit(fig,'12_interaction','Scope-dependent exact interaction','Four-cell contrast, not fitted causal model. Each scope has its own LRU/P0M denominator.','docs/data/interaction.csv')
 with (DATA/'recovery.csv').open() as f:rec=list(csv.DictReader(f))
 fig,axes=plt.subplots(1,2,figsize=(11,4))
 for m,color in zip(['P1','P2','P3'],palette[2:]):
  q=[r for r in rec if r['condition']=='C' and r['interval_units']=='512' and r['mode']==m and r['domain']=='0' and r['turn']=='0'];q.sort(key=lambda r:int(r['window']));axes[0].plot([float(r['user_instruction_offset']) for r in q],[1000*float(r['conditional_control_errors'])/(float(r['user_instructions'])+float(r['kernel_instructions'])) for r in q],'o-',label=m,color=color)
 axes[0].set_xlabel('Retired-user offset from outer ROI marker');axes[0].set_ylabel('Conditional-control errors / 1k instructions');axes[0].set_title('C: first A turn, interval 512 units');axes[0].legend(fontsize=8)
 for i,seed in enumerate(['11','12']):
  vals=[]
  for m in modes:
   q=next(r for r in subset('B',m,'roi',seed) if r['interval_units']=='256');ref=next(r for r in subset('B','P0M','roi',seed) if r['interval_units']=='256');vals.append(100*(float(q['cycles'])/float(ref['cycles'])-1))
  axes[1].plot(modes,vals,'o-',label='Seed '+seed,color=palette[i])
 axes[1].set_ylabel('ROI cycle difference from same-seed P0M (%)');axes[1].set_xlabel('Predictor mode');axes[1].set_title('B: reversed polarity, interval 256 units');axes[1].legend(fontsize=8)
 for ax in axes:ax.grid(alpha=.2)
 emit(fig,'13_regimes','Post-marker profile and polarity sensitivity','Left: post-marker, NOT reset-aligned recovery. Right: two deterministic polarities, not statistical samples. Four workload regimes are interpreted in Stage 2C.','docs/data/recovery.csv; docs/data/stage2c.csv')
 text='# Figure gallery and provenance\n\nAll charts use existing processed measurements only. No fabricated error bars. SVGs are vector; selected central figures also have 300 dpi PNGs. Generator: [build.py](../../scripts/analysis/closure/build.py), action figures.\n\n'
 for name,title,cap,source in sorted(captions):text+=f'## {name}: {title}\n\n![{title}]({name}.svg)\n\n{cap}\n\nSource: {source}. Generation: `scripts/analysis/closure/build.py figures`.\n\n'
 save('docs/figures/README.md',text);print('Generated',len(captions),'vector figures and two 300 dpi PNGs.')


def package():
 from xml.etree import ElementTree
 start=time.monotonic();selected=[R/'README.md',R/'.gitignore']
 for directory in ['docs','reports','patches','configs','scripts','tests','benchmarks/source']:
  selected += [p for p in (R/directory).rglob('*') if p.is_file() and p.suffix in ['.md','.txt','.py','.sh','.c','.cc','.hh','.h','.S','.json','.csv','.svg','.png','.patch'] and '__pycache__' not in str(p) and p.stat().st_size<5_000_000]
 # Compact original summaries supplement the new public extracts; no raw traces/builds.
 for stage in ['stage0','stage1','stage2a','stage2b']:
  selected += [p for p in ((R/'results/processed'/stage).rglob('*') if stage=='stage2b' else (R/'results/processed'/stage).glob('*')) if p.is_file() and p.suffix in ['.json','.csv'] and p.stat().st_size<1_000_000]
 selected += [R/'results/processed/stage2c'/name for name in ['summary.json','isolation_cost_contrasts.json','branch_geometry_summary.json','reproducibility.json']]
 selected += [R/'results/processed/stage3a/STAGE3A_COMPARISON.csv']
 selected += [R/p for p in ['requirements.lock.txt','requirements.txt','environment/installed_versions.txt','environment/ubuntu_packages.txt','environment/gem5_version.json'] if (R/p).is_file()]
 selected=sorted(set(p for p in selected if p.name!='FINAL_PACKAGE.json'));broken=[]
 public_md=[R/'README.md',D/'README.md',D/'stage2c/metrics.md']+list(D.glob('*/README.md'))
 for p in public_md:
  text=p.read_text()
  for target in re.findall(r'\]\(([^)]+)\)',text):
   target=target.split('#')[0]
   if not target or re.match(r'[a-z]+://',target):continue
   if not (p.parent/target).exists():broken.append(dict(file=str(p.relative_to(R)),target=target))
 assert not broken,broken
 for p in FIG.glob('*.svg'):ElementTree.parse(p)
 secrets=[]
 pattern=re.compile(r'(?:sk-[A-Za-z0-9]{25,}|gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')
 for p in selected:
  if p.suffix not in ['.png']:
   if pattern.search(p.read_text(errors='replace')):secrets.append(str(p.relative_to(R)))
 assert not secrets,('Potential secret requires review',secrets)
 files=subprocess.check_output(['git','-c','safe.directory='+str(R),'ls-files','-z'],cwd=R,text=True).split('\0');oversized=[dict(path=f,bytes=(R/f).stat().st_size) for f in files if f and (R/f).is_file() and (R/f).stat().st_size>10_000_000]
 status=dict(documentation_links_checked=len(public_md),broken_links=broken,svg_files_validated=len(list(FIG.glob('*.svg'))),secret_pattern_scan='No matches in selected submission files; not a comprehensive historical forensic audit',tracked_oversized_files=oversized,history_publication_blocker='Known prior 111754317-byte ownership blob remains in history; no history rewritten',original_results_modified=False,new_simulations=0,compilations=0,offline_verify_seconds=time.monotonic()-start)
 save('docs/SUBMISSION_VERIFICATION.json',json.dumps(status,indent=2));selected=sorted(set(selected+[D/'SUBMISSION_VERIFICATION.json']))
 final_dest=Path('/mnt/c/Users/USER/Downloads/FINAL_PROJECT_EVIDENCE.zip');dest=final_dest.with_name('.FINAL_PROJECT_EVIDENCE.build.zip');assert not dest.exists(),'Refusing unfinished archive build'
 inventory=[]
 with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in selected:
   raw=p.read_bytes();payload=raw
   if p.suffix!='.png':payload=re.sub(rb'USER',b'USER',raw,flags=re.IGNORECASE)
   name=str(p.relative_to(R));z.writestr(name,payload);inventory.append(dict(path=name,bytes=len(payload),archive_sha256=hashlib.sha256(payload).hexdigest(),source_sha256=hashlib.sha256(raw).hexdigest(),host_username_redacted=payload!=raw))
  z.writestr('FILE_INVENTORY.json',json.dumps(dict(files=inventory,scope='Compact submission, not full raw evidence. Known host usernames redacted in archive copies only; originals unchanged. Journal/hash-bound operational state must be used from original local evidence, not reconstructed from sanitized copies.'),indent=2))
 assert dest.stat().st_size<30_000_000,dest.stat().st_size
 with zipfile.ZipFile(dest) as z:assert z.testzip() is None
 dest.replace(final_dest);dest=final_dest
 save('docs/FINAL_PACKAGE.json',json.dumps(dict(path='Downloads/FINAL_PROJECT_EVIDENCE.zip',bytes=dest.stat().st_size,files=len(inventory)+1,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),links_checked=len(public_md),svg_count=status['svg_files_validated'],seconds=time.monotonic()-start),indent=2))
 print(json.dumps(dict(path=str(dest),bytes=dest.stat().st_size,files=len(inventory)+1,verification=status,seconds=time.monotonic()-start)))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['data','docs','figures','package']);args=parser.parse_args();globals()[args.action]()
