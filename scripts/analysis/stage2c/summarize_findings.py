"""Compact factual tables from the exported measurements, without causal fitting."""
from pathlib import Path
import json
P=Path(__file__).resolve().parents[3]/'results/processed/stage2c'
def main():
 runs=[json.loads(p.read_text()) for p in (P/'runs').glob('*.json')];primary=[r for r in runs if not r['case'].get('detailed') and r['case']['seed']==11 and 'repeat' not in r['label'] and not r['label'].startswith('pilot')]
 rows=[]
 for c in 'ABCD':
  for i in sorted({r['case']['interval_units'] for r in primary if r['case']['condition']==c}):
   g={r['case']['mode']:r for r in primary if r['case']['condition']==c and r['case']['interval_units']==i}
   if len(g)!=5:continue
   ref=g['P0M'];row=dict(condition=c,interval_units=i,turn_user_instructions={m:r['measured_turn_user_instructions'] for m,r in g.items()},roi_cycles={m:r['roi']['cycles'] for m,r in g.items()},main_cycles={m:r['total_main']['elapsed_cycles'] for m,r in g.items()},roi_control_errors={m:r['roi']['conditional_control_mispredictions'] for m,r in g.items()},roi_kernel_instructions={m:r['roi']['kernel_instructions'] for m,r in g.items()},roi_L1I_misses={m:r['roi']['cache_systemwide']['l1icaches']['overallMisses'] for m,r in g.items()},main_cost_relative_P0M={m:r['total_main']['elapsed_cycles']/ref['total_main']['elapsed_cycles']-1 for m,r in g.items()},P1_resets=g['P1']['banks']['counts'].get('resets',0))
   rows.append(row)
 profiles=[]
 for r in primary:
  for w in r['post_transition_windows']:
   if w.get('empty_calibration'):continue
   last=r['case']['total_units']//r['case']['interval_units']-1
   phase='first_and_last' if last==0 else ('first' if w['turn']==0 else 'last')
   profiles.append(dict(label=r['label'],condition=r['case']['condition'],interval_units=r['case']['interval_units'],mode=r['case']['mode'],domain=w['domain'],phase=phase,window=w['window'],units=w['useful_units'],user_instruction_offset=w['user_instruction_offset_from_outer_marker'],retired_user_instructions=w['metrics']['user_instructions'],kernel_instructions=w['metrics']['kernel_instructions'],cycles=w['metrics']['cycles'],conditional_control_errors=w['metrics']['conditional_control_mispredictions'],conditional_predictions=w['metrics']['conditional_predictions'],L1I_misses_systemwide=w['metrics']['cache_systemwide']['l1icaches']['overallMisses'],reset_aligned=False))
 (P/'recovery_profiles.json').write_text(json.dumps(profiles,indent=2))
 unexpected=[dict(condition=r['condition'],interval_units=r['interval_units'],P2_minus_P3_roi=r['roi_cycles']['P2']-r['roi_cycles']['P3'],P2_minus_P3_main=r['main_cycles']['P2']-r['main_cycles']['P3']) for r in rows if r['roi_cycles']['P2']<r['roi_cycles']['P3'] or r['main_cycles']['P2']<r['main_cycles']['P3']]
 intervals=[r['measured_turn_user_instructions']['median'] for r in primary]
 (P/'compact_findings.json').write_text(json.dumps(dict(primary_runs=len(primary),complete_points=rows,measured_median_turn_user_instruction_range=[min(intervals),max(intervals)],P2_outperforms_P3_points=unexpected),indent=2))
 print('Condition interval | ROI cycles P0/P0M/P1/P2/P3 | main P1/P2/P3 % vs P0M | control errors P0M/P3')
 for r in rows:
  print(r['condition'],r['interval_units'],[int(r['roi_cycles'][m]) for m in ['P0','P0M','P1','P2','P3']],[round(100*r['main_cost_relative_P0M'][m],3) for m in ['P1','P2','P3']],[r['roi_control_errors'][m] for m in ['P0M','P3']])
if __name__=='__main__':main()
