import copy
import threading
import numpy as np
from app.config import DEFAULT_DT, MAX_STEPS_PER_CYCLE
from app.physics.rigid_body import AircraftModel, state_dict, validate_state
from app.physics.integrator import INTEGRATORS
from app.schemas.simulation import Controls, Environment
from app.simulation.state import SimulationState
from app.simulation.recorder import FlightRecorder

class SimulationEngine:
    def __init__(self):
        self.lock = threading.RLock()
        self.recorder = FlightRecorder()
        self.model = None
        self.aircraft = None
        self.state = None
        self.running = False
        self.started = False
        self.session_id = None
        self.dt = DEFAULT_DT
        self.speed = 1.0
        self.integrator_name = "rk4"
        self.integrator = INTEGRATORS["rk4"]()
        self.last_error = None
        self._last_aux = None

    def configure(self, aircraft, environment=None, settings=None, session_id=None):
        env = Environment(**(environment or {})).model_dump()
        settings = settings or {}
        with self.lock:
            self.aircraft = copy.deepcopy(aircraft)
            self.model = AircraftModel(self.aircraft)
            self.dt = float(settings.get("time_step", DEFAULT_DT))
            self.speed = float(settings.get("speed", 1.0))
            self.integrator_name = settings.get("integrator", "rk4")
            self.integrator = INTEGRATORS[self.integrator_name]()
            controls = Controls().model_dump()
            y = self.model.initial_state(env)
            fuel = min(self.aircraft.get("fuel_capacity", 100)*0.6, self.aircraft.get("fuel_capacity", 100))
            self.state = SimulationState(y=y, controls=controls, actual_controls=dict(controls),
                                         environment=env, fuel_kg=fuel,
                                         engine_temperature=env.get("temperature_c", 15)+65)
            self.running = True
            self.started = True
            self.session_id = session_id
            self.last_error = None
            _, self._last_aux = self.model.evaluate(0.0, y, self._effective_controls(), env,
                                                   self.state.engine_temperature, 0.0)
            self.state.version += 1
            return self.snapshot()

    def _effective_controls(self):
        c = dict(self.state.actual_controls)
        c.update({"throttle_actual": c["throttle"], "elevator_actual": c["elevator"],
                  "aileron_actual": c["aileron"], "rudder_actual": c["rudder"]})
        return c

    def _smooth_controls(self):
        target = self.state.controls
        actual = self.state.actual_controls
        for key, rate in (("elevator", 3.0), ("aileron", 3.5), ("rudder", 2.5),
                          ("throttle", 0.55), ("flaps", 0.3), ("brakes", 4.0)):
            delta = target[key]-actual[key]
            actual[key] += float(np.clip(delta, -rate*self.dt, rate*self.dt))
        actual["gear"] = target["gear"]

    def step_once(self):
        if not self.model or not self.state:
            return
        self._smooth_controls()
        controls = self._effective_controls()
        env = self.state.environment
        t = self.state.time
        temp = self.state.engine_temperature
        def fun(_t, _y):
            dy, _ = self.model.evaluate(_t, _y, controls, env, temp, self.dt)
            return dy
        new_y = self.integrator.step(fun, t, self.state.y, self.dt)
        valid, warnings = validate_state(new_y)
        self.state.y = new_y
        self.state.time += self.dt
        self.state.total_time += self.dt
        self.state.warnings = warnings
        _, aux = self.model.evaluate(self.state.time, new_y, controls, env, temp, self.dt)
        self.state.engine_temperature = aux["engine"]["temperature_c"]
        burn = aux["engine"]["fuel_flow"]*self.dt
        self.state.fuel_kg = max(0.0, self.state.fuel_kg-burn)
        if self.state.fuel_kg <= 0:
            self.state.controls["throttle"] = 0.0
            self.state.warnings.append("Fuel exhausted: thrust is no longer available")
        self._last_aux = aux
        self.state.version += 1
        if self.recorder.active:
            self.recorder.capture(self.snapshot())
        if not valid:
            self.running = False
            self.last_error = "; ".join(warnings)

    def set_controls(self, values):
        with self.lock:
            if not self.state:
                return None
            current = self.state.controls
            for key in ("throttle", "elevator", "aileron", "rudder", "flaps", "brakes"):
                if key in values and values[key] is not None:
                    current[key] = float(np.clip(values[key], 0 if key in ("throttle", "flaps", "brakes") else -1,
                                                 1))
            if "gear" in values and values["gear"] is not None:
                current["gear"] = bool(values["gear"])
            return self.snapshot()

    def center_controls(self):
        with self.lock:
            if self.state:
                for key in ("elevator", "aileron", "rudder", "brakes"):
                    self.state.controls[key] = 0.0
            return self.snapshot()

    def set_environment(self, values):
        with self.lock:
            if not self.state:
                return None
            env = Environment(**values).model_dump()
            self.state.environment = env
            return self.snapshot()

    def update_environment(self, values):
        with self.lock:
            merged = dict(self.state.environment if self.state else {})
            merged.update({k: v for k, v in values.items() if v is not None})
            return self.set_environment(merged)

    def pause(self):
        with self.lock:
            self.running = False
            return self.snapshot()

    def resume(self):
        with self.lock:
            if self.started:
                self.running = True
            return self.snapshot()

    def reset(self):
        with self.lock:
            if not self.aircraft:
                return None
            settings = {"time_step": self.dt, "speed": self.speed, "integrator": self.integrator_name}
            return self.configure(self.aircraft, self.state.environment, settings, self.session_id)

    def configure_runtime(self, dt=None, speed=None):
        with self.lock:
            if dt is not None:
                if not 0.002 <= dt <= 0.05:
                    raise ValueError("Time step must be between 0.002 and 0.05 s")
                self.dt = dt
            if speed is not None:
                if not 0.1 <= speed <= 16:
                    raise ValueError("Simulation speed must be between 0.1 and 16")
                self.speed = speed
            return self.snapshot()

    def snapshot(self):
        with self.lock:
            if not self.state or not self.aircraft:
                return {"started": False, "running": False, "aircraft": None, "recording": self.recorder.status()}
            data = state_dict(self.state.y, self.state.time, self.aircraft, self.state.controls,
                              self.state.environment, self._last_aux)
            data.update({
                "started": self.started, "running": self.running, "aircraft": self.aircraft,
                "actual_controls": self.state.actual_controls, "environment": self.state.environment,
                "simulation": {"time_step": self.dt, "speed": self.speed, "integrator": self.integrator_name,
                               "total_time": self.state.total_time, "version": self.state.version},
                "warnings": list(self.state.warnings), "last_error": self.last_error,
                "fuel_kg": self.state.fuel_kg, "fuel_capacity": self.aircraft.get("fuel_capacity"),
                "recording": self.recorder.status(), "session_id": self.session_id,
            })
            return data

    def stop_session(self):
        with self.lock:
            self.running = False
            self.started = False
            return self.snapshot()

sim_engine = SimulationEngine()