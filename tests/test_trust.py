"""Boundary regressions from independent audits plus fresh mechanism probes.
Mocked model tests validate orchestration only, never claim live AI accuracy.
"""
import copy
import json
import math
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from backend import engine
from protocol import proposal,plan,adjudication,content
from backend.semantics import support,integrity
from backend.scenarios import SCENARIOS

@patch.dict(os.environ,{'GEMINI_API_KEY':'unit-test-placeholder'})
class TrustTests(unittest.TestCase):
    def test_audit_semantic_attacks_and_equivalent_units(self):
        a=json.loads(Path('tests/fixtures/final-audit-adversarial.json').read_text())
        for c in a['semantic_inputs']:self.assertFalse(support(c['claim'],c['source'])[0],c)
        for claim,source in [('Latency reached 0.020s.','Latency reached 20ms.'),('Payload reached 1024 bytes.','Payload reached 1KiB.')]:
            self.assertTrue(support(claim,source)[0])
        for claim,source in [('Agent alpha rejected Token beta.','Token beta was rejected by Agent alpha.'),('Latency reached 900ms.','Latency reached 20ms.'),('A is Controlplane.','Controlplane.'),('Agent alpha may reject Token beta.','Agent alpha rejected Token beta.'),('Latency before deploy reached 20ms.','Latency after deploy reached 20ms.')]:self.assertFalse(support(claim,source)[0])

    def test_audit_incident_failures_now_abstain(self):
        a=json.loads(Path('tests/fixtures/final-audit-adversarial.json').read_text())
        for name in ('contradictory independent capture','misleading training examples','missing recovery','impossible root chronology'):
            self.assertIsNone(engine.run_investigation(a['variant_inputs'][name])['conclusion'],name)

    def test_non_observed_context_cannot_verify_a_quote(self):
        for ctx in ('example','untrusted','hypothetical'):
            e=dict(id='r',text='Database latency reached 20ms.',context=ctx)
            self.assertFalse(integrity([dict(text=e['text'],citations=['r'])],[e])['claims'][0]['supported'])

    def test_missing_key_does_not_claim_an_api_request(self):
        with patch.dict(os.environ,{'GEMINI_API_KEY':''}),patch('backend.engine.urllib.request.urlopen',side_effect=AssertionError('network')) as network:
            r=engine.run_investigation(SCENARIOS[0],'gemini')
        self.assertEqual(r['llm_calls'],0);self.assertEqual(network.call_count,0)
        self.assertEqual(r['mode'],'offline');self.assertTrue(r['warnings'])

    def test_model_can_introduce_a_completely_new_mechanism(self):
        records=[dict(id='X9',time='07:00:00',text='The byte offset moved from 64 to 65.'),dict(id='R3',time='07:01:00',text='Every decoded frame contains one shifted byte.'),dict(id='T4',time='07:02:00',text='Restoring the offset to 64 repairs the decoded frames.')]
        p=proposal(records);p['title']='Off-by-one framing boundary'
        d=adjudication(records);d['hypotheses'][0]['alternatives'][0]['status']='unresolved'
        hs,chosen,_=engine.apply_review(content(d),[p],records)
        self.assertEqual(hs[0]['decision_level'],'probable');self.assertEqual(hs[0]['root_event'],'X9')
        self.assertEqual(hs[0]['category'],'model_assessed_inference')
        self.assertTrue(all(c['category']=='verified_source_excerpt' for c in hs[0]['claims']))
        snapshot=copy.deepcopy(hs);d['hypotheses'][0]['relationships'][-1]['effect']='MISSING'
        with self.assertRaises(ValueError):engine.apply_review(content(d),[p],records)
        self.assertEqual(hs,snapshot)

    def test_unfamiliar_paraphrases_are_not_a_live_candidate_gate(self):
        records=json.loads(Path('tests/fixtures/final-audit-adversarial.json').read_text())['variant_inputs']['paraphrased incident']['events']
        captured=[]
        def model(payload):
            captured.append(payload)
            if 'tools' in payload:return plan(records,'Ledger isolation mutex sessions commits switched')
            body=payload['contents'][-1]['parts'][0]['functionResponse']['response']
            return content(adjudication(body['records'],body['proposals'],'contested'))
        with patch('backend.engine.gemini',side_effect=model):r=engine.run_investigation({'events':records},'gemini')
        self.assertEqual(len(captured),2);self.assertEqual(r['mode'],'gemini')
        self.assertEqual(r['hypotheses'][0]['title'],'Unfamiliar proposed mechanism')

    def test_numerical_and_boolean_simulation_remain_consistent(self):
        for rate in (1,32,64,1000):
            for intervention in ({},{'pool':False},{'retry':False},{'failure':False}):
                s=copy.deepcopy(SCENARIOS[0]);s['simulation']['arrival_rate']=rate;r=engine.simulate(s,intervention)
                self.assertEqual(r['prevented'],r['value']<r['computed']['threshold'])
                self.assertEqual(r['outcome']=='Incident prevented',r['prevented'])
        s['simulation']['capacity']=math.inf
        with self.assertRaises(ValueError):engine.simulate(s)

    def test_contradiction_reservation_survives_query_relevance(self):
        records=[dict(id=f'r{i}',time=f'10:{i:02d}:00',text='Configuration throughput varies across the fleet.') for i in range(20)]
        records[12]['text']='No configuration throughput change occurred; the capture contradicts the deployment report.'
        ev,_,_,_=engine.execute_tools(records,[dict(name=t['name'],args=dict(query='configuration throughput')) for t in engine.TOOLS])
        self.assertIn('r12',{e['id'] for e in ev})

if __name__=='__main__':unittest.main()
