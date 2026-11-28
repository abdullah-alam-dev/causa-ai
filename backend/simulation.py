"""Explicit assumption-based counterfactual model, independent of diagnosis."""
import math
import re

def finite(value):
    try:return type(value) in (int,float) and math.isfinite(value)
    except (OverflowError,TypeError):return False

def validate_model(model):
    if not isinstance(model,dict) or set(model)-{'nodes','simulation','unit'} or model.get('unit') not in ('%','s'):raise ValueError('Model requires nodes, simulation, unit (% or s)')
    nodes=model.get('nodes');p=model.get('simulation')
    if not isinstance(nodes,list) or not 1<=len(nodes)<=50 or not isinstance(p,dict):raise ValueError('Supply 1–50 nodes and simulation parameters')
    ids=[]
    for n in nodes:
        if not isinstance(n,dict) or set(n)-{'id','label','event','parents','rule'}:raise ValueError('Invalid node fields')
        if not isinstance(n.get('id'),str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,40}',n['id']):raise ValueError('Invalid node id')
        if not isinstance(n.get('label'),str) or not 1<=len(n['label'])<=120 or not isinstance(n.get('event',''),str):raise ValueError('Invalid node label/event')
        if n.get('rule') not in ('all','any') or not isinstance(n.get('parents'),list) or any(not isinstance(id,str) for id in n['parents']):raise ValueError('Invalid dependency rule')
        ids.append(n['id'])
    if len(ids)!=len(set(ids)) or 'failure' not in ids or any(id not in ids for n in nodes for id in n['parents']):raise ValueError('Nodes must be unique, include failure and reference known parents')
    if set(p)-{'arrival_rate','capacity','service_seconds','effects','incident_threshold'}:raise ValueError('Unknown simulation parameters')
    for k in ('arrival_rate','capacity'):
        if type(p.get(k)) not in (float,int) or not finite(p[k]) or not 0<p[k]<=1e6:raise ValueError('Positive finite arrival_rate/capacity required')
    for k in ('service_seconds','incident_threshold'):
        if k in p and (type(p[k]) not in (float,int) or not finite(p[k]) or p[k]<=0):raise ValueError('Invalid service time/threshold')
    if model['unit']=='s' and 'service_seconds' not in p:raise ValueError('Latency model requires service_seconds')
    effects=p.get('effects',{})
    if not isinstance(effects,dict) or set(effects)-set(ids):raise ValueError('Unknown effect node')
    for effect in effects.values():
        if not isinstance(effect,dict) or set(effect)-{'load_factor','capacity_factor'} or any(type(v) not in (float,int) or not finite(v) or not 0<v<=1e6 for v in effect.values()):raise ValueError('Effects must be positive finite multipliers')
    simulate(model)
    return model

def simulate(s,interventions=None):
    """Boolean SCM plus finite-capacity overload / queue equations."""
    interventions=interventions or {}; nodes=s.get('nodes',[]); ids={n['id'] for n in nodes}
    if not nodes: return dict(states={},interventions={},outcome='No causal model supplied',value=None,baseline=None,unit=s.get('unit','%'),prevented=False,inactive=[],limitation='Supply an explicit simulation model; no graph is inferred as proven from logs.')
    if set(interventions)-ids or any(type(v)is not bool for v in interventions.values()): raise ValueError('Unknown node or non-boolean intervention')
    states={}; pending=list(nodes)
    while pending:
        ready=[n for n in pending if all(p in states for p in n['parents'])]
        if not ready: raise ValueError('Causal model has a cycle or unknown parent')
        for n in ready:
            states[n['id']]=interventions[n['id']] if n['id'] in interventions else True if not n['parents'] else (all if n.get('rule')=='all' else any)(states[p] for p in n['parents'])
            pending.remove(n)
    params=s.get('simulation')
    if not params: raise ValueError('Explicit simulation parameters are required')
    if any(not isinstance(params.get(k),(int,float)) or not finite(params[k]) or params[k]<=0 for k in ('capacity','arrival_rate')):raise ValueError('Load and capacity must be positive finite numbers')
    def metric(values):
        capacity=params['capacity']; load=params['arrival_rate']
        for node,effect in params.get('effects',{}).items():
            # Local structural equation: an intervention on a downstream node
            # must not erase upstream or disconnected resource degradation.
            if values.get(node):
                capacity*=effect.get('capacity_factor',1);load*=effect.get('load_factor',1)
        if not finite(capacity) or not finite(load) or capacity<=0 or load<=0:
            raise ValueError('Simulation arithmetic exceeds finite positive range')
        loss=max(0,1-capacity/max(load,1e-9))
        value=params['service_seconds']/max(.02,1-min(.98,load/max(capacity,1e-9))) if s.get('unit')=='s' else 100*loss
        if not finite(value) or not finite(load/max(capacity,1e-9)):
            raise ValueError('Simulation output exceeds finite range')
        return round(value,3),dict(arrival_rate=round(load,3),effective_capacity=round(capacity,3),utilization=round(load/max(capacity,1e-9),3),overload_fraction=round(loss,4))
    value,computed=metric(states); baseline,_=metric({n['id']:True for n in nodes})
    threshold=params.get('incident_threshold',2.0 if s.get('unit')=='s' else 1.0)
    if not isinstance(threshold,(int,float)) or not finite(threshold) or threshold<=0:raise ValueError('Incident threshold must be positive and finite')
    persists=value>=threshold
    return dict(states=states,interventions=interventions,outcome='Incident persists' if persists else 'Incident prevented',value=value,baseline=baseline,unit=s.get('unit','%'),prevented=not persists,structural_path_active=bool(states.get('failure')),inactive=[k for k,v in states.items() if not v],parameters=dict(params,incident_threshold=threshold),computed=dict(computed,threshold=threshold),limitation='Explicit assumptions: Each active node applies its own load/capacity effects; overload or queue latency is then compared with an explicit incident threshold. Background overload can persist after a causal path is removed. This is conditional simulation, not real-world causal proof.')
