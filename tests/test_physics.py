import numpy as np
import pytest
from app.utils.math3d import quat_from_euler, rotation_body_to_ned, euler_from_quaternion, normalize_quaternion
from app.physics.coordinate_systems import body_to_ned, ned_to_body, air_relative_velocity, ned_to_three
from app.physics.rigid_body import AircraftModel, validate_state
from app.physics.integrator import RK4Integrator
from app.config import G

def test_quaternion_round_trip():
    q=quat_from_euler(np.deg2rad(12),np.deg2rad(-7),np.deg2rad(42))
    r,p,y=euler_from_quaternion(q)
    assert np.rad2deg(r)==pytest.approx(12)
    assert np.rad2deg(p)==pytest.approx(-7)
    assert np.rad2deg(y)==pytest.approx(42)

def test_rotation_is_orthonormal_and_body_ned_inverse():
    q=quat_from_euler(.2,-.1,.7)
    R=rotation_body_to_ned(q)
    assert np.allclose(R.T@R,np.eye(3),atol=1e-12)
    assert np.linalg.det(R)==pytest.approx(1)
    v=np.array([10.,2.,-3.])
    assert np.allclose(ned_to_body(body_to_ned(v,q),q),v)

def test_ned_to_three_is_right_handed():
    east=ned_to_three([0,1,0]);up=ned_to_three([0,0,-1]);south=ned_to_three([-1,0,0])
    assert np.allclose(np.cross(east,up),south)

def test_air_relative_velocity_with_headwind():
    q=quat_from_euler(0,0,0)
    v=air_relative_velocity(np.array([50.,0,0]),np.array([-10.,0,0]),q)
    assert np.allclose(v,[60,0,0])

def test_gravity_acceleration_at_zero_airspeed(aircraft):
    model=AircraftModel(aircraft)
    y=np.zeros(13);y[6]=1;y[2]=-100.0
    dy,_=model.evaluate(0,y,{"throttle":0}, {})
    assert dy[5]==pytest.approx(G,rel=1e-6)

def test_mass_changes_acceleration_under_same_thrust(aircraft):
    light={**aircraft,"mass":1000,"max_takeoff_mass":2000}
    heavy={**aircraft,"mass":2000,"max_takeoff_mass":3000}
    y=np.zeros(13);y[6]=1
    dl,_=AircraftModel(light).evaluate(0,y,{"throttle":1},{})
    dh,_=AircraftModel(heavy).evaluate(0,y,{"throttle":1},{})
    assert dl[3]>dh[3]>0

def test_zero_input_no_angular_acceleration_in_symmetric_case(aircraft):
    p={**aircraft,"Cm0":0,"CL0":0,"CD0":.02,"engine_count":1}
    model=AircraftModel(p);y=model.initial_state({})
    y[3:6]=[50,0,0];y[6:10]=[1,0,0,0];y[10:13]=0
    _,aux=model.evaluate(0,y,{"throttle":0,"elevator":0,"aileron":0,"rudder":0}, {})
    assert np.allclose(aux["moments_body"],0,atol=1e-8)

def test_rk4_constant_rotation_preserves_quaternion_norm(aircraft):
    model=AircraftModel(aircraft);y=model.initial_state({})
    integrator=RK4Integrator()
    def fun(t,state):
        dy=np.zeros(13);dy[10:13]=[0,0,.1]
        from app.utils.math3d import quat_derivative
        dy[6:10]=quat_derivative(state[6:10],[0,0,.1])
        return dy
    for i in range(1000):
        y=integrator.step(fun,i*.01,y,.01)
    assert np.linalg.norm(y[6:10])==pytest.approx(1,abs=1e-12)
    assert np.all(np.isfinite(y))

def test_rk4_accuracy_on_harmonic_oscillator():
    integ=RK4Integrator()
    y=np.array([1.,0.])
    f=lambda t,y:np.array([y[1],-y[0]])
    for i in range(100):
        y=integ.step(f,i*.01,y,.01)
    assert y[0]==pytest.approx(np.cos(1),abs=1e-9)

def test_integrated_states_remain_valid(aircraft):
    model=AircraftModel(aircraft);y=model.initial_state({})
    integ=RK4Integrator();controls={"throttle":.6,"elevator":0,"aileron":.1,"rudder":0,"flaps":0,"gear":False,"brakes":0}
    for i in range(500):
        y=integ.step(lambda t,s:model.evaluate(t,s,controls,{})[0],i*.01,y,.01)
    valid,_=validate_state(y)
    assert valid and np.all(np.isfinite(y))