from dataclasses import dataclass
import numpy as np
from app.config import G

@dataclass
class AeroState:
    airspeed: float
    alpha: float
    beta: float
    dynamic_pressure: float
    cl: float
    cd: float
    cy: float
    lift: float
    drag: float
    side_force: float
    forces_body: np.ndarray
    moments_body: np.ndarray
    stalled: bool
    stall_warning: bool
    load_factor: float


def lift_coefficient(alpha, p):
    """Symmetric thin-aerofoil linear region with an explicitly approximate post-stall decay."""
    a_stall = np.deg2rad(p.get("alpha_stall_deg", 16.0))
    cl0 = p.get("CL0", 0.2)
    cla = p.get("CL_alpha", 5.2)
    cl_max = p.get("CL_max", 1.45)
    sign = 1.0 if alpha >= 0 else -1.0
    aa = abs(alpha)
    linear = cl0*sign + cla*alpha
    if aa <= a_stall:
        return float(np.clip(linear, -cl_max, cl_max))
    cl_stall = cl0*sign + cla*a_stall*sign
    span = max(0.12, np.pi/2-a_stall)
    decay = max(0.22, 1.0 - 1.25*(aa-a_stall)/span)
    # Blend toward a flat-plate term so the model remains finite at high alpha.
    plate = 2.0 * np.sin(aa)**2 * np.cos(aa)
    return float(sign * max(0.0, 0.72*cl_stall*decay + 0.28*plate))


def calculate_aerodynamics(velocity_body, omega_body, density, aircraft, controls):
    p = aircraft
    v = np.asarray(velocity_body, dtype=float)
    speed = float(np.linalg.norm(v))
    if speed < 0.05:
        return AeroState(0.0, 0.0, 0.0, 0.0, 0.0, p.get("CD0", 0.025), 0.0,
                         0.0, 0.0, 0.0, np.zeros(3), np.zeros(3), False, False, 0.0)
    u, vv, w = v
    alpha = float(np.arctan2(w, max(0.1, u)))
    beta = float(np.arcsin(np.clip(vv/speed, -1, 1)))
    qbar = 0.5 * density * speed**2
    area = p["wing_area"]
    span = p["wingspan"]
    chord = p["mean_chord"]
    flaps = float(controls.get("flaps", 0.0))
    cl = lift_coefficient(alpha, p) + p.get("dCL_flaps", 0.42)*flaps
    cl = float(np.clip(cl, -p.get("CL_max", 1.45)*1.25, p.get("CL_max", 1.45)*1.25))
    ar = span**2/area
    k = p.get("induced_drag_k") or 1.0/(np.pi*ar*p.get("oswald_efficiency", 0.78))
    cd = p.get("CD0", 0.025) + p.get("dCD_flaps", 0.035)*flaps + 0.025*flaps**2 + k*cl**2
    if controls.get("gear", False):
        cd += p.get("dCD_gear", 0.022)
    cy = p.get("CY_beta", -0.55) * beta
    # Wind-axis lift/drag transformed into body axes.
    ca, sa = np.cos(alpha), np.sin(alpha)
    fx = qbar*area*(-cd*ca + cl*sa)
    fz = qbar*area*(-cl*ca - cd*sa)
    fy = qbar*area*cy
    forces = np.array([fx, fy, fz])
    pb, qc, rb = np.asarray(omega_body)
    vsafe = max(speed, 5.0)
    da = np.deg2rad(controls.get("aileron_actual", controls.get("aileron", 0.0)) * p.get("aileron_limit_deg", 22))
    de = np.deg2rad(controls.get("elevator_actual", controls.get("elevator", 0.0)) * p.get("elevator_limit_deg", 25))
    dr = np.deg2rad(controls.get("rudder_actual", controls.get("rudder", 0.0)) * p.get("rudder_limit_deg", 25))
    roll_coeff = (p.get("Cl_beta", -0.08)*beta +
                  p.get("Cl_p", -0.45)*pb*span/(2*vsafe) +
                  p.get("Cl_aileron", 0.16)*da +
                  p.get("Cl_rudder", 0.012)*dr)
    pitch_coeff = (p.get("Cm0", 0.02) + p.get("Cm_alpha", -0.85)*alpha +
                   p.get("Cm_q", -12.0)*qc*chord/(2*vsafe) +
                   p.get("Cm_elevator", -1.25)*de +
                   p.get("Cm_flaps", -0.06)*flaps)
    yaw_coeff = (p.get("Cn_beta", 0.09)*beta + p.get("Cn_r", -0.12)*rb*span/(2*vsafe) +
                 p.get("Cn_rudder", -0.085)*dr + p.get("Cn_aileron", -0.018)*da)
    moments = np.array([qbar*area*span*roll_coeff,
                        qbar*area*chord*pitch_coeff,
                        qbar*area*span*yaw_coeff])
    mass = p["mass"]
    return AeroState(speed, alpha, beta, qbar, cl, cd, cy,
                     qbar*area*cl, qbar*area*cd, qbar*area*cy,
                     forces, moments, abs(alpha) > np.deg2rad(p.get("alpha_stall_deg", 16)),
                     abs(alpha) > np.deg2rad(0.85*p.get("alpha_stall_deg", 16)),
                     float((qbar*area*cl)/(mass*G)))


def estimate_stall_speed(density, aircraft, load_factor=1.0, flaps=0.0):
    clmax = aircraft.get("CL_max", 1.45) + aircraft.get("dCL_flaps", 0.42)*flaps*0.6
    return float(np.sqrt(max(0.0, 2*load_factor*aircraft["mass"]*G/(max(0.2, density)*aircraft["wing_area"]*clmax))))