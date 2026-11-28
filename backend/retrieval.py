"""Unsupervised evidence selection. Similarity ranks records, never validates claims."""
import math
import re
from collections import Counter
from .semantics import NEGATED, context

def tokens(text): return re.findall(r'[\w-]+',text.lower())

def retrieve(events,query,limit=12):
    docs=[Counter(tokens(e['text']+' '+e.get('title',''))) for e in events]
    q=Counter(tokens(query)); vocabulary=set(q).union(*(set(d) for d in docs))
    idf={t:math.log((1+len(docs))/(1+sum(t in d for d in docs)))+1 for t in vocabulary}
    def vector(d):return {t:(1+math.log(n))*idf[t] for t,n in d.items()}
    qv=vector(q); qnorm=math.sqrt(sum(v*v for v in qv.values())) or 1; hits=[]
    for e,d in zip(events,docs):
        v=vector(d); norm=math.sqrt(sum(x*x for x in v.values())) or 1
        score=sum(x*v.get(t,0) for t,x in qv.items())/norm/qnorm
        if score>0:hits.append(dict(event_id=e['id'],score=round(score,6),text=e['text']))
    return sorted(hits,key=lambda h:(-h['score'],h['event_id']))[:limit]

def select(events,ranked,budget,clock,pinned=None,scan=False):
    """Reserve safety/temporal coverage, then round-robin queries and diversify."""
    lookup={e['id']:e for e in events}; selected={}; reasons={}
    def add(id,reason):
        if id in lookup and len(selected)<budget and id not in selected:
            selected[id]=lookup[id];reasons[id]=reason
    # New query results take precedence over history. At most four requests;
    # reserve one leading hit per request before context/diversity selection.
    for hits in ranked:
        for hit in hits:
            if hit.get('requested'):add(hit['event_id'],'explicit record request')
    for rank in range(2):
        for hits in ranked:
            if len(hits)>rank:add(hits[rank]['event_id'],'direct query result')
    eligible={h['event_id'] for hits in ranked for h in hits}
    if not eligible:return [],dict(reasons={},omitted=len(events),safety_omitted=[])
    # A bounded coverage scan is independent of query wording. It makes rare,
    # paraphrased counterevidence eligible without pretending to understand it.
    if scan:eligible.update(e['id'] for e in events)
    chronology=sorted([e for e in events if e['id'] in eligible],key=lambda e:(clock(e['time']),e['id']))
    safety=[e for e in chronology if NEGATED.search(e['text']) or context(e)!='observed']
    for e in safety[:max(1,budget//3)]:add(e['id'],'contradiction/context reservation')
    for e in pinned or []:add(e['id'],'previously retrieved context')
    for e in (chronology[0],chronology[-1]):add(e['id'],'temporal endpoint')
    for i in range(max((len(x) for x in ranked),default=0)):
        if len(selected)>=max(3,budget*2//3):break
        for hits in ranked:
            if i<len(hits):add(hits[i]['event_id'],'query relevance (round robin)')
    scores={id:max((h['score'] for hits in ranked for h in hits if h['event_id']==id),default=0) for id in eligible}
    while len(selected)<min(budget,len(eligible)):
        def utility(id):
            words=set(tokens(lookup[id]['text']))
            redundant=max((len(words&set(tokens(e['text'])))/max(1,len(words|set(tokens(e['text'])))) for e in selected.values()),default=0)
            return scores[id]-.45*redundant
        candidates=sorted(eligible-set(selected))
        add(max(candidates,key=utility),'relevance/diversity tradeoff')
    return sorted(selected.values(),key=lambda e:(clock(e['time']),e['id'])),dict(reasons=reasons,omitted=len(events)-len(selected),safety_omitted=[e['id'] for e in events if e['id'] not in selected and (NEGATED.search(e['text']) or context(e)!='observed')])
