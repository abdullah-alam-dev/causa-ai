"""Constraint/protocol tests. Mocked semantic judgments are NOT AI evaluations."""
import copy
import json
import os
import unittest
from unittest.mock import patch
from backend import engine
from protocol import proposal,plan,adjudication,content
from backend.semantics import support,integrity
from backend.simulation import simulate,validate_model


def dossier():
    events=[dict(id='a',time='10:00:00',text='Decoder uses two percent-decoding passes for redirect paths.'),
            dict(id='b',time='10:01:00',text='Decoder replay escapes the redirect path boundary with two passes.'),
            dict(id='c',time='10:02:00',text='Decoder control replay with one pass preserves the path boundary on identical inputs.')]
    def q(id):return dict(record=id,quote=next(e['text'] for e in events if e['id']==id))
    h=dict(root_event='a',title='Double decoding',mechanism='A second decoding pass changes path interpretation.',
           verdict='supported',claims=[dict(text=e['text'],citations=[e['id']]) for e in events],
           contradictions=[],assumptions=['The replay differs only in decoding passes.'],
           challenge='Identical replay inputs discriminate a payload-only explanation.',unresolved=False,
           evidence_review=[dict(**q(e['id']),stance='supports',reason='Source observation used in the comparison.') for e in events],
           alternatives=[dict(explanation='Payload alone produces the escape',status='ruled_out',evidence=[q('c')],reason='Identical input remains contained under one pass.')],
           relationships=[dict(cause='a',effect='b',reason='Second decoding permits a boundary escape.',
             evidence=[q('a'),q('b')],bindings=[dict(entity='Decoder',role=role,evidence=q(id)) for id,role in [('a','treatment component'),('b','affected component')]],
             test=dict(kind='controlled_intervention',treatment=q('a'),outcome=q('b'),control=q('c'),changed_variables=['decoding passes'],confounders=[],interpretation='One-pass replay is a discriminating control.'))])
    return events,h


def review(h):return dict(role='model',parts=[dict(text=json.dumps(dict(hypotheses=[h],conclusion=h['root_event'],uncertainty='Model interpretation of reported controls, not independent causal proof.')))])


