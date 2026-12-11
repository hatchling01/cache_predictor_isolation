"""Publication-independent Stage 1 figures from measured, labeled populations."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch,FancyBboxPatch
from common import ROOT
from model import CATEGORIES

OUT=ROOT/'results/processed/stage1'; FIG=ROOT/'results/figures/stage1'
def load(path): return json.loads(Path(path).read_text())
def label(name):
    if name.startswith('directed_v2/'): return name[-1]+' v2'
    if name.startswith('directed/'): return name[-1]+(' v1' if name[-1] in 'GH' else '')
    return name.split('/')[-1]
def save(fig,name):
    fig.tight_layout()
    fig.savefig(FIG/(name+'.png'),dpi=160)
    fig.savefig(FIG/(name+'.svg'))
    plt.close(fig)
def write_csv(name,records):
    if not records: return
    fields=list(dict.fromkeys(k for r in records for k in r))
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(records)

def main():
    FIG.mkdir(parents=True,exist_ok=True)
    rows=load(OUT/'summary.json'); traces=load(OUT/'trace_summary.json')
    directed=[r for r in rows if r['measurement']=='ROI']
    names=[r['name'] for r in directed]; labels=[label(n) for n in names]; x=np.arange(len(names))
    trace_by={t['name']:t for t in traces}
    accounting=list(csv.DictReader((OUT/'event_accounting.csv').open()))
    def count(name,event,category=None,scope='roi'):
        return sum(int(r['count']) for r in accounting if r['name']==name and r['scope']==scope and r['cache']=='system.cpu.icache' and r['event']==event and (category is None or r['category']==category))
    fig,ax=plt.subplots(figsize=(10,4)); ax.bar(labels,[r['branch_mpki'] for r in directed])
    ax.set_ylabel('Committed mispredictions / 1000 retired instructions'); ax.set_title('Directed ROI branch behavior')
    save(fig,'01_branch_mispredictions')
    fig,ax=plt.subplots(figsize=(8,4))
    for name in ('directed/B','directed_v2/G','directed_v2/H'):
        a=load(OUT/'traces'/name/'enabled/analysis.json')
        hist={int(k):v for k,v in a['resolution_latency_histogram_roi_ticks'].items()}
        times=sorted(hist); weights=np.array([hist[t] for t in times])
        if len(times): ax.step(np.array(times)/333,np.cumsum(weights)/sum(weights),where='post',label=label(name)+f' (n={sum(weights)})')
    ax.set_xscale('log'); ax.set_xlabel('Prediction to IEW execution resolution (CPU cycles, 333 ticks/cycle)')
    ax.set_ylabel('Cumulative fraction'); ax.set_title('Pairs with both endpoints inside ROI'); ax.legend()
    save(fig,'02_resolution_latency')
    fig,ax=plt.subplots(figsize=(10,4)); ax.bar(x-.18,[r['l1i_misses'] for r in directed],.36,label='Native overall misses')
    ax.bar(x+.18,[r['l1i_replacements'] for r in directed],.36,label='Valid-victim replacements')
    ax.set_xticks(x,labels); ax.set_yscale('symlog',linthresh=1); ax.set_ylabel('Raw ROI count (symlog scale)'); ax.legend()
    ax.set_title('Instruction-cache misses and replacements'); save(fig,'03_l1i_misses_replacements')
    fig,ax=plt.subplots(figsize=(11,4)); bottom=np.zeros(len(names)); provenance=[]
    for category in CATEGORIES:
        values=[]
        for name in names:
            total=count(name,'cache_hit')+count(name,'cache_miss')
            n=count(name,'cache_hit',category)+count(name,'cache_miss',category)
            values.append(n/total if total else 0)
            provenance.append({'name':name,'scope':'ROI','category':category,'count':n,'access_denominator':total,'fraction':n/total if total else None})
        ax.bar(labels,values,bottom=bottom,label=category); bottom+=values
    ax.set_ylabel('Fraction of ROI L1I command accesses'); ax.set_ylim(0,1); ax.legend(bbox_to_anchor=(1.02,1),loc='upper left')
    ax.set_title('Request-level provenance, including mixed and unknown'); save(fig,'04_provenance')
    write_csv('provenance_roi.csv',provenance)
    name='equivalence/branch'; timing=trace_by[name]['effects_by_resolution']
    kinds=['cache_hit','fill','valid_eviction','metadata_touch']; timing_rows=[]
    fig,ax=plt.subplots(figsize=(9,4)); bottom=np.zeros(len(kinds))
    totals=[sum(r['count'] for r in timing if r['scope']=='whole' and r['event']==k and r['category']=='wrong_associated') for k in kinds]
    for when in ('before','after','unobserved_resolution'):
        values=[]
        for i,k in enumerate(kinds):
            n=sum(r['count'] for r in timing if r['scope']=='whole' and r['event']==k and r['category']=='wrong_associated' and r['timing']==when)
            values.append(n/totals[i] if totals[i] else 0)
            timing_rows.append({'name':name,'scope':'whole_program','event':k,'timing':when,'count':n,'denominator':totals[i]})
        ax.bar(np.arange(len(kinds)),values,bottom=bottom,label=when); bottom+=values
    ax.set_xticks(np.arange(len(kinds)),[k+f'\n(n={n})' for k,n in zip(kinds,totals)])
    ax.set_ylabel('Fraction of wrong-associated events'); ax.set_title('Whole-program branch test: timing vs oldest bad ancestor'); ax.legend()
    save(fig,'05_effect_resolution_timing'); write_csv('effect_resolution_timing.csv',timing_rows)
    fig,ax=plt.subplots(figsize=(11,4)); changed=[]; unchanged=[]; metadata_rows=[]
    for row in directed:
        activity=trace_by[row['name']]['metadata_value_activity']
        for result,kind in ((changed,'value_changed'),(unchanged,'unchanged')):
            n=sum(a['count'] for a in activity if a['scope']=='roi' and a['cache']=='system.cpu.icache' and a['value_effect']==kind)
            result.append(1000*n/row['retired_instructions'])
            metadata_rows.append({'name':row['name'],'scope':'ROI','value_effect':kind,'count':n,'retired_instruction_denominator':row['retired_instructions']})
    ax.bar(x-.18,changed,.36,label='Timestamp value changed'); ax.bar(x+.18,unchanged,.36,label='Same-value timestamp write')
    ax.set_xticks(x,labels); ax.set_ylabel('L1I metadata operations / 1000 retired instructions'); ax.legend()
    ax.set_title('Actual metadata value effects: touch + reset'); save(fig,'06_metadata_activity'); write_csv('metadata_activity.csv',metadata_rows)
    coverage=[]; fig,ax=plt.subplots(figsize=(11,4))
    for scope,offset in [('whole',-.18),('roi',.18)]:
        values=[]
        for name in names:
            total=sum(count(name,k,scope=scope) for k in ('cache_hit','cache_miss'))
            n=sum(count(name,k,c,scope=scope) for k in ('cache_hit','cache_miss') for c in CATEGORIES[:3])
            values.append(100*n/total if total else 0)
            coverage.append({'name':name,'scope':scope,'eligible_count':n,'l1i_access_denominator':total,'coverage_fraction':n/total if total else None})
        ax.bar(x+offset,values,.36,label=scope)
    ax.set_xticks(x,labels); ax.set_ylim(0,100); ax.set_ylabel('Coverage under stated request-level definition (%)'); ax.legend()
    ax.set_title('Mixed and unknown excluded from coverage'); save(fig,'07_attribution_coverage'); write_csv('coverage.csv',coverage)
    eq=load(OUT/'equivalence.json')['comparisons']; workloads=['branch','cache8','cache128','cache2048']; variants=['disabled','aggregate','enabled']
    fig,ax=plt.subplots(figsize=(8,4)); ax.imshow(np.ones((4,3)),cmap='Greens',vmin=0,vmax=1.5)
    for i,w in enumerate(workloads):
        for j,v in enumerate(variants):
            r=next(r for r in eq if r['workload']==w and r['variant']==v)
            ax.text(j,i,f"{r['compared_counters']} statistics\n{len(r['differences'])} differences",ha='center',va='center')
    ax.set_xticks(range(3),variants); ax.set_yticks(range(4),workloads); ax.set_title('Exact agreement of comparable simulated statistics')
    save(fig,'08_architectural_equivalence')
    fig,ax=plt.subplots(figsize=(9,4)); overhead=[]
    for j,v in enumerate(variants):
        ratios=[]
        for w in workloads:
            ref=next(r for r in rows if r['name']=='equivalence/'+w and r['variant']=='reference')
            r=next(r for r in rows if r['name']=='equivalence/'+w and r['variant']==v)
            ratios.append(r['host_wall_seconds']/ref['host_wall_seconds'])
            overhead.append({'workload':w,'variant':v,'reference_host_seconds':ref['host_wall_seconds'],'host_seconds':r['host_wall_seconds'],'ratio':ratios[-1],
                'trace_uncompressed_bytes':r['trace_bytes'],'trace_gzip_bytes':r['trace_gzip_bytes'],'trials_per_cell':1})
        ax.bar(np.arange(4)+(j-1)*.24,ratios,.24,label=v)
    ax.axhline(1,color='black',linestyle=':'); ax.set_xticks(range(4),workloads); ax.set_ylabel('Host wall time / reference wall time')
    ax.set_title('Single-trial host overhead; compression excluded'); ax.legend(); save(fig,'09_host_overhead'); write_csv('host_overhead.csv',overhead)
    apps=[next(r for r in rows if r['name']=='applications/'+n) for n in ('qsort','dijkstra','patricia')]
    fig,axs=plt.subplots(1,2,figsize=(12,4))
    for i,(key,desc) in enumerate([('branch_mpki','Branch'),('l1i_mpki','L1I'),('l1d_mpki','L1D'),('l2_mpki','L2')]):
        axs[0].bar(np.arange(3)+(i-1.5)*.18,[r[key] for r in apps],.18,label=desc)
    axs[0].set_xticks(range(3),[label(r['name']) for r in apps]); axs[0].set_yscale('log'); axs[0].set_ylabel('Events / 1000 retired instructions'); axs[0].legend()
    for r in apps:
        footprint=r['whole_run_distinct_committed_64B_lines']/16
        axs[1].scatter([footprint],[r['ipc']]); axs[1].annotate(label(r['name']),(footprint,r['ipc']),xytext=(4,4),textcoords='offset points')
    axs[1].set_xlabel('Whole-run distinct committed line footprint (KiB)'); axs[1].set_ylabel('IPC')
    fig.suptitle('Application feasibility: whole program, including runtime; no causal inference')
    save(fig,'10_applications'); write_csv('application_characteristics.csv',apps)
    # Standalone architectural pathway illustration, matching the source document.
    fig,ax=plt.subplots(figsize=(12,6)); ax.set_xlim(0,12); ax.set_ylim(0,6); ax.axis('off')
    boxes={'predict':(0.3,4.5,'BPU prediction\nseq / direction / target'),
        'fetch':(3.0,4.5,'Fetch Request\nID / ancestry / context'),
        'cache':(5.7,4.5,'L1I lookup\nhit touch / miss'),
        'mshr':(8.5,4.5,'MSHR / L2 / memory\nallocation or merge'),
        'resolve':(0.3,1.5,'IEW resolution\nactual direction / target'),
        'recover':(3.0,1.5,'Recovery or retirement\ndiscard / commit'),
        'fill':(8.5,1.5,'Response / fill\nmay outlive squash'),
        'replace':(5.7,1.5,'Victim / allocation\nmetadata reset')}
    for key,(xx,yy,text) in boxes.items():
        ax.add_patch(FancyBboxPatch((xx,yy),2.3,.85,boxstyle='round,pad=.08',facecolor='#e7f0fa',edgecolor='#274766'))
        ax.text(xx+1.15,yy+.425,text,ha='center',va='center',fontsize=10)
    for a,b in [('predict','fetch'),('fetch','cache'),('cache','mshr'),('mshr','fill'),('fill','replace'),('predict','resolve'),('resolve','recover')]:
        xx,yy,_=boxes[a]; x2,y2,_=boxes[b]
        if x2>xx: start,end=(xx+2.3,yy+.425),(x2,y2+.425)
        elif x2<xx: start,end=(xx,yy+.425),(x2+2.3,y2+.425)
        else: start,end=(xx+1.15,yy),(x2+1.15,y2+.85)
        ax.add_patch(FancyArrowPatch(start,end,arrowstyle='->',mutation_scale=15,shrinkA=3,shrinkB=3,color='#333333'))
    ax.text(6,3.2,'Branch resolution and cache activity overlap; recovery does not roll back cache state',ha='center',fontsize=11)
    ax.set_title('Source-grounded event pathway — observational instrumentation')
    save(fig,'event_pathway')
    storage=[]
    for p in sorted((ROOT/'results/raw/stage1').glob('**/events.jsonl.gz')):
        m=load(p.parent/'manifest.json')
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        storage.append({'name':m['name'],'variant':m['variant'],'success':m.get('simulator_exit')==0,
            'raw_uncompressed_bytes':m['trace_uncompressed_bytes'],'gzip_bytes':p.stat().st_size,
            'gzip_sha256':digest,'uncompressed_sha256':m['trace_sha256'],'path':str(p.relative_to(ROOT))})
    (OUT/'trace_storage.json').write_text(json.dumps(storage,indent=2)+'\n'); write_csv('trace_storage.csv',storage)
    print('Generated 10 analysis figures plus event pathway, figure tables and trace storage inventory')

if __name__=='__main__': main()
