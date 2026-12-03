import numpy as np
from app.physics.aerodynamics import estimate_stall_speed
from app.physics.atmosphere import isa_conditions

def envelope_curve(aircraft, altitudes=None, load_factor=1.0):
    if altitudes is None:
        altitudes = np.linspace(0, 6000, 25)
    result = []
    for altitude in altitudes:
        atm = isa_conditions(altitude)
        vs = estimate_stall_speed(atm["density"], aircraft, load_factor)
        result.append({"altitude": float(altitude), "stall_speed": vs,
                       "stall_speed_load_factor": vs*np.sqrt(load_factor),
                       "density": atm["density"]})
    v_design = aircraft.get("max_operating_speed", aircraft["initial_airspeed"]*1.8)
    return {"curve": result, "max_operating_speed": v_design,
            "max_load_factor": aircraft.get("max_load_factor", 3.8),
            "min_load_factor": aircraft.get("min_load_factor", -1.52),
            "assumptions": "Stall speed uses CLmax in quasi-steady level flight; structural, propulsion, compressibility and high-altitude limits are simplified."}