class ArchitectureTests(unittest.TestCase):
    def test_complete_separate_adjudication_accepts_unfamiliar_mechanism(self):
        events,h=dossier();out,chosen,_=engine.apply_review(content(adjudication(events)),[proposal(events)],events)
        self.assertEqual(chosen,'p1');self.assertTrue(out[0]['verification']['admissible'])
        self.assertIn('Second model judgment',out[0]['verification']['semantic_authority'])
        self.assertIsNone(engine.apply_review(review(h),[],events)[1])

    def test_invalid_citations_chronology_confounders_and_unresolved_rival(self):
        for alteration in ('confounder','fabricated','wrong_endpoint','alternative'):
            events,_=dossier();d=adjudication(events);r=d['hypotheses'][0]
            if alteration=='confounder':r['confounders']=['simultaneous upstream repair']
            if alteration=='fabricated':r['evidence_ids']=['MISSING']
            if alteration=='wrong_endpoint':r['relationships'][0]['effect']='a'
            if alteration=='alternative':r['alternatives'][0]['status']='unresolved'
            try:out,chosen,_=engine.apply_review(content(d),[proposal(events)],events)
            except ValueError:continue
            self.assertNotEqual(out[0]['decision_level'],'supported',alteration)

    def test_synthesis_replaces_proposal_without_graph_or_fabricated_assumptions(self):
        events,_=dossier();p=proposal(events);p.update(id='wrong',root_event='c',mechanism='Unrelated original proposal')
        d=adjudication(events);h=d['hypotheses'][0];h['relationships']=[];h['assumptions']=[];h['alternatives']=[]
        out,chosen,_=engine.apply_review(content(d),[p],events)
        self.assertEqual(chosen,'p1');self.assertEqual(out[0]['root_event'],'a');self.assertEqual(out[0]['decision_level'],'supported')
        # A later control is evidence about the earlier fault, not its physical cause.
        h['relationships']=[dict(cause='c',effect='a',kind='recovery',evidence_ids=['c'],reason='Later control tests the mechanism.')]
        self.assertEqual(engine.apply_review(content(d),[p],events)[1],'p1')
        h['relationships'][0]['kind']='causal'
        self.assertIsNone(engine.apply_review(content(d),[p],events)[1])

    def test_contradictory_review_cannot_be_silently_omitted(self):
        events,_=dossier();d=adjudication(events);d['evidence_review'][2]['role']='non_observational'
        self.assertIsNone(engine.apply_review(content(d),[proposal(events)],events)[1])
        d['evidence_review'][2]['role']='observation'
        d['hypotheses'][0]['contradictions']=['c']
        self.assertIsNone(engine.apply_review(content(d),[proposal(events)],events)[1])

    def test_levels_preserve_nondefinitive_answers(self):
        events,_=dossier()
        for level in ('supported','probable','tentative','insufficient'):
            d=adjudication(events);d['hypotheses'][0]['level']=level
            hs,chosen,_=engine.apply_review(content(d),[],events)
            self.assertEqual(hs[0]['decision_level'],level)
            self.assertEqual(chosen,'p1' if level in ('supported','probable') else None)
        # Descriptive evidence roles do not substitute for hypothesis-specific objections.
        d=adjudication(events);d['evidence_review'][2]['role']='counterevidence'
        self.assertEqual(engine.apply_review(content(d),[],events)[1],'p1')
        d['hypotheses'][0]['contradictions']=['c']
        self.assertIsNone(engine.apply_review(content(d),[],events)[1])

    def test_reference_domains_do_not_restrict_free_semantic_fields(self):
        events,_=dossier();schema=engine.final_schema(events)
        h=schema['properties']['hypotheses']['items']['properties']
        self.assertEqual(h['root_event']['enum'],['a','b','c'])
        self.assertEqual(h['contradictions']['items']['enum'],['a','b','c'])
        self.assertNotIn('enum',h['title']);self.assertNotIn('enum',h['mechanism']);self.assertNotIn('enum',h['id'])
        self.assertNotIn('enum',engine.final_schema()['properties']['hypotheses']['items']['properties']['root_event'])

    def test_question_tense_entity_quantity_scope_preserved(self):
        for claim,source in [('Gateway discarded token.','Gateway discarded token?'),('Replica is disabled.','Replica was disabled.'),('Amber revoked Indigo.','Indigo revoked Amber.'),('Timer interval is 9 s.','Timer interval is 9 ms.'),('Counter a+b is 4.','Counter a-b is 4.')]:
            self.assertFalse(support(claim,source)[0],(claim,source))
        self.assertTrue(support('Timer interval is 9 s.','Timer interval is 9000 ms.')[0])
        self.assertFalse(support('Timer interval is 1e99999999999 s.','Timer interval is 1e99999999999 s.')[0])
        self.assertEqual(integrity([dict(text='Gateway discarded token?',citations=['q'])],[dict(id='q',text='Gateway discarded token?')])['supported'],0)

    def test_adaptive_query_survives_full_bootstrap(self):
        events=[dict(id=str(i),time=f'10:0{i}:00',text=f'Routine observation unique_{i}.') for i in range(5)]
        seed,_,_,_=engine.execute_tools(events,[dict(name='search_evidence',args=dict(query='Routine'))],bootstrap=True)
        target=next(e for e in events if e not in seed)
        evidence,_,responses,_=engine.execute_tools(events,[dict(name='search_evidence',args=dict(query=target['text'].split()[-1]))],seed=seed)
        self.assertIn(target,evidence);self.assertIn(target,responses[0]['functionResponse']['response']['records'])

    def test_disconnected_effect_and_downstream_intervention(self):
        model=dict(unit='%',nodes=[dict(id='failure',label='Failure',parents=[],rule='all'),dict(id='other',label='Independent',parents=[],rule='all')],simulation=dict(capacity=100,arrival_rate=100,effects=dict(other=dict(capacity_factor=.1))))
        validate_model(model)
        self.assertEqual(simulate(model)['value'],90)
        self.assertEqual(simulate(model,{'failure':False})['value'],90)
        self.assertEqual(simulate(model,{'other':False})['value'],0)

    def test_native_protocol_two_calls_and_atomic_failure(self):
        events,_=dossier();calls=[];first=plan(events);d=adjudication(events)
        def model(payload):
            calls.append(copy.deepcopy(payload));return first if len(calls)==1 else content(d)
        with patch.dict(os.environ,{'GEMINI_API_KEY':'test'}),patch('backend.engine.gemini',side_effect=model):
            r=engine.run_investigation({'events':events},'gemini')
        self.assertEqual(r['conclusion'],'p1');self.assertEqual(r['root_event'],'a');self.assertEqual(r['llm_calls'],2)
        self.assertEqual(calls[1]['contents'][1],first)
        self.assertEqual(calls[1]['contents'][2]['parts'][0]['functionResponse']['id'],'call-1')
        self.assertNotIn('tools',calls[1]);self.assertIn('responseSchema',calls[1]['generationConfig'])
        calls.clear();d['hypotheses'][-1]['relationships'][-1]['effect']=[]
        with patch.dict(os.environ,{'GEMINI_API_KEY':'test'}),patch('backend.engine.gemini',side_effect=model):
            failed=engine.run_investigation({'events':events},'gemini')
        baseline=engine.run_investigation({'events':events})
        self.assertEqual(failed['mode'],'offline');self.assertEqual(failed['hypotheses'],baseline['hypotheses'])
        self.assertIsNone(failed['conclusion']);self.assertEqual(failed['llm_calls'],2)

if __name__=='__main__':unittest.main()
