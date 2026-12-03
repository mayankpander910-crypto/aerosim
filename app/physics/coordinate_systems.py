import numpy as np
from app.utils.math3d import rotation_body_to_ned

def body_to_ned(vector_body, quaternion):
    return rotation_body_to_ned(quaternion) @ np.asarray(vector_body)

def ned_to_body(vector_ned, quaternion):
    return rotation_body_to_ned(quaternion).T @ np.asarray(vector_ned)

def air_relative_velocity(velocity_body, wind_ned_vector, quaternion):
    return np.asarray(velocity_body) - ned_to_body(wind_ned_vector, quaternion)

def ned_to_three(vector_ned):
    """Map NED to a right-handed East-Up-South rendering frame."""
    n, e, d = vector_ned
    return np.array([e, -d, -n])