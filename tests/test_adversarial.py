import copy
import json
import os
import unittest
from unittest.mock import patch
from backend import engine
from backend.scenarios import SCENARIOS
from backend.evaluation import cases, DEVELOPMENT_CASES
from test_engine import planned,review_for
from protocol import adjudication,content

@patch.dict(os.environ,{'GEMINI_API_KEY':'unit-test-placeholder'})
class AdversarialTests(unittest.TestCase):
    def test_healthy_text_cannot_be_overridden_by_old_titles(self):
        for original in SCENARIOS:
            s=copy.deepcopy(original)
            for e in s['events']:e['text']='All systems are healthy. No failures or configuration changes occurred.'
            self.assertIsNone(engine.run_investigation(s)['conclusion'])

    def test_retrieval_is_essential_and_failure_abstains(self):
        for side_effect in (None,RuntimeError('index unavailable')):
            with patch('backend.engine.retrieve',return_value=[],side_effect=side_effect):
                r=engine.run_investigation(SCENARIOS[0])
            self.assertIsNone(r['conclusion']);self.assertEqual(r['integrity']['total'],0)

    def test_missing_support_records_never_crash(self):
        s=copy.deepcopy(SCENARIOS[0]);s['events']=[e for e in s['events'] if e['id']!='E7']
        self.assertIsNone(engine.run_investigation(s)['conclusion'])
        for e in SCENARIOS[0]['events']:
            engine.run_investigation({'events':[e]})

    def test_impossible_recovery_chronology_abstains(self):
        s=copy.deepcopy(SCENARIOS[0]);s['events'][0]['time']='23:59:00';s['events'][-1]['time']='00:00:00'
        r=engine.run_investigation(s)
        self.assertIsNone(r['conclusion']);self.assertTrue(r['warnings'])

    def test_direct_contradiction_contests_hypothesis(self):
        events=[dict(id='A',time='10:00:00',text='Worker memory limit reduced. Worker memory allocation blocked.'),dict(id='B',time='10:01:00',text='Worker memory allocation fails. Worker requests timeout.'),dict(id='C',time='10:02:00',text='Worker memory limit restored. Worker memory allocation recovers.'),dict(id='D',time='10:01:30',text='No worker memory allocation blocked. Worker memory limit unchanged.')]
        hs=engine.analyze_evidence(events)
        root=next(h for h in hs if h['id']=='A')
        self.assertNotEqual(root['verdict'],'supported');self.assertIn('D',root['contradictions'])

    def test_quantity_negation_temporal_and_causal_semantics(self):
        source='Worker memory limit is reduced to 64 MB after deployment.'
        self.assertFalse(engine.semantic_support('Worker memory limit is reduced to 128 MB after deployment.',source)[0])
        self.assertFalse(engine.semantic_support('Worker memory limit is not reduced to 64 MB after deployment.',source)[0])
        self.assertFalse(engine.semantic_support('Worker memory limit is reduced to 64 MB before deployment.',source)[0])
        # Dropping the present copula changes scope; no heuristic entailment.
        self.assertFalse(engine.semantic_support('After deployment worker memory limit reduced to 64 MB.',source)[0])
        self.assertTrue(engine.semantic_support(source,source)[0])
        self.assertFalse(engine.semantic_support('Deployment proves worker memory limit caused failure.',source)[0])

    def test_unretrieved_citations_are_invalid(self):
        e=SCENARIOS[0]['events'][0]
        self.assertEqual(engine.integrity([dict(text=e['text'],citations=['E1'])],[])['unsupported'],1)

    def test_renamed_ids_and_unknown_mechanisms(self):
        for case in DEVELOPMENT_CASES:
            s=copy.deepcopy(case)
            for e in s['events']:e['id']='unseen-'+e['id']
            r=engine.run_investigation({'events':s['events']})
            self.assertIsNone(r['conclusion'])
            self.assertEqual(r['tentative_lead'],'unseen-'+case['expected'])

    def test_evaluation_labels_and_graphs_never_enter_investigation(self):
        seen=[]
        from backend.evaluation import evaluate_cases
        def spy(s):
            seen.append(s)
            self.assertEqual(set(s),{'id','name','events'})
            self.assertNotIn('expected',json.dumps(s));return engine.run_investigation(s)
        result=evaluate_cases(spy)
        self.assertEqual(len(seen),13);self.assertEqual(len([r for r in result['rows'] if r['split']=='held-out']),6)

    def test_simulation_is_parameter_sensitive_not_anchor_selection(self):
        s=copy.deepcopy(SCENARIOS[0]);before=engine.simulate(s)
        s['simulation']['arrival_rate']*=.5;after=engine.simulate(s)
        self.assertNotEqual(before['value'],after['value'])
        s['baseline']=999999
        self.assertEqual(after['value'],engine.simulate(s)['value'])

    def test_no_key_offline_never_uses_network(self):
        with patch.dict(os.environ,{'GEMINI_API_KEY':''}),patch('backend.engine.urllib.request.urlopen',side_effect=AssertionError('network')) as net:
            for s in SCENARIOS:
                r=engine.run_investigation(s)
                self.assertIsNone(r['conclusion']);self.assertIsNotNone(r['tentative_lead'])
                self.assertTrue(all(h['verdict']!='supported' for h in r['hypotheses']))
            self.assertEqual(net.call_count,0)

    def test_invalid_last_review_does_not_apply_earlier_veto(self):
        baseline=engine.run_investigation(SCENARIOS[0])
        def model(payload):
            if 'tools' in payload:return planned(' '.join(e['text'] for e in SCENARIOS[0]['events'])[:500])
            body=payload['contents'][-1]['parts'][0]['functionResponse']['response']
            review=review_for(dict(events=body['records'],proposals=body['proposals']),'rejected')
            data=json.loads(review['parts'][0]['text']);data['hypotheses'][-1]['level']='INVALID'
            return dict(parts=[dict(text=json.dumps(data))])
        with patch('backend.engine.gemini',side_effect=model):r=engine.run_investigation(SCENARIOS[0],'gemini')
        self.assertEqual(r['mode'],'offline');self.assertTrue(r['warnings'])
        self.assertEqual(r['hypotheses'],baseline['hypotheses'])
        self.assertEqual(r['conclusion'],baseline['conclusion'])

    def test_tools_cannot_execute_unknown_functions(self):
        with self.assertRaises(ValueError):engine.execute_tools(SCENARIOS[0]['events'],[dict(name='run_shell',args=dict(query='bad'))])

    def test_model_receives_only_retrieved_records(self):
        captured=[];scenario=copy.deepcopy(SCENARIOS[0])
        scenario['events'] += [dict(id=f'noise{i}',time=f'16:{i:02d}:00',title='Routine',kind='log',text=f'Unique unrelated sample_{i}.') for i in range(40)]
        def model(payload):
            captured.append(copy.deepcopy(payload))
            if 'tools' in payload:return planned('DB_POOL_MAX')
            body=payload['contents'][-1]['parts'][0]['functionResponse']['response']
            return review_for(dict(events=body['records'],proposals=body['proposals']),'rejected')
        with patch('backend.engine.gemini',side_effect=model):r=engine.run_investigation(scenario,'gemini')
        self.assertEqual(len(captured),2);self.assertEqual(r['mode'],'gemini')
        self.assertLess(len(r['retrieved_ids']),len(scenario['events']));self.assertLessEqual(len(r['retrieved_ids']),30)
        bootstrap=json.loads(captured[0]['contents'][0]['parts'][0]['text'].split('Bootstrap records:\n')[1].split('\nRecord manifest')[0])
        self.assertLess(len(bootstrap),len(scenario['events']))
        self.assertTrue({e['id'] for e in bootstrap}<=set(r['retrieved_ids']))
        for e in scenario['events']:
            if e['id'] not in r['retrieved_ids']:self.assertNotIn(e['text'],json.dumps(captured[-1]))

if __name__=='__main__':unittest.main()
