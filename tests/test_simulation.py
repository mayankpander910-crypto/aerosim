import time
import numpy as np
import pytest
from app.simulation.engine import SimulationEngine
from app.simulation.worker import SimulationWorker

def test_initialization_uses_trim_state(aircraft):
    engine=SimulationEngine();s=engine.configure(aircraft)
    assert s["started"] and s["running"]
    assert s["airspeed"]==pytest.approx(aircraft["initial_airspeed"])
    assert s["position"]["altitude"]==pytest.approx(aircraft["initial_altitude"])
    assert abs(s["vertical_speed"])<.5

def test_fixed_step_advances_simulation_time(aircraft):
    engine=SimulationEngine();engine.configure(aircraft,settings={"time_step":.01})
    for _ in range(100):engine.step_once()
    assert engine.state.time==pytest.approx(1.0)

def test_controls_change_trajectory(aircraft):
    a=SimulationEngine();b=SimulationEngine();a.configure(aircraft);b.configure(aircraft)
    b.set_controls({"aileron":.6})
    for _ in range(150):a.step_once();b.step_once()
    assert a.snapshot()["attitude"]["roll"]!=b.snapshot()["attitude"]["roll"]

def test_pause_resume_reset(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    engine.pause();assert not engine.running
    engine.resume();assert engine.running
    for _ in range(20):engine.step_once()
    engine.reset();assert engine.state.time==0
    assert engine.snapshot()["position"]["altitude"]==pytest.approx(aircraft["initial_altitude"])

def test_wind_changes_ground_speed_not_initial_airspeed(aircraft):
    calm=SimulationEngine();windy=SimulationEngine()
    calm.configure(aircraft,{"wind_speed":0,"wind_direction":0})
    windy.configure(aircraft,{"wind_speed":10,"wind_direction":0})
    a,b=calm.snapshot(),windy.snapshot()
    assert a["airspeed"]==pytest.approx(b["airspeed"])
    assert b["ground_speed"]<a["ground_speed"]

def test_worker_uses_dedicated_thread(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    worker=SimulationWorker(engine);worker.start()
    time.sleep(.25);worker.stop()
    assert worker.status()["alive"] is False
    assert engine.state.time>0