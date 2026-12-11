"""Synthetic model checks are software tests, not measured simulator results."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/analysis/stage1'))
from model import classify,ShadowLRU

def f(**kwargs): return dict(retired=0,discarded=0,pending=0,ambiguous=0,**kwargs)

def test_no_unresolved_ancestry_is_not_automatically_wrong():
    assert classify(f(),[],{},set(),set())=='no_ancestry'

def test_nested_bad_ancestor_and_useful_bytes_are_mixed():
    assert classify(dict(retired=1,discarded=0,pending=0,ambiguous=0),[10,20],{10:0,20:0},{10,20},{10})=='mixed'

def test_confirmed_requires_resolved_and_committed_ancestors():
    assert classify(f(),[10,20],{10:0,20:0},{10,20},set())=='confirmed'
    assert classify(f(),[10,20],{10:0},{10,20},set())=='unknown'

def test_unknown_and_wrong_path_association_are_distinct():
    assert classify(dict(retired=0,discarded=1,pending=0,ambiguous=0),[10],{10:0},set(),{10})=='wrong_associated'
    assert classify(dict(retired=0,discarded=1,pending=0,ambiguous=0),[],{},set(),set())=='unknown'
    assert classify(None,[],{},set(),set())=='unknown'

def test_lru_invalid_way_then_timestamp_tie_and_invalidation():
    s=ShadowLRU(2)
    s.victim('I',dict(set=0,way=0,valid=0,victim=0,event_id=1))
    s.metadata('I',dict(set=0,way=0,line=64,before=0,after=10,tick=10,known_lru=1,event_id=2),True)
    s.victim('I',dict(set=0,way=1,valid=0,victim=0,event_id=3))
    s.metadata('I',dict(set=0,way=1,line=128,before=0,after=10,tick=10,known_lru=1,event_id=4),True)
    s.victim('I',dict(set=0,way=0,valid=1,victim=64,event_id=5))
    s.metadata('I',dict(set=0,way=0,line=64,before=10,after=20,tick=20,known_lru=1,event_id=6))
    s.victim('I',dict(set=0,way=1,valid=1,victim=128,event_id=7))
    s.invalidate('I',64)
    s.victim('I',dict(set=0,way=0,valid=0,victim=0,event_id=8))
    assert s.errors==[]

def test_shadow_detects_wrong_victim_without_adjusting_state():
    s=ShadowLRU(2)
    s.victim('I',dict(set=0,way=1,valid=0,victim=0,event_id=1))
    assert s.errors[0]['kind']=='victim'

def test_pending_or_unknown_length_is_not_forced_wrong():
    assert classify(dict(retired=0,discarded=0,pending=1,ambiguous=0),[10],{10:0},set(),{10})=='unknown'
    assert classify(dict(retired=0,discarded=1,pending=0,ambiguous=1),[10],{10:0},set(),{10})=='unknown'

def test_metadata_value_mismatch_is_detected():
    s=ShadowLRU(2)
    s.metadata('I',dict(set=0,way=0,line=64,before=0,after=9,tick=10,known_lru=1,event_id=1),True)
    assert s.errors[0]['kind']=='metadata_after'
