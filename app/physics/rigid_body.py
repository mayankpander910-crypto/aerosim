import numpy as np
from app.config import G
from app.utils.math3d import rotation_body_to_ned, quat_derivative, normalize_quaternion, euler_from_quaternion
from app.physics.atmosphere import isa_conditions, wind_ned
from app.physics.aerodynamics import calculate_aerodynamics
from app.physics.engine import EngineModel

class AircraftModel:
    """Six-degree-of-freedom rigid-body model.

    Inertial axes: NED. Body axes: x forward, y right, z down. State velocity and
    angular velocity are body-fixed. Attitude quaternion rotates body to NED.
    """
    def __init__(self, aircraft):
        self.aircraft = aircraft
        self.engine = EngineModel(aircraft)
        inertia = aircraft["inertia"]
        self.inertia = np.array([[inertia["ixx"], 0.0, inertia.get("ixz", 0.0)],
                                 [0.0, inertia["iyy"], 0.0],
                                 [inertia.get("ixz", 0.0), 0.0, inertia["izz"]]], dtype=float)
        self.inv_inertia = np.linalg.inv(self.inertia)

    def unpack(self, y):
        return y[0:3], y[3:6], normalize_quaternion(y[6:10]), y[10:13]

    def evaluate(self, t, y, controls, environment, engine_temperature=None, dt=0.0, with_aux=True):
        position, velocity, quat, omega = self.unpack(y)
        rotation = rotation_body_to_ned(quat)
        altitude = -position[2]
        atm = isa_conditions(altitude,
                             environment.get("temperature_c", 15.0),
                             environment.get("pressure_hpa", 1013.25),
                             environment.get("density_kg_m3"))
        wind = wind_ned(environment.get("wind_speed", 0.0),
                        environment.get("wind_direction", 0.0),
                        environment.get("turbulence", 0.0), t,
                        environment.get("gusts", False))
        air_velocity_body = velocity - rotation.T @ wind
        aero = calculate_aerodynamics(air_velocity_body, omega, atm["density"], self.aircraft, controls)
        engine = self.engine.calculate(controls.get("throttle_actual", controls.get("throttle", 0.0)),
                                       atm["density"], aero.airspeed, dt, atm["temperature_c"], engine_temperature)
        mass = self.aircraft["mass"]
        gravity_body = rotation.T @ np.array([0.0, 0.0, mass*G])
        force = aero.forces_body + np.array([engine["thrust"], 0.0, 0.0]) + gravity_body
        moment = aero.moments_body.copy()
        ground_elevation = environment.get("ground_elevation", 0.0)
        clearance = ground_elevation + 0.8
        penetration = clearance - altitude
        ground_contact = bool(penetration >= 0.0)
        normal = 0.0
        if ground_contact:
            v_ned = rotation @ velocity
            normal = max(0.0, 4.0*mass*G*penetration + 3.5*mass*np.sqrt(G)*v_ned[2])
            ground_force_ned = np.array([0.0, 0.0, -normal])
            horizontal = v_ned.copy()
            horizontal[2] = 0.0
            hs = np.linalg.norm(horizontal)
            if hs > 0.05 and normal > 0:
                mu = 0.018 + 0.55*controls.get("brakes", 0.0)
                friction = -mu*normal*horizontal/hs
                ground_force_ned += friction
            force += rotation.T @ ground_force_ned
            moment += -0.35 * self.inertia @ omega
        velocity_dot = force/mass - np.cross(omega, velocity)
        position_dot = rotation @ velocity
        omega_dot = self.inv_inertia @ (moment - np.cross(omega, self.inertia @ omega))
        quat_dot = quat_derivative(quat, omega)
        dy = np.concatenate([position_dot, velocity_dot, quat_dot, omega_dot])
        if not with_aux:
            return dy
        roll, pitch, yaw = euler_from_quaternion(quat)
        ground_velocity_ned = rotation @ velocity
        aux = {
            "atmosphere": atm, "wind_ned": wind, "air_velocity_body": air_velocity_body,
            "aero": aero, "engine": engine, "forces_body": force, "moments_body": moment,
            "roll": roll, "pitch": pitch, "yaw": yaw, "altitude": float(altitude),
            "ground_speed": float(np.linalg.norm(ground_velocity_ned)),
            "vertical_speed": float(-ground_velocity_ned[2]),
            "ground_contact": ground_contact, "normal_force": float(normal),
            "mach": float(aero.airspeed/atm["speed_of_sound"]),
        }
        return dy, aux

    def initial_state(self, environment=None):
        environment = environment or {}
        altitude = self.aircraft.get("initial_altitude", 250.0) + environment.get("ground_elevation", 0.0)
        speed = self.aircraft.get("initial_airspeed", 50.0)
        atm = isa_conditions(altitude, environment.get("temperature_c", 15),
                             environment.get("pressure_hpa", 1013.25), environment.get("density_kg_m3"))
        mass = self.aircraft["mass"]
        cl_required = 2*mass*G/(max(0.2, atm["density"])*speed**2*self.aircraft["wing_area"])
        alpha = np.clip((cl_required-self.aircraft.get("CL0", 0.2))/self.aircraft.get("CL_alpha", 5.2),
                        np.deg2rad(-2), np.deg2rad(10))
        from app.utils.math3d import quat_from_euler
        quat = quat_from_euler(0.0, float(alpha), 0.0)
        y = np.zeros(13)
        y[0:3] = [0.0, 0.0, -altitude]
        air_velocity_body = np.array([speed*np.cos(alpha), 0.0, speed*np.sin(alpha)])
        # Initial airspeed is air-relative; inertial velocity includes the wind.
        from app.physics.atmosphere import wind_ned
        wind = wind_ned(environment.get("wind_speed", 0.0), environment.get("wind_direction", 0.0))
        rotation = rotation_body_to_ned(quat)
        y[3:6] = air_velocity_body + rotation.T @ wind
        y[6:10] = quat
        return y


