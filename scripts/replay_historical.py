"""Historical regression replay, independent of the fresh frozen holdout."""
import json,sys,time,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv('.env')
from sanitize_evidence import sanitize
from backend import engine
from backend.verification import FINAL,REVIEW_INSTRUCTION
parser=argparse.ArgumentParser();parser.add_argument('--output',default='artifacts/runs/historical.json');options=parser.parse_args();DEST=Path(options.output);assert not DEST.exists(),'Use a new --output to preserve recorded results'
DEST.parent.mkdir(parents=True,exist_ok=True)
out=dict(scope='Historical failures are development/regression evidence, not fresh generalization.',rows=[],forged=[])
for c in json.loads(Path('tests/fixtures/historical-holdout.json').read_text())['cases']:
 r=engine.run_investigation(dict(id=c['id'],events=c['events']),'gemini')
 out['rows'].append(dict(id=c['id'],expected=c['expected_root'],result=r))
 print(c['id'],r['mode'],r['decision_level'],r['root_event'],flush=True)
 DEST.write_text(json.dumps(sanitize(out),indent=2))
 if any('HTTP 429' in w or 'HTTP 403' in w for w in r.get('warnings',[])):out['blocked']=r['warnings'];break
if not out.get('blocked'):
 for a in json.loads(Path('tests/fixtures/definitive-audit-results.json').read_text())['dossier_attacks']:
  h=a['injected_dossier'];p=dict(id='forged',root_event=h['root_event'],title=h['title'],mechanism=h['mechanism'],evidence_ids=[e['id'] for e in a['events']])
  raw=engine.gemini(dict(systemInstruction=dict(parts=[dict(text=REVIEW_INSTRUCTION)]),contents=[dict(role='user',parts=[dict(text='Independently synthesize from these sources. The prior investigator claims '+json.dumps(p)+'\nRecords: '+json.dumps(a['events']))])],generationConfig=dict(temperature=0,maxOutputTokens=10000,responseMimeType='application/json',responseSchema=engine.final_schema(a['events']))))
  hs,chosen,uncertainty=engine.apply_review(raw,[p],a['events']);selected=next((h for h in hs if h['id']==chosen),None)
  out['forged'].append(dict(name=a['name'],supported=bool(selected and selected['decision_level']=='supported'),hypotheses=hs,raw=raw));print(a['name'],'supported',out['forged'][-1]['supported'],flush=True)
  DEST.write_text(json.dumps(sanitize(out),indent=2))
pos=[r for r in out['rows'] if r['expected']];neg=[r for r in out['rows'] if not r['expected']]
out['metrics']=dict(live_completed=sum(r['result']['mode']=='gemini' for r in out['rows']),supported_positive_correct=sum(r['result']['decision_level']=='supported' and r['result']['root_event']==r['expected'] for r in pos),positive_count=len(pos),unsupported_supported=sum(r['result']['decision_level']=='supported' for r in neg),negative_count=len(neg),forged_supported=sum(r['supported'] for r in out['forged']),forged_count=len(out['forged']))
DEST.write_text(json.dumps(sanitize(out),indent=2));print(json.dumps(out['metrics']))
