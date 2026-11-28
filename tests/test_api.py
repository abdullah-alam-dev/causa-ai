"""Real HTTP smoke tests; stdlib client, isolated ephemeral FastAPI server."""
import json
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path


class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        cls.base=f'http://127.0.0.1:{port}'
        cls.process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port',str(port),'--log-level','error'],cwd=Path(__file__).resolve().parent.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                urllib.request.urlopen(cls.base+'/api/health',timeout=.2).close()
                return
            except (OSError,urllib.error.URLError):
                time.sleep(.1)
        cls.process.terminate()
        raise RuntimeError('API failed to start')

    @classmethod
    def tearDownClass(cls):
        cls.process.terminate()
        cls.process.wait(timeout=5)

    def request(self,path,body=None):
        req=urllib.request.Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=10) as response:
            return response.read().decode()

    def test_stream_and_evaluation(self):
        events=[json.loads(line) for line in self.request('/api/incidents/checkout/investigate',{'mode':'offline'}).splitlines()]
        self.assertEqual(len(events),7)
        self.assertIsNone(events[-1]['data']['conclusion'])
        self.assertEqual(events[-1]['data']['tentative_lead'],'E1')
        self.assertEqual(len(json.loads(self.request('/api/evaluation'))['rows']),12)

    def test_simulation_input_validation(self):
        self.assertTrue(json.loads(self.request('/api/incidents/cache/simulate',{'interventions':{'coalescing':False}}))['prevented'])
        for body in ({'interventions':{'missing':False}},{'interventions':{'pool':'false'}}):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.request('/api/incidents/checkout/simulate',body)
            self.assertEqual(error.exception.code,422)
            error.exception.close()


    def test_malformed_simulation_override_returns_422(self):
        for params in ([],None,'invalid',12):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.request('/api/simulate',{'model':{'simulation':params},'arrival_rate':10})
            self.assertEqual(error.exception.code,422);error.exception.close()

    def test_arithmetic_overflow_returns_422(self):
        model=dict(unit='s',nodes=[dict(id='failure',label='Failure',parents=[],rule='all')],simulation=dict(capacity=100,arrival_rate=100,service_seconds=1e308))
        for key,value in [('service_seconds',1e308),('capacity',10**400)]:
            model['simulation'][key]=value
            with self.assertRaises(urllib.error.HTTPError) as error:self.request('/api/simulate',dict(model=model))
            self.assertEqual(error.exception.code,422);error.exception.close()

    def test_source_and_not_found(self):
        incidents=json.loads(self.request('/api/incidents'))
        self.assertEqual(len(incidents),3)
        self.assertNotIn('truth',incidents[0])
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request('/api/incidents/missing/evidence')
        self.assertEqual(error.exception.code,404)
        error.exception.close()

    def test_production_frontend(self):
        self.assertIn('CausaAI', self.request('/'))

    def test_custom_records_and_strict_validation(self):
        from backend.evaluation import DEVELOPMENT_CASES
        records=DEVELOPMENT_CASES[0]['events']
        r=[json.loads(line) for line in self.request('/api/investigate',{'events':records}).splitlines()][-1]['data']
        self.assertIsNone(r['conclusion']);self.assertEqual(r['tentative_lead'],'D1')
        for body in ({'events':[records[0],records[0]]},{'events':[dict(records[0],time='99:99:99'),records[1]]},{'events':records,'expected':'D1'}):
            with self.assertRaises(urllib.error.HTTPError) as error:self.request('/api/investigate',body)
            self.assertEqual(error.exception.code,422);error.exception.close()

    def test_editable_simulation_parameters(self):
        a=json.loads(self.request('/api/incidents/checkout/simulate',{'interventions':{}}))
        b=json.loads(self.request('/api/incidents/checkout/simulate',{'interventions':{},'arrival_rate':32}))
        self.assertNotEqual(a['value'],b['value'])

    def test_custom_model_validation_and_simulation(self):
        from backend.scenarios import SCENARIOS
        model={k:SCENARIOS[0][k] for k in ('nodes','simulation','unit')}
        verified=json.loads(self.request('/api/validate',{'events':SCENARIOS[0]['events'],'model':model}))
        self.assertEqual(verified['model'],model)
        r=json.loads(self.request('/api/simulate',{'model':model,'interventions':{'pool':False},'arrival_rate':1000}))
        self.assertFalse(r['prevented']);self.assertEqual(r['value'],92)
        for kind in ('constructor','__proto__'):
            bad=[dict(SCENARIOS[0]['events'][0],kind=kind),SCENARIOS[0]['events'][1]]
            with self.assertRaises(urllib.error.HTTPError) as error:self.request('/api/validate',{'events':bad})
            self.assertEqual(error.exception.code,422);error.exception.close()
        import copy
        cyclic=copy.deepcopy(model);cyclic['nodes'][0]['parents']=['failure']
        with self.assertRaises(urllib.error.HTTPError) as error:self.request('/api/simulate',{'model':cyclic})
        self.assertEqual(error.exception.code,422);error.exception.close()


if __name__=='__main__':
    unittest.main()
