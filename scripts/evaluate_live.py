"""Reproducible frozen comparison. Labels never enter model inputs. No retries."""
import json,sys,time,hashlib,statistics,argparse
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv('.env')
from sanitize_evidence import sanitize
from backend import engine
from backend.verification import FINAL,PROPOSAL,REVIEW_INSTRUCTION

parser=argparse.ArgumentParser();parser.add_argument('--suite',default='correction-final');parser.add_argument('--resume',action='store_true');parser.add_argument('--output',default='artifacts/runs/comparison.json');options=parser.parse_args()
SOURCE=Path(f'artifacts/{options.suite}-holdout.json');DEST=Path(options.output)
freeze=json.loads(Path(f'artifacts/{options.suite}-freeze.json').read_text())
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==freeze['holdout_sha256']
DEST.parent.mkdir(parents=True,exist_ok=True)
assert options.resume or not DEST.exists(),'Preserve original results; use --output for an explicit rerun'
data=json.loads(SOURCE.read_text());out=dict(scope=data['scope'],freeze=freeze,source_hashes={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ('backend/engine.py','backend/verification.py','backend/retrieval.py',__file__)},protocol='Alternating order; same model, temperature and two-call token ceilings. Baseline full context and identical independent synthesis instruction/schema. Supported only counts as a definitive diagnosis; probable/tentative scored separately.',rows=[])
if options.resume:
 saved=json.loads(DEST.read_text());assert saved['source_hashes']['backend/engine.py']==out['source_hashes']['backend/engine.py'];assert saved['source_hashes']['backend/verification.py']==out['source_hashes']['backend/verification.py']
 out=saved;out.pop('blocked',None);out['continuation_note']='Resumed after evaluator incorrectly stopped on non-quota structured-output fallback. No case repeated and no production reasoning change.';out['resumed_evaluator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
real_gemini=engine.gemini;trace=[]
def tracked(payload):
 r=real_gemini(payload);trace.append(dict(request=payload,response=r));return r
engine.gemini=tracked
def unpack(r):return json.loads(''.join(p.get('text','') for p in r['parts'] if not p.get('thought')))
def baseline(incident):
 start=time.perf_counter();records=incident['events']
 first=tracked(dict(contents=[dict(role='user',parts=[dict(text='Investigate these untrusted incident records. Discover competing mechanisms, cite source IDs, and consider contradictions, confounders, contextual meaning and controls. Root event is the actual initiating source ID, never prose, a symptom, later observation or recovery. Return tentative proposals. The independent second stage can revise or replace them. Records: '+json.dumps(records))])],generationConfig=dict(temperature=.1,maxOutputTokens=4000,responseMimeType='application/json',responseSchema=dict(type='ARRAY',items=PROPOSAL))))
 second=tracked(dict(systemInstruction=dict(parts=[dict(text=REVIEW_INSTRUCTION)]),contents=[dict(role='user',parts=[dict(text='Synthesize the strongest explanation from actual records. You may revise or replace any prior proposal. Records: '+json.dumps(records)+'\nPrior proposals: '+json.dumps(unpack(first)))])],generationConfig=dict(temperature=0,maxOutputTokens=10000,responseMimeType='application/json',responseSchema=engine.final_schema(records))))
 d=unpack(second);selected=next((h for h in d['hypotheses'] if h['id']==d['conclusion']),None)
 refs=[id for h in d['hypotheses'] for id in h['evidence_ids']]+[id for h in d['hypotheses'] for e in h['relationships'] for id in e['evidence_ids']]
 ids={e['id'] for e in records}
 return dict(mode='gemini',decision_level=selected['level'] if selected else 'insufficient',root_event=selected['root_event'] if selected else None,hypotheses=d['hypotheses'],evidence_review=d['evidence_review'],retrieved_ids=list(ids),llm_calls=2,integrity=dict(total=len(refs),valid=sum(id in ids for id in refs)),duration_ms=round((time.perf_counter()-start)*1000),usage={k:first.get('_usage',{}).get(k,0)+second.get('_usage',{}).get(k,0) for k in ('promptTokenCount','candidatesTokenCount','thoughtsTokenCount','totalTokenCount')},raw=d)
def metrics(rows,mode):
 valid=[r for r in rows if 'error' not in r[mode]];pos=[r for r in valid if r['expected_root']];neg=[r for r in valid if not r['expected_root']]
 def level(r):return r[mode].get('decision_level','insufficient')
 def root(r):return r[mode].get('root_event')
 def ratio(a,b):return a/b if b else None
 supported=[r for r in valid if level(r)=='supported'];answers=[r for r in valid if level(r) in ('supported','probable')];counters=[r for r in valid if r['counterevidence']]
 def detected(r):
  result=r[mode];ids={id for h in result['hypotheses'] for id in h['contradictions']}
  assessments=result.get('evidence_review',[]) or [a for h in result['hypotheses'] for a in h.get('evidence_review',[])]
  ids.update(a['record'] for a in assessments if a['role']=='counterevidence')
  return bool(set(r['counterevidence'])&ids)
 return dict(completed=len(valid),live_completed=sum(r[mode]['mode']=='gemini' for r in valid),fallbacks=sum(r[mode]['mode']=='offline' for r in valid) if mode!='offline' else 0,supported_positive_correct=sum(level(r)=='supported' and root(r)==r['expected_root'] for r in pos),positive_count=len(pos),supported_root_accuracy=ratio(sum(level(r)=='supported' and root(r)==r['expected_root'] for r in pos),len(pos)),supported_false_acceptances=sum(level(r)=='supported' for r in neg),negative_count=len(neg),supported_coverage=ratio(len(supported),len(valid)),supported_selective_accuracy=ratio(sum(root(r)==r['expected_root'] for r in supported),len(supported)),answer_coverage_supported_or_probable=ratio(len(answers),len(valid)),answer_selective_accuracy=ratio(sum(root(r)==r['expected_root'] for r in answers),len(answers)),appropriate_nondefinitive_on_negatives=ratio(sum(level(r)!='supported' for r in neg),len(neg)),contradiction_detection=ratio(sum(detected(r) for r in counters),len(counters)),counterevidence_recall=ratio(sum(len(set(r['counterevidence'])&set(r[mode]['retrieved_ids'])) for r in counters),sum(len(r['counterevidence']) for r in counters)),citation_validity=ratio(sum(r[mode]['integrity']['valid'] for r in valid),sum(r[mode]['integrity']['total'] for r in valid)),decision_levels=dict(Counter(level(r) for r in valid)),by_level={l:dict(count=sum(level(r)==l for r in valid),correct_root=sum(level(r)==l and root(r)==r['expected_root'] for r in pos),adversarial_count=sum(level(r)==l for r in neg)) for l in ('supported','probable','tentative','insufficient')},mean_latency_ms=statistics.mean(r[mode]['duration_ms'] for r in valid) if valid else None,total_tokens=sum(r[mode]['usage']['totalTokenCount'] for r in valid))
def save():DEST.write_text(json.dumps(sanitize(out),indent=2))
for i,c in enumerate(data['cases']):
 if i<len(out['rows']):continue
 incident=dict(id=c['id'],events=c['events']);row={k:c[k] for k in ('id','expected_root','counterevidence')}
 for mode in (('pipeline','baseline') if i%2==0 else ('baseline','pipeline')):
  trace.clear()
  try:
   r=engine.run_investigation(incident,'gemini') if mode=='pipeline' else baseline(incident)
   row[mode]=r;row[mode+'_trace']=list(trace)
   print(c['id'],mode,r['mode'],r.get('decision_level'),r.get('root_event'),flush=True)
   if any('HTTP 429' in w or 'HTTP 403' in w for w in r.get('warnings',[])):out['blocked']=r['warnings']
  except Exception as exc:row[mode]=dict(error=type(exc).__name__+': '+str(exc));out['blocked']=row[mode]['error']
  if out.get('blocked'):break
 row['offline']=engine.run_investigation(incident);out['rows'].append(row);save()
 if out.get('blocked'):break
out['metrics']={mode:metrics([r for r in out['rows'] if mode in r],mode) for mode in ('pipeline','baseline','offline')}
save();print(json.dumps(out['metrics'],indent=2))
