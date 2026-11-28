import json
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, StrictBool, Field, field_validator
from .scenarios import SCENARIOS, get_scenario, public_scenario
from .engine import investigate, simulate, retrieve, evaluate, timestamp
from .simulation import validate_model

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / '.env')
app = FastAPI(title='CausaAI',version='1.0.0')

class Investigation(BaseModel):
    mode: Literal['offline','gemini'] = 'offline'


class Intervention(BaseModel):
    model_config = ConfigDict(extra='forbid')
    interventions: dict[str,StrictBool] = {}
    arrival_rate: float | None = Field(default=None,gt=0,le=1000000)
    capacity: float | None = Field(default=None,gt=0,le=1000000)

class Record(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1,max_length=40,pattern=r'^[a-zA-Z0-9_-]+$')
    time: str
    title: str = Field(default='',max_length=160)
    kind: Literal['change','log','metric','alert'] = 'log'
    text: str = Field(min_length=1,max_length=4000)
    context: Literal['observed','example','untrusted','hypothetical'] = 'observed'

    @field_validator('time')
    @classmethod
    def valid_time(cls,v):
        timestamp(v)
        return v

class CustomIncident(BaseModel):
    model_config = ConfigDict(extra='forbid')
    events: list[Record] = Field(min_length=2,max_length=200)
    mode: Literal['offline','gemini'] = 'offline'
    model: dict | None = None

    @field_validator('model')
    @classmethod
    def valid_model(cls,v):
        return validate_model(v) if v is not None else None

    @field_validator('events')
    @classmethod
    def unique_ids(cls,v):
        if len({e.id for e in v})!=len(v): raise ValueError('Record IDs must be unique')
        if len({'T' in e.time for e in v})>1: raise ValueError('Do not mix time-only and ISO timestamps')
        return v

def scenario(id):
    s = get_scenario(id)
    if not s:
        raise HTTPException(404,'Incident not found')
    return s

@app.get('/api/health')
def health():
    import os
    return dict(status='ok',gemini_configured=bool(os.getenv('GEMINI_API_KEY')),model=os.getenv('GEMINI_MODEL','gemini-3.5-flash-lite'))

@app.get('/api/incidents')
def incidents():
    return [public_scenario(s) for s in SCENARIOS]

@app.post('/api/incidents/{id}/investigate')
def investigation(id: str, body: Investigation):
    s = scenario(id)
    def stream():
        for item in investigate(s,body.mode):
            yield json.dumps(item)+'\n'
    return StreamingResponse(stream(),media_type='application/x-ndjson',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

@app.post('/api/incidents/{id}/simulate')
def simulation(id: str,body: Intervention):
    try:
        s=dict(scenario(id)); s['simulation']=dict(s['simulation'])
        for key in ('arrival_rate','capacity'):
            if getattr(body,key) is not None: s['simulation'][key]=getattr(body,key)
        return simulate(s,body.interventions)
    except ValueError as exc:
        raise HTTPException(422,str(exc))

@app.get('/api/incidents/{id}/evidence')
def evidence(id: str,q: str=''):
    return retrieve(scenario(id)['events'],q[:500],7)

@app.get('/api/evaluation')
def evaluation():
    return evaluate()

@app.post('/api/investigate')
def custom_investigation(body: CustomIncident):
    s=dict(id='custom',events=[e.model_dump() for e in body.events])
    return StreamingResponse((json.dumps(item)+'\n' for item in investigate(s,body.mode)),media_type='application/x-ndjson',headers={'Cache-Control':'no-cache'})

@app.post('/api/evidence')
def custom_evidence(body: CustomIncident,q: str=''):
    return retrieve([e.model_dump() for e in body.events],q[:500],12)

@app.post('/api/validate')
def validate_incident(body: CustomIncident):
    return dict(events=[e.model_dump() for e in body.events],model=body.model,simulated_baseline=simulate(body.model) if body.model else None)

class CustomSimulation(BaseModel):
    model_config=ConfigDict(extra='forbid')
    model: dict
    interventions: dict[str,StrictBool] = {}
    arrival_rate: float | None = Field(default=None,gt=0,le=1000000)
    capacity: float | None = Field(default=None,gt=0,le=1000000)

@app.post('/api/simulate')
def custom_simulation(body: CustomSimulation):
    try:
        import copy
        model=copy.deepcopy(body.model)
        validate_model(model)
        for k in ('arrival_rate','capacity'):
            if getattr(body,k) is not None:model.setdefault('simulation',{})[k]=getattr(body,k)
        validate_model(model)
        return simulate(model,body.interventions)
    except ValueError as exc:raise HTTPException(422,str(exc))

DIST = ROOT/'frontend'/'dist'
if DIST.exists():
    app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')

@app.get('/')
def index():
    if not (DIST/'index.html').exists():
        raise HTTPException(503,'Build frontend first: cd frontend && npm run build')
    return FileResponse(DIST/'index.html')
