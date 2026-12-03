import pytest
from app.physics.engine import EngineModel

def test_zero_throttle_has_zero_thrust(aircraft):
    e=EngineModel(aircraft).calculate(0,1.225,50)
    assert e["thrust"]==0
    assert e["state"]=="IDLE"
    assert e["fuel_flow"]>0

def test_thrust_increases_with_throttle(aircraft):
    model=EngineModel(aircraft)
    low=model.calculate(.3,1.225,50)["thrust"]
    high=model.calculate(.9,1.225,50)["thrust"]
    assert high>low>0

def test_density_lapse_reduces_thrust(aircraft):
    model=EngineModel(aircraft)
    assert model.calculate(1,.8,50)["thrust"]<model.calculate(1,1.225,50)["thrust"]

def test_twin_engine_per_engine_thrust(aircraft):
    twin={**aircraft,"engine_count":2,"max_thrust":4000}
    e=EngineModel(twin).calculate(1,1.225,50)
    assert e["thrust_per_engine"]==pytest.approx(e["thrust"]/2)

def test_jet_model_and_temperature(aircraft):
    jet={**aircraft,"engine_type":"jet","max_thrust":20000,"engine_temp_max":900}
    model=EngineModel(jet)
    e=model.calculate(1,1.225,120,dt=1,temperature_c=15,previous_temp=100)
    assert e["type"]=="jet" and e["thrust"]>0
    assert 100<e["temperature_c"]<900

def test_fuel_flow_increases_with_throttle(aircraft):
    model=EngineModel(aircraft)
    assert model.calculate(.9,1.225,50)["fuel_flow"]>model.calculate(.2,1.225,50)["fuel_flow"]