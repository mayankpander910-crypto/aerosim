import numpy as np
from app.config import G

R_AIR = 287.05287

def isa_conditions(altitude_m, temperature_offset_c=0.0, sea_level_pressure_hpa=1013.25, density_override=None):
    h = float(np.clip(altitude_m, -500, 20000))
    temp_k = max(180.0, 288.15 - 0.0065*h + temperature_offset_c)
    pressure_pa = sea_level_pressure_hpa * 100.0 * (max(0.05, 1 - 0.0065*h/288.15) ** 5.25588)
    density = pressure_pa / (R_AIR * temp_k)
    if density_override is not None and density_override > 0:
        density = float(density_override)
        pressure_pa = density * R_AIR * temp_k
    speed_of_sound = np.sqrt(1.4 * R_AIR * temp_k)
    return {"temperature_k": float(temp_k), "temperature_c": float(temp_k-273.15),
            "pressure_pa": float(pressure_pa), "pressure_hpa": float(pressure_pa/100),
            "density": float(density), "speed_of_sound": float(speed_of_sound)}

def wind_ned(speed, direction_from_deg, turbulence=0.0, time_s=0.0, gusts=False):
    """Meteorological wind direction is where wind comes FROM, clockwise from north."""
    direction = np.deg2rad(direction_from_deg)
    steady = -float(speed) * np.array([np.cos(direction), np.sin(direction), 0.0])
    if turbulence > 0:
        t = time_s
        gust_vec = turbulence * np.array([
            1.8*np.sin(0.73*t) + 0.7*np.sin(1.91*t+0.4),
            1.5*np.sin(0.61*t+1.2) + 0.6*np.cos(2.31*t),
            0.35*np.sin(1.17*t+0.2),
        ])
        if gusts:
            envelope = max(0.0, np.sin(0.19*t-0.8)) ** 8
            gust_vec += turbulence * 3.0 * envelope * np.array([np.cos(direction+0.5), np.sin(direction+0.5), -0.12])
        steady = steady + gust_vec
    return steady