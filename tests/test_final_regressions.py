import copy,json,unittest
from pathlib import Path
from backend import engine
from backend.semantics import support
from backend.simulation import validate_model

class FinalRegressions(unittest.TestCase):
 def test_previous_numeric_context_and_marker_attacks(self):
  old=json.loads(Path('tests/fixtures/definitive-audit-results.json').read_text())
  for c in old['semantic']:
   if not c['expected']:self.assertFalse(support(c['claim'],c['source'])[0],c['name'])
  self.assertTrue(support('Counter is 123456789012345678901234567891.','Counter is 123456789012345678901234567891.')[0])
 def test_previous_forged_dossiers_fail_closed(self):
  old=json.loads(Path('tests/fixtures/definitive-audit-results.json').read_text())
  for c in old['dossier_attacks']:
   d=dict(hypotheses=[c['injected_dossier']],conclusion='V0',uncertainty='')
   self.assertIsNone(engine.apply_review(dict(parts=[dict(text=json.dumps(d))]),[],c['events'])[1])
 def test_explicit_ids_not_starved_by_safety_or_query_hits(self):
  events=[dict(id=f'r{i}',time=f'10:{i:02d}:00',text='No routine telemetry change occurred.') for i in range(50)]
  wanted=['r30','r31','r32','r33','r34','r35']
  selected,_,_,_=engine.execute_tools(events,[dict(name='search_evidence',args=dict(query='routine telemetry',record_ids=wanted))])
  self.assertTrue(set(wanted)<={e['id'] for e in selected});self.assertLessEqual(len(selected),24)
 def test_previous_paraphrased_counterevidence_is_retrieved(self):
  events=[dict(id=f'r{i}',time=f'10:{i:02d}:00',text='Routine database telemetry.') for i in range(24)]
  events[12]['text']='The advertised transition describes a retired replica; live state is identical across the interval.'
  selected,_,_,_=engine.execute_tools(events,[dict(name='search_evidence',args=dict(query='database telemetry failure'))])
  self.assertIn('r12',{e['id'] for e in selected})
 def test_overflow_malformed_and_huge_integer_payloads(self):
  model=dict(unit='s',nodes=[dict(id='failure',label='Failure',parents=[],rule='all')],simulation=dict(capacity=100,arrival_rate=100,service_seconds=1))
  for key,value in [('service_seconds',1e308),('capacity',10**400),('effects',[]),('service_seconds',True)]:
   m=copy.deepcopy(model);m['simulation'][key]=value
   with self.assertRaises(ValueError):validate_model(m)
if __name__=='__main__':unittest.main()
