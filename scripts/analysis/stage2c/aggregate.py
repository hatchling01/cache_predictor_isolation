"""Export measured Stage 2C results without launching simulation."""
from pathlib import Path
from analyze import read_stats
from collections import defaultdict
import argparse,json,statistics,time
ROOT=Path(__file__).resolve().parents[3]
P=ROOT/'results/processed/stage2c';RAW=ROOT/'results/raw/stage2c'
def save(name,obj):(P/(name+'.json')).write_text(json.dumps(obj,indent=2))
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--refresh',action='store_true');args=parser.parse_args();start=time.monotonic()
 allowed={c['label'] for name in ['pilot_plan','main_plan','detailed_plan'] for c in json.loads((P/(name+'.json')).read_text())}
 if args.refresh:
  from analyze import analyze
  for f in sorted((P/'runs').glob('*.json')):
   if f.stem not in allowed:continue
   r=analyze(f.stem);assert r['status']=='PASS',f.stem
 runs=[json.loads(p.read_text()) for p in sorted((P/'runs').glob('*.json')) if p.stem in allowed];assert all(r['status']=='PASS' for r in runs)
 configs=[];outputs=[];pred=[];cpu=[];cache=[];recovery=[];owners=[];hosts=[];groups=defaultdict(dict)
 for r in runs:
  label=r['label'];c=r['case'];folder=RAW/label;m=json.loads((folder/'manifest.json').read_text());ev=json.loads((folder/'events.counts.json').read_text());base=dict(c)
  configs.append(dict(**base,source_commit=m['source_commit'],executable_sha256=m['executable_sha256'],guest_binary_sha256=m['guest_binary_sha256'],checkpoint=m.get('payload_checkpoint'),config=m['configuration_sha256']))
  outputs.append(dict(**base,status=r['status'],outputs=r['outputs'],expected=m['expected_outputs'],useful_units_per_process=r['completed_useful_units_per_process'],actual_turn_user_instructions=r['measured_turn_user_instructions'],schedule=r['independent_scheduling'],both_registered_before_warmup=r['registration_before_warmup']))
  native=read_stats(folder/'stats.txt')[-1]
  scopes={k:r.get(k) for k in ['roi','total_main','end_to_end']}
  predictor_keys=['conditional_predictions','conditional_control_mispredictions','conditional_control_mpki','corrected_branch_histories','target_provider_errors','direction_only_errors','direction_only_unavailable_reason']
  processor_keys=['instructions','user_instructions','kernel_instructions','cycles','elapsed_cycles','ipc','cpi','non_roi_cycles','non_roi_user_instructions','useful_roi_cycle_fraction','frontend_counters','branch_recoveries']
  pred.append(dict(**base,intervals={k:{n:v.get(n) for n in predictor_keys} for k,v in scopes.items() if v},bank_counts=r['banks']['counts']))
  cpu.append(dict(**base,intervals={k:{n:v.get(n) for n in processor_keys if n in v} for k,v in scopes.items() if v},phase_bounds=r.get('phase_bounds'),whole_o3_native_frontend={k:v for k,v in native.items() if k.startswith('board.processor.switch.core.') and any(x in k.lower() for x in ['fetch','stall','squash','blocked'])},whole_o3_branch_recovery_events=ev['counts'].get('cpu/branch_recovery')))
  cache.append(dict(**base,scope='System-wide counters; no per-process attribution. Stage1 aggregate events cover entire O3 execution including initialization/export.',intervals={k:v['cache_systemwide'] for k,v in scopes.items() if v},whole_o3_provenance_counts={k:v for k,v in ev['counts'].items() if any(s in k for s in ['valid_eviction','invalid_allocation','metadata_touch','metadata_reset'])},wrong_associated='Selected trace evidence only; unavailable in aggregate, not zero',snapshot_native_crosschecks=r['cache_snapshot_crosschecks']))
  recovery.append(dict(**base,alignment='Independently ordered guest turns, post-marker windows; not first retired instruction since predictor reset. Empty windows excluded from learning claims.',windows=[{k:v for k,v in w.items() if k!='deltas'} for w in r['post_transition_windows']],warmup=[{k:v for k,v in w.items() if k!='deltas'} for w in r['warmup']]))
  prediction_counts={str(d):r['ownership'].get('predict/'+str(d),0) for d in range(4)}
  known=sum(prediction_counts[str(d)] for d in [1,2,3]);all_predictions=sum(prediction_counts.values())
  owners.append(dict(**base,prediction_counts=prediction_counts,known_owner_fraction=known/all_predictions if all_predictions else None,unknown_fraction=prediction_counts['0']/all_predictions if all_predictions else None,pc_privilege_ambiguous=r['ownership'].get('pc_privilege_ambiguous',0),unknown_policy='Explicit unknown bank in banked modes; never relabelled protected. Whole-O3 coverage includes pre-registration initialization and speculative privilege ambiguity.',routing_violations=r['bank_routing_violations'],ownership=r['ownership'],banks=r['banks'],validation='Original-owner predict/speculate/recover/commit/squash phase counts agree; scheduler corroborates registered PIDs and measured turn order. Two registered address spaces remain alive.'))
  hosts.append(dict(label=label,host_seconds=m['host_seconds'],postprocess_seconds=m.get('postprocess_seconds'),peak_rss_kib=r['peak_rss_kib'],bytes=sum(p.stat().st_size for p in folder.iterdir() if p.is_file()),streams=m.get('stream_archives')))
  if not c.get('detailed') and not 'repeat' in label:groups[(c['condition'],c['interval_units'],c['total_units'],c['seed'],c['warm_units'])][c['mode']]=r
 contrasts=[]
 for key,g in groups.items():
  if set(g)!=set(['P0','P0M','P1','P2','P3']):continue
  assert len({json.dumps(r['outputs'],sort_keys=True) for r in g.values()})==1
  assert len({json.loads((RAW/r['label']/'manifest.json').read_text())['payload_checkpoint'] for r in g.values()})==1
  for mode,ref,name in [('P0M','P0','routing'),('P1','P0M','flush'),('P2','P0M','partition'),('P3','P0M','private'),('P2','P3','capacity_geometry')]:
   for scope in ['roi','total_main','end_to_end']:
    field='cycles' if scope=='roi' else 'elapsed_cycles'
    a=g[mode].get(scope);b=g[ref].get(scope)
    if not a or not b:continue
    delta=a[field]-b[field]
    contrasts.append(dict(condition=key[0],interval_units=key[1],total_units=key[2],seed=key[3],warm_units=key[4],contrast=name,mode=mode,reference=ref,scope=scope,cycles=a[field],reference_cycles=b[field],difference_cycles=delta,normalized_difference=delta/b[field],equal_work=True,interpretation='Matched measured difference, not additive causal decomposition'))
 repeat=[]
 for r in runs:
  if 'repeat' in r['label']:
   original=next(x for x in runs if x['label']=='B_i256_P0M_s11')
   checks={k:r.get(k)==original.get(k) for k in ['outputs','measured_turn_user_instructions','roi','total_main','end_to_end','phase_bounds','ownership','banks','per_turn','post_transition_windows']}
   repeat.append(dict(label=r['label'],reference=original['label'],checks=checks,all_equal=all(checks.values()),interpretation='Exact deterministic replay, not independent statistical sample'))
 preps=[];incidents=[]
 for p in sorted(RAW.rglob('manifest.json')):
  m=json.loads(p.read_text())
  if 'exit_code' not in m:continue
  if p.parent.name in {r['label'] for r in runs}:continue
  item=dict(path=str(p.relative_to(ROOT)),host_seconds=m.get('host_seconds'),exit_code=m.get('exit_code'),checkpoint=m.get('checkpoint'))
  (preps if '/points/' in str(p) or p.parent.name=='loader_v2' else incidents).append(item)
 for name,obj in [('experimental_configurations',configs),('workload_validation',outputs),('predictor_metrics',pred),('processor_metrics',cpu),('cache_metrics',cache),('post_transition_recovery',recovery),('isolation_cost_contrasts',contrasts),('ownership_routing',owners),('host_costs',dict(runs=hosts,preparations=preps,earlier_attempts=incidents,measured_run_seconds=sum(x['host_seconds'] for x in hosts),preparation_seconds=sum(x.get('host_seconds') or 0 for x in preps),earlier_attempt_seconds=sum(x.get('host_seconds') or 0 for x in incidents),peak_rss_kib=max(x['peak_rss_kib'] or 0 for x in hosts),raw_bytes=sum(p.stat().st_size for p in RAW.rglob('*') if p.is_file()),scope='Host wall time and peak RSS are observed, not normalized. Guest-only compilation time not separately measured. Trace compression included in simulation wall time; archive verification recorded separately.')),('reproducibility',repeat)]:save(name,obj)
 point_inventory=[]
 for p in sorted((RAW/'points').glob('*/manifest.json')):
  d=json.loads(p.read_text());files=d.get('checkpoint_files',{});point_inventory.append(dict(checkpoint=d['checkpoint'],manifest=str(p.relative_to(ROOT)),files=files,bytes=sum(x['bytes'] for x in files.values()),host_seconds=d['host_seconds']))
 loader=json.loads((RAW/'loader_v2/checkpoint_files.json').read_text())
 save('checkpoint_inventory',dict(point_checkpoints=point_inventory,point_bytes=sum(x['bytes'] for x in point_inventory),loader=loader,loader_bytes=sum(x['bytes'] for x in loader['files'].values()),scope='Native WSL files retained; original base checkpoint unchanged. Point hashes were captured at successful preparation.'))
 save('summary',dict(validated_runs=len(runs),complete_five_mode_points=len([g for g in groups.values() if len(g)==5]),contrast_rows=len(contrasts),reproducibility=repeat,analysis_seconds=time.monotonic()-start))
 print(json.dumps(dict(runs=len(runs),points=sum(len(g)==5 for g in groups.values()),contrasts=len(contrasts),analysis_seconds=time.monotonic()-start)))
if __name__=='__main__':main()
