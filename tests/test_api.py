import time
import copy

def test_health(client):
    r=client.get('/api/health')
    assert r.status_code==200 and r.json()['status']=='ok'

def test_aircraft_library_has_five_profiles(client):
    r=client.get('/api/aircraft')
    assert r.status_code==200 and len(r.json())>=5

def test_flight_envelope(client):
    aircraft=client.get('/api/aircraft').json()[0]
    r=client.get(f"/api/aircraft/{aircraft['id']}/envelope")
    assert r.status_code==200
    data=r.json()
    assert len(data['curve'])>=10
    assert data['curve'][0]['stall_speed']>0
    assert data['max_operating_speed']>data['curve'][0]['stall_speed']


def test_aircraft_create_persist_update_delete(client):
    source=client.get('/api/aircraft').json()[0]
    data={k:v for k,v in source.items() if k not in ('id','is_default','created_at','updated_at')}
    data['name']='Pytest Custom Airframe'
    r=client.post('/api/aircraft',json=data)
    assert r.status_code==201, r.text
    item=r.json();assert client.get(f"/api/aircraft/{item['id']}").json()['name']==data['name']
    item['mass']=item['mass']+10
    assert client.put(f"/api/aircraft/{item['id']}",json=item).status_code==200
    assert client.get(f"/api/aircraft/{item['id']}").json()['mass']==data['mass']+10
    assert client.delete(f"/api/aircraft/{item['id']}").status_code==200
    assert client.get(f"/api/aircraft/{item['id']}").status_code==404

def test_invalid_aircraft_rejected(client):
    source=client.get('/api/aircraft').json()[0]
    source['mass']=-2
    assert client.post('/api/aircraft',json=source).status_code==422

def test_simulation_controls_environment_and_reset(client):
    aircraft=client.get('/api/aircraft').json()[0]
    payload={'aircraft_id':aircraft['id'],'environment':{'wind_speed':5},'settings':{'time_step':.01,'speed':1,'integrator':'rk4'}}
    r=client.post('/api/simulation/start',json=payload)
    assert r.status_code==200,r.text
    assert r.json()['running']
    assert client.post('/api/simulation/controls',json={'throttle':.8,'elevator':-.2,'aileron':.3,'rudder':0,'flaps':.2,'gear':False,'brakes':0}).status_code==200
    state=client.get('/api/simulation/state').json();assert state['controls']['throttle']==.8
    assert client.put('/api/simulation/environment',json={'wind_speed':10,'wind_direction':90}).json()['environment']['wind_speed']==10
    assert client.post('/api/simulation/pause').json()['running'] is False
    assert client.post('/api/simulation/resume').json()['running'] is True
    assert client.post('/api/simulation/reset').json()['time']==0

def test_recording_replay_export_and_report(client):
    aircraft=client.get('/api/aircraft').json()[0]
    client.post('/api/simulation/start',json={'aircraft_id':aircraft['id']})
    assert client.post('/api/recordings/start',json={'name':'Pytest Flight','sample_interval':.05}).status_code==200
    time.sleep(.22)
    r=client.post('/api/recordings/stop')
    assert r.status_code==200,r.text
    rec=r.json();assert rec['sample_count']>=2
    detail=client.get(f"/api/recordings/{rec['id']}").json()
    assert len(detail['frames'])==rec['sample_count']
    replay=client.post(f"/api/simulation/replay/{rec['id']}",json={'speed':1,'position':0,'playing':True})
    assert replay.status_code==200 and replay.json()['frames']
    csv=client.get(f"/api/recordings/{rec['id']}/csv")
    assert csv.status_code==200 and 'airspeed' in csv.text
    assert client.get(f"/api/recordings/{rec['id']}/json").status_code==200
    pdf=client.get(f"/api/reports/{rec['id']}")
    assert pdf.status_code==200 and pdf.content.startswith(b'%PDF')
    assert client.delete(f"/api/recordings/{rec['id']}").status_code==200

def test_experiment_runs_and_persists(client):
    aircraft=client.get('/api/aircraft').json()[0]
    payload={'name':'Pytest wing experiment','kind':'wing_area','aircraft_id':aircraft['id'],
             'parameter':'wing_area','value_a':aircraft['wing_area'],'value_b':aircraft['wing_area']*1.2,
             'duration':1,'environment':{},'controls':{'throttle':.65},'save':True}
    r=client.post('/api/experiments/run',json=payload)
    assert r.status_code==201,r.text
    result=r.json()['result']
    assert len(result['a']['samples'])>2
    assert result['b']['summary']['initial_lift']>result['a']['summary']['initial_lift']
    assert client.get(f"/api/experiments/{r.json()['id']}").status_code==200

def test_settings_persist(client):
    r=client.put('/api/settings',json={'units':'si','control_sensitivity':1.2})
    assert r.status_code==200 and r.json()['units']=='si'
    assert client.get('/api/settings').json()['control_sensitivity']==1.2

def test_websocket_state_and_controls(client):
    aircraft=client.get('/api/aircraft').json()[0]
    client.post('/api/simulation/start',json={'aircraft_id':aircraft['id']})
    with client.websocket_connect('/ws/flight') as ws:
        message=ws.receive_json()
        assert message['type']=='state' and message['data']['started']
        ws.send_json({'type':'controls','data':{'throttle':.7}})
        ws.send_json({'type':'ping','time':123})
        for _ in range(5):
            msg=ws.receive_json()
            if msg['type']=='pong':break
        assert msg['type']=='pong'