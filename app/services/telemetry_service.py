class TelemetryService:
    def __init__(self, engine):
        self.engine = engine

    def snapshot(self):
        return self.engine.snapshot()

    def compact(self):
        s = self.engine.snapshot()
        if not s.get("started"):
            return s
        keys = ("time", "airspeed", "ground_speed", "vertical_speed", "heading", "angle_of_attack",
                "sideslip", "dynamic_pressure", "cl", "cd", "lift", "drag", "thrust", "load_factor",
                "stalled", "stall_warning", "fuel_kg", "mach", "density", "ground_contact")
        result = {k: s.get(k) for k in keys}
        result.update({"altitude": s["position"]["altitude"], "attitude": s["attitude"],
                       "angular_velocity": s["angular_velocity"], "controls": s["controls"],
                       "actual_controls": s["actual_controls"], "running": s["running"],
                       "aircraft_id": s["aircraft"].get("id"), "aircraft_name": s["aircraft"]["name"],
                       "warnings": s["warnings"], "simulation": s["simulation"]})
        return result