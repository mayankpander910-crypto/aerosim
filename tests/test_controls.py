import pytest
from app.simulation.controller import FlightController
from app.simulation.engine import SimulationEngine
from app.schemas.simulation import Controls, Environment

def test_control_limits():
    with pytest.raises(ValueError):
        Controls(throttle=1.2)
    with pytest.raises(ValueError):
        Controls(elevator=-2)
    with pytest.raises(ValueError):
        FlightController.validate({"aileron":2})

def test_control_processing(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    engine.set_controls({"throttle":.8,"aileron":.4,"elevator":-.2,"gear":True})
    s=engine.snapshot()
    assert s["controls"]["throttle"]==.8
    assert s["controls"]["aileron"]==.4
    assert s["controls"]["gear"] is True

def test_control_smoothing_limits_rate(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    engine.set_controls({"elevator":1})
    for _ in range(10):engine.step_once()
    actual=engine.snapshot()["actual_controls"]["elevator"]
    assert 0<actual<1

def test_center_controls(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    engine.set_controls({"elevator":.5,"aileron":-.4,"rudder":.3})
    engine.center_controls()
    c=engine.snapshot()["controls"]
    assert c["elevator"]==c["aileron"]==c["rudder"]==0

def test_environment_validation():
    with pytest.raises(ValueError):Environment(wind_speed=-1)
    with pytest.raises(ValueError):Environment(density_kg_m3=3)
    assert Environment(wind_speed=10).wind_speed==10