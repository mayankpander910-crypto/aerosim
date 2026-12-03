import numpy as np
from app.utils.math3d import normalize_quaternion

class RK4Integrator:
    name = "Runge–Kutta 4"
    def step(self, fun, t, y, dt):
        k1 = fun(t, y)
        k2 = fun(t+dt/2, y+dt*k1/2)
        k3 = fun(t+dt/2, y+dt*k2/2)
        k4 = fun(t+dt, y+dt*k3)
        result = y + dt*(k1+2*k2+2*k3+k4)/6
        if result.size >= 13:
            result[6:10] = normalize_quaternion(result[6:10])
        return result

class EulerIntegrator:
    name = "Semi-implicit Euler"
    def step(self, fun, t, y, dt):
        result = y + dt*fun(t, y)
        if result.size >= 13:
            result[6:10] = normalize_quaternion(result[6:10])
        return result

INTEGRATORS = {"rk4": RK4Integrator, "euler": EulerIntegrator}