def state_dict(y, time_s, aircraft, controls=None, environment=None, aux=None):
    position, velocity, quat, omega = y[0:3], y[3:6], normalize_quaternion(y[6:10]), y[10:13]
    roll, pitch, yaw = euler_from_quaternion(quat)
    rotation = rotation_body_to_ned(quat)
    v_ned = rotation @ velocity
    result = {
        "time": float(time_s),
        "position": {"north": float(position[0]), "east": float(position[1]), "down": float(position[2]),
                     "altitude": float(-position[2])},
        "velocity_body": {"u": float(velocity[0]), "v": float(velocity[1]), "w": float(velocity[2])},
        "velocity_ned": {"north": float(v_ned[0]), "east": float(v_ned[1]), "down": float(v_ned[2])},
        "quaternion": [float(x) for x in quat],
        "angular_velocity": {"p": float(omega[0]), "q": float(omega[1]), "r": float(omega[2])},
        "attitude": {"roll": float(np.rad2deg(roll)), "pitch": float(np.rad2deg(pitch)),
                     "yaw": float(np.rad2deg(yaw))},
        "ground_speed": float(np.linalg.norm(v_ned)),
        "vertical_speed": float(-v_ned[2]),
        "controls": controls or {},
    }
    if aux:
        aero = aux["aero"]
        result.update({
            "airspeed": float(aero.airspeed), "angle_of_attack": float(np.rad2deg(aero.alpha)),
            "sideslip": float(np.rad2deg(aero.beta)), "dynamic_pressure": float(aero.dynamic_pressure),
            "cl": float(aero.cl), "cd": float(aero.cd), "lift": float(aero.lift), "drag": float(aero.drag),
            "side_force": float(aero.side_force), "load_factor": float(aero.load_factor),
            "stalled": bool(aero.stalled), "stall_warning": bool(aero.stall_warning),
            "mach": aux["mach"], "density": aux["atmosphere"]["density"],
            "atmosphere": aux["atmosphere"], "wind_ned": aux["wind_ned"].tolist(),
            "thrust": aux["engine"]["thrust"], "engine": aux["engine"],
            "forces_body": aux["forces_body"].tolist(), "moments_body": aux["moments_body"].tolist(),
            "ground_contact": aux["ground_contact"], "normal_force": aux["normal_force"],
            "heading": float(np.rad2deg(aux["yaw"]) % 360),
        })
    return result


def validate_state(y):
    warnings = []
    if not np.all(np.isfinite(y)):
        return False, ["Non-finite state detected"]
    speed = np.linalg.norm(y[3:6])
    altitude = -y[2]
    if speed > 1200:
        warnings.append("Airspeed/velocity magnitude exceeds the validated model range")
    if altitude > 25000:
        warnings.append("Altitude exceeds the atmospheric model range")
    if altitude < -1000:
        return False, ["Invalid position below the ground plane"]
    qnorm = np.linalg.norm(y[6:10])
    if abs(qnorm-1) > 0.05:
        warnings.append("Quaternion norm drift exceeded tolerance and was renormalized")
    return len([w for w in warnings if "exceeds" in w]) == 0, warnings