"""Exact logical bank bits, separated from host and dynamic audit structures."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]

def bank(l,h,g,c):
    lb=(l-1).bit_length();gb=(max(g,c)-1).bit_length()
    parts=dict(local_counters=2*l,local_histories=h*lb,global_counters=2*g,global_history=gb,choice_counters=2*c)
    return dict(entries=dict(local=l,history=h,global_=g,choice=c),local_history_width=lb,global_history_width=gb,bits=parts,total_bits=sum(parts.values()))

def main():
    full=bank(2048,2048,8192,8192);half=bank(1024,1024,4096,4096);f=full['total_bits'];h=half['total_bits']
    rows=[]
    for mode,user,k,u,control,tags in [('P0',f,0,0,0,0),('P0M',f,f,f,0,4),('P1',f,f,f,66,68),('P2',2*h,f,f,0,4),('P3',2*f,f,f,0,4)]:
        registry=0 if mode=='P0' else 130
        rows.append(dict(mode=mode,user_bits=user,kernel_bits=k,unknown_bits=u,bank_control_bits=control,ownership_registry_bits=registry,persistent_control_bits=control+registry,persistent_total_bits=user+k+u+control+registry,additional_routing_tag_bits_per_live_history=tags))
    data=dict(full_bank=full,half_bank=half,configurations=rows,
              control_definition='Functional routing in non-P0 modes: two fixed A/B registry slots, each 64-bit raw CR3 plus valid bit = 130 bits; labels implicit in slot. P1 additionally uses 2-bit last protected identity (none/A/B) and 64-bit user-bank generation. P0 ownership tracking is audit-only. Initial activation is not a reset. Generation exhaustion is rejected.',
              dynamic_tag_definition='Non-P0: 2-bit original owner plus 2-bit bank identity; P1 also 64-bit saved generation. Add tag_bits*N_live separately; do not include them in table entry budget.',
              exclusions='Existing recovery snapshots, transient C++ maps/objects, diagnostic counters/hashes/write versions, dormant legacy vectors in banked modes and unused audit bank in legacy P0 are simulator bookkeeping, not additional active modeled tables. No physical hardware packing/latency or area model is claimed.',
              p2_user_entry_budget_matches_p0m=True,p2_user_bit_budget_matches_p0m=False,
              p2_user_bit_difference=h*2-f,reset_bits_per_event=f,logical_reset_latency_cycles=0)
    out=ROOT/'results/processed/stage2b/isolation/storage.json';out.write_text(json.dumps(data,indent=2));print(json.dumps(rows,indent=2))

if __name__=='__main__':main()
