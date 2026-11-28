"""Evaluation-only labels. Engine never imports fixtures or labels during reasoning."""
from .scenarios import SCENARIOS

DEMO_TRUTH={'checkout':'E1','cache':'E1','identity':'E2'}

# Additional held-out record sets are not listed in the demo UI or used by discovery.
# Small hand-authored benchmark: isolation prevents leakage, not proof of generalization.
DEVELOPMENT_CASES=[
    dict(id='disk-retention',name='Audit disk exhaustion',expected='D1',events=[
        dict(id='D1',time='10:00:00',title='Retention policy changed',kind='change',text='Audit writer retention disabled. Audit files consume disk space.'),
        dict(id='D2',time='10:01:00',title='Volume exhausted',kind='metric',text='Audit disk space exhausted. Available disk bytes=0; audit files occupy the volume.'),
        dict(id='D3',time='10:02:00',title='Writes rejected',kind='alert',text='Audit writer failure ENOSPC; audit writes rejected because disk space exhausted.'),
        dict(id='D4',time='10:05:00',title='Retention restored',kind='change',text='Audit writer retention restored; audit files removed. Disk space replenished and audit writes recover.'),
        dict(id='D5',time='10:03:00',title='Network control',kind='metric',text='Network healthy. No packet loss detected.')]),
    dict(id='resolver',name='Invalid resolver upstream',expected='N1',events=[
        dict(id='N1',time='11:00:00',title='Resolver edited',kind='change',text='Resolver configuration changes upstream address to an invalid resolver address.'),
        dict(id='N2',time='11:01:00',title='Resolution failures',kind='log',text='Resolver upstream address invalid; DNS resolution fails for upstream requests.'),
        dict(id='N3',time='11:02:00',title='Dependency failures',kind='alert',text='DNS resolver failure causes upstream connection timeouts. Resolver query queue=190.'),
        dict(id='N4',time='11:05:00',title='Resolver reverted',kind='change',text='Resolver configuration restored. Upstream address corrected; DNS resolution recovers.'),
        dict(id='N5',time='11:03:00',title='CPU control',kind='metric',text='CPU healthy and unchanged. No worker exhaustion.')]),
    dict(id='certificate',name='Expired client certificate',expected='C1',events=[
        dict(id='C1',time='12:00:00',title='Certificate expiry',kind='log',text='Client certificate expired for billing transport. Certificate validity ended at 12:00.'),
        dict(id='C2',time='12:01:00',title='TLS rejection',kind='log',text='Billing transport rejects client certificate as expired; TLS handshake fails.'),
        dict(id='C3',time='12:02:00',title='Billing unavailable',kind='alert',text='Billing transport failure: expired client certificate blocks billing requests.'),
        dict(id='C4',time='12:05:00',title='Certificate renewed',kind='change',text='Client certificate renewed. Billing transport recovers and TLS handshake succeeds.'),
        dict(id='C5',time='12:03:00',title='Database control',kind='metric',text='Database healthy. No database errors.')]),
]

def held_case(id,name,prefix,records):
    return dict(id=id,name=name,expected=prefix+'1',events=[dict(id=prefix+str(i+1),time=f'13:{i:02d}:00',title=text.split('.')[0][:100],kind='log',text=text) for i,text in enumerate(records)])

# Added after discovery rules were fixed. Do not tune reasoning against these labels.
HELD_OUT=[
    held_case('memory-cap','Worker memory limit','M',[
        'Worker configuration reduces memory limit to 64 MB. Worker memory allocation exceeds this limit.',
        'Worker memory allocation rejected: out of memory. Worker processes evicted.',
        'Worker memory failure creates job timeouts. Worker jobs fail repeatedly.',
        'Worker memory limit restored to 1024 MB. Worker memory allocation recovers; jobs complete.',
        'Network healthy. No packet loss.']),
    held_case('quota-policy','Tenant request quota','Q',[
        'Tenant quota policy changes accepted request limit to 10 per second.',
        'Tenant quota policy rejects requests with HTTP 429. Tenant request queue=200.',
        'Tenant quota failure causes rejected operations. Tenant operations timeout.',
        'Tenant quota policy restored. Accepted request limit increased; tenant operations recover.',
        'Database healthy and unchanged.']),
    held_case('credential-revocation','Revoked publisher credential','K',[
        'Publisher credential revoked during policy update. Publisher access credential removed.',
        'Publisher access rejects credential with HTTP 403. Publisher messages fail.',
        'Publisher credential failure causes message queue=100 and publication timeouts.',
        'Publisher credential restored. Publisher access recovers and message queue drains.',
        'Storage healthy. No storage failures.'])]


