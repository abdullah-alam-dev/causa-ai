"""Original regression coverage migrated to event-derived hypotheses and computed metrics."""
import copy
import json
import os
import unittest
from unittest.mock import patch
from backend import engine
from protocol import plan,adjudication,content
from backend.engine import evaluate, integrity, retrieve, run_investigation, simulate, TOOLS
from backend.scenarios import SCENARIOS, public_scenario
from backend.evaluation import DEMO_TRUTH

ROOTS={'checkout':'pool','cache':'coalescing','identity':'egress'}

def planned(query='configuration changes failure timeout recovery',events=None):
    return plan(events or SCENARIOS[0]['events'],query)

def review_for(result,verdict='supported'):
    return content(adjudication(result['events'],result['proposals'],verdict))

@patch.dict(os.environ,{'GEMINI_API_KEY':'unit-test-placeholder'})
class EngineTests(unittest.TestCase):
    def test_regression_evaluation(self):
        r=evaluate()
        self.assertEqual(len(r['rows']),12)
        positive=[x for x in r['rows'] if x['expected'] is not None]
        self.assertEqual(r['root_cause_accuracy'],sum(x['correct'] for x in positive)/len(positive))
        self.assertEqual(r['total_claims'],sum(x['claims'] for x in r['rows']))

    def test_no_truth_label_used_by_investigator(self):
        for s in SCENARIOS:
            self.assertNotIn('truth',s);self.assertNotIn('candidates',s)
            r=run_investigation({'events':s['events']})
            self.assertIsNone(r['conclusion'])
            self.assertEqual(r['tentative_lead'],DEMO_TRUTH[s['id']])
            self.assertTrue(all(h['verdict']!='supported' for h in r['hypotheses']))
            self.assertNotIn('truth',public_scenario(s))

    def test_temporal_order_is_reconstructed(self):
        r=run_investigation(SCENARIOS[2])
        self.assertEqual(r['timeline'][0]['id'],'E5');self.assertEqual(r['llm_calls'],0);self.assertEqual(len(r['trace']),6)

    def test_actual_tf_idf_search(self):
        self.assertEqual(retrieve(SCENARIOS[2]['events'],'NTP clock skew')[0]['event_id'],'E6')
        self.assertEqual(retrieve(SCENARIOS[0]['events'],'zzzzzz'),[])

    def test_integrity_rejects_fabrication_and_bad_citations(self):
        e=SCENARIOS[0]['events'][0]
        r=integrity([dict(text=e['text'],citations=['E1']),dict(text='A fabricated cause happened',citations=['E1']),dict(text=e['text'],citations=['E999']),dict(text=e['text'],citations=[]),dict(text=e['text'],citations=['E1','E2']),dict(text='pool',citations=['E1'])],SCENARIOS[0]['events'])
        self.assertEqual(r['supported'],1);self.assertEqual(r['unsupported'],5)

    def test_root_interventions_prevent_all_three(self):
        for s in SCENARIOS:
            self.assertFalse(simulate(s)['prevented'])
            result=simulate(s,{ROOTS[s['id']]:False})
            self.assertTrue(result['prevented']);self.assertLess(result['value'],result['baseline'])

    def test_alternate_path_still_causes_failure(self):
        r=simulate(SCENARIOS[0],{'retry':False})
        self.assertFalse(r['states']['cpu']);self.assertTrue(r['states']['queue']);self.assertFalse(r['prevented'])
        self.assertLess(r['value'],r['baseline'])

    def test_and_rule_and_internal_interventions(self):
        s=SCENARIOS[1]
        self.assertTrue(simulate(s,{'invalidation':False})['prevented'])
        self.assertFalse(simulate(s,{'coalescing':False,'fanout':True})['prevented'])

    def test_invalid_model_inputs(self):
        for payload in ({'missing':False},{'pool':'false'}):
            with self.assertRaises(ValueError):simulate(SCENARIOS[0],payload)
        s=copy.deepcopy(SCENARIOS[0]);s['nodes'][0]['parents']=['failure']
        with self.assertRaises(ValueError):simulate(s)

    @patch('backend.engine.gemini',side_effect=RuntimeError('offline'))
    def test_llm_failure_is_explicit_and_not_retried(self,model):
        r=run_investigation(SCENARIOS[0],'gemini')
        self.assertEqual(model.call_count,1);self.assertEqual(r['mode'],'offline');self.assertTrue(r['warnings'])

    def test_two_call_bound_and_skeptic_veto(self):
        calls=[]
        def model(payload):
            calls.append(payload)
            if len(calls)==1:return planned(' '.join(e['text'] for e in SCENARIOS[0]['events'])[:500])
            body=payload['contents'][-1]['parts'][0]['functionResponse']['response']
            return review_for(dict(events=body['records'],proposals=body['proposals']),'rejected')
        with patch('backend.engine.gemini',side_effect=model):r=run_investigation(SCENARIOS[0],'gemini')
        self.assertEqual(len(calls),2);self.assertEqual(r['llm_calls'],2);self.assertIsNone(r['conclusion']);self.assertEqual(r['mode'],'gemini')
        self.assertIn('tools',calls[0]);self.assertNotIn('tools',calls[1])
        self.assertIn('functionResponse',calls[1]['contents'][-1]['parts'][0])
        self.assertIn('responseSchema',calls[1]['generationConfig'])

    def test_hallucinated_model_claim_is_withheld(self):
        def model(payload):
            if 'tools' in payload:return planned('DB_POOL_MAX')
            body=payload['contents'][-1]['parts'][0]['functionResponse']['response']
            d=adjudication(body['records'],body['proposals']);d['hypotheses'][0]['evidence_ids']=['MISSING']
            return content(d)
        with patch('backend.engine.gemini',side_effect=model):r=run_investigation(SCENARIOS[0],'gemini')
        self.assertIsNone(r['conclusion']);self.assertEqual(r['mode'],'offline');self.assertEqual(r['llm_calls'],2)
        self.assertTrue(any('Unretrieved citation' in w for w in r['warnings']))

if __name__=='__main__':unittest.main()
