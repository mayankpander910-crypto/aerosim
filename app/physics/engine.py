import numpy as np

class EngineModel:
    def __init__(self, aircraft):
        self.p = aircraft

    def calculate(self, throttle, density, airspeed, dt=0.0, temperature_c=15.0, previous_temp=None):
        throttle = float(np.clip(throttle, 0, 1))
        sigma = max(0.05, density/1.225)
        kind = self.p.get("engine_type", "propeller")
        engines = int(self.p.get("engine_count", 1))
        max_total = self.p["max_thrust"]
        if kind == "jet":
            lapse = sigma**0.72 * max(0.55, 1.0 - 0.00012*airspeed)
        else:
            # Static-thrust approximation with density lapse and a mild high-speed prop efficiency lapse.
            lapse = sigma**0.80 / (1.0 + max(0.0, airspeed)/145.0)
        thrust = max_total * throttle * lapse
        max_fuel = self.p.get("fuel_flow_max", max_total*0.000025)
        fuel_flow = max_fuel * (0.04 + 0.96*throttle) * (0.55+0.45*sigma)
        target_temp = temperature_c + (self.p.get("engine_temp_max", 850 if kind == "jet" else 240)-temperature_c)*(0.08+0.92*throttle)
        if previous_temp is None:
            temp = target_temp
        else:
            temp = previous_temp + (target_temp-previous_temp)*min(1.0, dt/3.0 if dt else 1.0)
        per_engine = thrust/max(1, engines)
        return {"type": kind, "count": engines, "throttle": throttle,
                "thrust": float(max(0, thrust)), "thrust_per_engine": float(max(0, per_engine)),
                "fuel_flow": float(fuel_flow), "temperature_c": float(temp),
                "state": "RUNNING" if throttle > 0.001 else "IDLE",
                "density_ratio": float(sigma)}

def validate_engine(aircraft):
    if aircraft["max_thrust"] <= 0:
        raise ValueError("Maximum thrust must be positive")
    if aircraft.get("engine_type") not in ("propeller", "jet"):
        raise ValueError("Engine type must be 'propeller' or 'jet'")