def cases():
    # Projection is mandatory: expected labels, simulation graphs and metadata stay out.
    for s in SCENARIOS:
        yield dict(id=s['id'],name=s['name'],events=s['events']),DEMO_TRUTH[s['id']],'demo'
    for s in HELD_OUT:
        yield dict(id=s['id'],name=s['name'],events=s['events']),s['expected'],'regression'
    import json
    from pathlib import Path
    for s in json.loads((Path(__file__).parent/'holdouts.json').read_text())['cases']:
        yield dict(id=s['id'],name=s['name'],events=s['events']),s['expected'],'held-out'


def evaluate_cases(investigator):
    rows=[]
    for incident,expected,split in cases():
        r=investigator(incident); a=r['integrity']
        rows.append(dict(id=incident['id'],name=incident['name'],split=split,expected=expected,predicted=r.get('root_event',r['conclusion']),correct=r.get('root_event',r['conclusion'])==expected,abstained=r['conclusion'] is None,claims=a['total'],valid=a['valid'],unsupported=a['unsupported']))
    total=sum(r['claims'] for r in rows)
    held=[r for r in rows if r['split']=='held-out'];positive=[r for r in rows if r['expected'] is not None];answered=[r for r in rows if not r['abstained']];negative=[r for r in rows if r['expected'] is None]
    import json
    from pathlib import Path
    from .semantics import support
    data=json.loads((Path(__file__).parent/'holdouts.json').read_text())
    checks=[dict(c,supported=support(c['claim'],c['source'])[0]) for c in data['semantic']]
    invalid=[c for c in checks if not c['expected']];valid=[c for c in checks if c['expected']]
    contradictions=[c for c in data['cases'] if c.get('contradiction')]
    detected=0
    for c in contradictions:
        r=investigator(dict(id=c['id'],name=c['name'],events=c['events']))
        detected+=any(c['contradiction'] in h['contradictions'] for h in r['hypotheses'])
    held_positive=[r for r in held if r['expected'] is not None]
    return dict(mode='offline',scope='12 synthetic cases: three demos, three prior regressions and six frozen diverse holdouts. Labels never enter reasoning. Root accuracy excludes negative cases; task accuracy includes correct abstentions. Proof checks are not general NLI. No measured live Gemini accuracy; these small samples do not establish population generalization.',rows=rows,root_cause_accuracy=sum(r['correct'] for r in positive)/len(positive),task_accuracy=sum(r['correct'] for r in rows)/len(rows),held_out_accuracy=sum(r['correct'] for r in held)/len(held),held_out_root_accuracy=sum(r['correct'] for r in held_positive)/len(held_positive),answer_coverage=len(answered)/len(rows),selective_accuracy=sum(r['correct'] for r in answered)/len(answered) if answered else None,semantic_false_acceptance=sum(c['supported'] for c in invalid)/len(invalid),semantic_equivalence_recall=sum(c['supported'] for c in valid)/len(valid),semantic_checks=checks,contradiction_detection=detected/len(contradictions) if contradictions else None,contradiction_cases=len(contradictions),abstention_accuracy=sum(r['abstained'] for r in negative)/len(negative) if negative else None,citation_validity=sum(r['valid'] for r in rows)/total if total else None,unsupported_claim_rate=sum(r['unsupported'] for r in rows)/total if total else None,abstention_rate=sum(r['abstained'] for r in rows)/len(rows),total_claims=total)
