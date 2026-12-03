from app.physics.rigid_body import AircraftModel, state_dict, validate_state
from app.physics.aerodynamics import calculate_aerodynamics, lift_coefficient, estimate_stall_speed
from app.physics.integrator import RK4Integrator