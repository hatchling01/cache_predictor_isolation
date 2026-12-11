"""Independent offline request classification and timestamp-LRU reference model."""
CATEGORIES=('no_ancestry','confirmed','wrong_associated','mixed','unknown')

def classify(final,ancestors,resolved,committed,bad):
    if final is None: return 'unknown'
    if final.get('retired',0) and final.get('discarded',0): return 'mixed'
    if final.get('ambiguous',0) or final.get('pending',0): return 'unknown'
    if any(branch in bad for branch in ancestors):
        return 'mixed' if final.get('retired',0) else 'wrong_associated'
    if not ancestors:
        return 'unknown' if final.get('discarded',0) else 'no_ancestry'
    if final.get('discarded',0): return 'unknown'
    if all(branch in resolved and branch in committed for branch in ancestors): return 'confirmed'
    return 'unknown'

class ShadowLRU:
    """Check actual placement/metadata stream; no filtered counterfactual claims."""
    def __init__(self,ways=8):
        self.ways=ways
        self.slots={}
        self.by_line={}
        self.checked_victims=0
        self.checked_metadata=0
        self.errors=[]
    def invalidate(self,cache,line):
        key=self.by_line.pop((cache,line),None)
        if key is not None: self.slots.pop(key,None)
    def victim(self,cache,event):
        candidates=[self.slots.get((cache,event['set'],w),(None,0))[1] for w in range(self.ways)]
        expected=min(range(self.ways),key=lambda w:(candidates[w],w))
        if expected!=event['way']:
            self.errors.append({'kind':'victim','event_id':event['event_id'],'expected_way':expected,'actual_way':event['way']})
        old=self.slots.get((cache,event['set'],event['way']))
        if bool(old)!=bool(event['valid']) or (old and old[0]!=event['victim']):
            self.errors.append({'kind':'victim_validity','event_id':event['event_id']})
        self.checked_victims+=1
    def metadata(self,cache,event,reset=False):
        key=(cache,event['set'],event['way'])
        old=self.slots.get(key)
        if not reset and (old is None or old[0]!=event['line']):
            self.errors.append({'kind':'touch_nonresident_line','event_id':event['event_id']})
        before=old[1] if old else 0
        if event.get('known_lru') and before!=event['before']:
            self.errors.append({'kind':'metadata_before','event_id':event['event_id'],'expected':before,'actual':event['before']})
        if event.get('known_lru') and event['after']!=event['tick']:
            self.errors.append({'kind':'metadata_after','event_id':event['event_id']})
        if old: self.by_line.pop((cache,old[0]),None)
        self.slots[key]=(event['line'],event['tick'] if event.get('known_lru') else event['after'])
        self.by_line[(cache,event['line'])]=key
        self.checked_metadata+=1
