import json
from pathlib import Path
from app.config import AIRCRAFT_DIR
from app.database.connection import Base, engine, SessionLocal
from app.database.repository import Repository

BASE = {
    "description": "Synthetic educational configuration; not a replica of a certified aircraft.",
    "cg_percent_mac": 25.0, "CL0": 0.20, "CL_alpha": 5.25, "CL_max": 1.45,
    "alpha_stall_deg": 16.0, "CD0": 0.027, "oswald_efficiency": 0.78,
    "induced_drag_k": None, "CY_beta": -0.55, "Cl_beta": -0.08, "Cn_beta": 0.09,
    "Cl_p": -0.45, "Cn_r": -0.12, "Cm_q": -12.0, "Cm0": 0.02,
    "Cm_alpha": -0.85, "Cm_elevator": -1.25, "Cl_aileron": 0.16,
    "Cn_aileron": -0.018, "Cn_rudder": -0.085, "Cl_rudder": 0.012,
    "Cm_flaps": -0.06, "dCL_flaps": 0.42, "dCD_flaps": 0.035,
    "dCD_gear": 0.022, "elevator_limit_deg": 25, "aileron_limit_deg": 22,
    "rudder_limit_deg": 25, "engine_type": "propeller", "engine_count": 1,
    "fuel_capacity": 100, "fuel_flow_max": 0.012, "engine_temp_max": 240,
    "max_load_factor": 3.8, "min_load_factor": -1.52,
}

SPECS = [
    ("Light Trainer", "Light Sport / Trainer", 750, 12.5, 10.5, 1.25, 1550, 48, 250, 100, 0.011, 1.75, 3.8),
    ("Single-Engine Propeller Aircraft", "General Aviation", 1150, 16.2, 11.0, 1.50, 2350, 62, 350, 180, 0.018, 1.70, 3.8),
    ("Twin-Engine Propeller Aircraft", "Commuter / Twin", 2500, 24.0, 14.5, 1.72, 5400, 78, 500, 420, 0.040, 1.62, 3.8),
    ("Business Jet", "Business Jet", 7000, 30.0, 16.2, 2.05, 28500, 125, 850, 2400, 0.19, 1.50, 3.2),
    ("Generic Commercial Jet", "Commercial Jet", 45000, 125.0, 36.0, 4.15, 240000, 145, 1200, 16000, 1.25, 1.42, 2.5),
]

def default_aircraft():
    result = []
    for name, cat, mass, area, span, chord, thrust, speed, alt, fuel, ff, vmo_factor, load in SPECS:
        p = dict(BASE)
        length = span*0.76
        p.update({
            "name": name, "category": cat, "mass": mass, "max_takeoff_mass": mass*1.08,
            "wing_area": area, "wingspan": span, "mean_chord": chord,
            "max_thrust": thrust, "initial_airspeed": speed, "initial_altitude": alt,
            "fuel_capacity": fuel, "fuel_flow_max": ff,
            "max_operating_speed": speed*vmo_factor,
            "inertia": {"ixx": round(mass*span**2/24, 1), "iyy": round(mass*length**2/24, 1),
                        "izz": round(mass*(span**2+length**2)/24, 1), "ixz": 0.0},
            "max_load_factor": load, "min_load_factor": -load*0.4,
        })
        if cat in ("Business Jet", "Commercial Jet"):
            p.update({"engine_type": "jet", "engine_count": 2, "engine_temp_max": 920,
                      "CD0": 0.022 if cat == "Business Jet" else 0.020,
                      "dCD_gear": 0.018, "CL_max": 1.65, "dCL_flaps": 0.55,
                      "oswald_efficiency": 0.82, "initial_altitude": alt})
        elif cat == "Commuter / Twin":
            p.update({"engine_count": 2, "CL_max": 1.55, "dCL_flaps": 0.5})
        result.append(p)
    return result

def init_database(force_seed=False):
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        repo = Repository(db)
        if force_seed or not repo.list_aircraft():
            for config in default_aircraft():
                if not repo.get_aircraft_by_name(config["name"]):
                    repo.create_aircraft(config, is_default=True)
        AIRCRAFT_DIR.mkdir(parents=True, exist_ok=True)
        for config in default_aircraft():
            path = AIRCRAFT_DIR / (config["name"].lower().replace(" / ", "_").replace(" ", "_") + ".json")
            if not path.exists():
                path.write_text(json.dumps(config, indent=2))
    finally:
        db.close()

if __name__ == "__main__":
    init_database()