import copy
import numpy as np
from app.physics.rigid_body import AircraftModel
from app.physics.integrator import RK4Integrator
from app.schemas.simulation import Controls, Environment

class ExperimentService:
    def __init__(self, repo):
        self.repo = repo

    @staticmethod
    def _apply(config, env, controls, parameter, value):
        if parameter is None or value is None:
            return
        if parameter in env:
            env[parameter] = value
        elif parameter in controls:
            controls[parameter] = value
        elif parameter == "angle_of_attack":
            config["_initial_alpha_deg"] = value
        elif parameter in config:
            config[parameter] = value
        else:
            raise ValueError(f"Unknown experiment parameter: {parameter}")
        if parameter == "mass":
            config["max_takeoff_mass"] = max(config["max_takeoff_mass"], value*1.05)

    def _run_variant(self, aircraft, environment, controls, duration, parameter=None, value=None, initial_y=None):
        aircraft = copy.deepcopy(aircraft)
        env = copy.deepcopy(environment)
        ctrl = copy.deepcopy(controls)
        self._apply(aircraft, env, ctrl, parameter, value)
        initial_alpha = np.deg2rad(aircraft.pop("_initial_alpha_deg", 0.0))
        model = AircraftModel(aircraft)
        # A/B variants share the unmodified baseline state. Only a genuinely
        # different comparison aircraft gets its own initialized trim state.
        y = model.initial_state(env) if initial_y is None else initial_y.copy()
        if parameter == "angle_of_attack":
            speed = np.linalg.norm(y[3:6])
            from app.utils.math3d import quat_from_euler
            y[6:10] = quat_from_euler(0, initial_alpha, 0)
            y[3:6] = [speed*np.cos(initial_alpha), 0, speed*np.sin(initial_alpha)]
        target = Controls(**{k: v for k, v in ctrl.items() if k in Controls.model_fields}).model_dump()
        actual = dict(target)
        effective = dict(actual)
        effective.update({"throttle_actual": actual["throttle"], "elevator_actual": actual["elevator"],
                          "aileron_actual": actual["aileron"], "rudder_actual": actual["rudder"]})
        dt = 0.02
        integrator = RK4Integrator()
        temp = 80.0
        samples = []
        next_sample = 0.0
        steps = int(duration/dt)
        for i in range(steps+1):
            t = i*dt
            _, aux = model.evaluate(t, y, effective, env, temp, dt)
            if t+1e-8 >= next_sample:
                samples.append({"time": t, "airspeed": aux["aero"].airspeed,
                                "ground_speed": aux["ground_speed"], "altitude": aux["altitude"],
                                "vertical_speed": aux["vertical_speed"],
                                "angle_of_attack": float(np.rad2deg(aux["aero"].alpha)),
                                "lift": aux["aero"].lift, "drag": aux["aero"].drag,
                                "thrust": aux["engine"]["thrust"], "load_factor": aux["aero"].load_factor,
                                "cl": aux["aero"].cl, "cd": aux["aero"].cd})
                next_sample += 0.1
            if i == steps:
                break
            y = integrator.step(lambda tt, yy: model.evaluate(tt, yy, effective, env, temp, dt)[0], t, y, dt)
            temp = aux["engine"]["temperature_c"]
        times = np.array([s["time"] for s in samples])
        gs = np.array([s["ground_speed"] for s in samples])
        summary = {"final_airspeed": samples[-1]["airspeed"], "final_ground_speed": samples[-1]["ground_speed"],
                   "final_altitude": samples[-1]["altitude"], "delta_altitude": samples[-1]["altitude"]-samples[0]["altitude"],
                   "mean_acceleration": (samples[-1]["ground_speed"]-samples[0]["ground_speed"])/max(duration, 0.01),
                   "initial_lift": samples[0]["lift"], "max_lift": max(s["lift"] for s in samples),
                   "distance": float(np.trapezoid(gs, times)), "stalled": any(abs(s["angle_of_attack"]) > aircraft.get("alpha_stall_deg", 16) for s in samples)}
        return {"samples": samples, "summary": summary,
                "aircraft": {k: v for k, v in aircraft.items() if not k.startswith("_")},
                "environment": env, "controls": target}

    def run(self, request):
        aircraft = self.repo.get_aircraft(request.aircraft_id)
        if not aircraft:
            raise ValueError("Aircraft not found")
        compare = self.repo.get_aircraft(request.compare_aircraft_id) if request.compare_aircraft_id else None
        env = request.environment.model_dump()
        controls = request.controls.model_dump()
        baseline_y = AircraftModel(aircraft).initial_state(env)
        a = self._run_variant(aircraft, env, controls, request.duration, request.parameter, request.value_a, baseline_y)
        b_aircraft = compare or aircraft
        b_value = request.value_b
        if compare and request.parameter is None:
            b_value = None
        b_initial = AircraftModel(b_aircraft).initial_state(env) if compare else baseline_y
        b = self._run_variant(b_aircraft, env, controls, request.duration, request.parameter, b_value, b_initial)
        result = {"a": a, "b": b, "parameter": request.parameter,
                  "value_a": request.value_a, "value_b": request.value_b,
                  "comparison": {"delta_final_airspeed": b["summary"]["final_airspeed"]-a["summary"]["final_airspeed"],
                                 "delta_final_altitude": b["summary"]["final_altitude"]-a["summary"]["final_altitude"],
                                 "delta_initial_lift": b["summary"]["initial_lift"]-a["summary"]["initial_lift"],
                                 "delta_distance": b["summary"]["distance"]-a["summary"]["distance"]}}
        saved = None
        if request.save:
            row = self.repo.create_experiment(request.name, request.kind,
                                              request.model_dump(), result)
            saved = row.id
        return {"id": saved, "name": request.name, "kind": request.kind, "result": result}