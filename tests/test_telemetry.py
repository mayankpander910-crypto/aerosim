import numpy as np
from app.services.telemetry_service import TelemetryService
from app.simulation.engine import SimulationEngine

def test_full_telemetry_contains_real_physics(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    for _ in range(20):engine.step_once()
    s=TelemetryService(engine).snapshot()
    required=["airspeed","ground_speed","angle_of_attack","sideslip","lift","drag","thrust","load_factor","dynamic_pressure","mach"]
    for key in required:assert key in s and np.isfinite(s[key])
    assert s["position"]["altitude"]==-s["position"]["down"]
    assert len(s["quaternion"])==4

def test_compact_telemetry(aircraft):
    engine=SimulationEngine();engine.configure(aircraft)
    s=TelemetryService(engine).compact()
    assert s["aircraft_name"]==aircraft["name"]
    assert "attitude" in s and "controls" in s
    assert "forces_body" not in s