"""Protocol fixtures only. Mocked judgments are never intelligence evidence."""
import json

def proposal(events):
 e=events[0]
 return dict(id='p1',root_event=e['id'],title='Unfamiliar proposed mechanism',mechanism='A model-originated explanation, not a deterministic candidate.',evidence_ids=[x['id'] for x in events])

def plan(events,query='Decoder'):
 return dict(role='model',parts=[dict(thoughtSignature='opaque-preserved',functionCall=dict(id='call-1',name='investigate_incident',args=dict(searches=[dict(query=query)],proposals=[proposal(events)])))])

def adjudication(events,proposals=None,verdict='supported'):
 proposals=proposals or [proposal(events)];rs=[]
 for p in proposals:
  root=p['root_event'];later=[e for e in events if e['id']!=root and e['time']>next(e['time'] for e in events if e['id']==root)]
  rs.append(dict(**p,level={'rejected':'insufficient','contested':'tentative'}.get(verdict,verdict),reason='Separate reviewer judgment.',causal_test='Reported matched replay compares the mechanism with its removal.',confounders=[],contradictions=[],assumptions=['Replay observations are reliable.'],relationships=[dict(cause=root,effect=e['id'],kind='causal',evidence_ids=[root,e['id']],reason='Reviewer-inferred relationship.') for e in later[:12]],alternatives=[dict(explanation='Independent input fault',status='ruled_out',evidence_ids=[events[-1]['id']],reason='Matched inputs isolate the changed operation.')]))
 return dict(incident_outcome=dict(record=events[min(1,len(events)-1)]['id'],description='Reported failing operation'),hypotheses=rs,evidence_review=[dict(record=e['id'],role='observation',reason='Reported observation.') for e in events],conclusion=proposals[0]['id'] if verdict=='supported' else '',uncertainty='Model assessment, not independent proof.')

def content(data):return dict(role='model',parts=[dict(text=json.dumps(data))])
