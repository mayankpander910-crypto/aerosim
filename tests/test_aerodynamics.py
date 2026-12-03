import numpy as np
import pytest
from app.physics.aerodynamics import calculate_aerodynamics, lift_coefficient, estimate_stall_speed

def controls(**kwargs):
    c={"throttle":0.5,"elevator":0,"aileron":0,"rudder":0,"flaps":0,"gear":False,"brakes":0}
    c.update(kwargs); return c

def test_zero_airspeed_produces_no_lift_or_drag(aircraft):
    a=calculate_aerodynamics(np.zeros(3),np.zeros(3),1.225,aircraft,controls())
    assert a.lift==0 and a.drag==0 and a.dynamic_pressure==0
    assert np.allclose(a.forces_body,0) and np.allclose(a.moments_body,0)

def test_dynamic_pressure_and_lift_scale_with_speed(aircraft):
    slow=calculate_aerodynamics(np.array([40.,0,0]),np.zeros(3),1.225,aircraft,controls())
    fast=calculate_aerodynamics(np.array([60.,0,0]),np.zeros(3),1.225,aircraft,controls())
    assert fast.dynamic_pressure==pytest.approx(2.25*slow.dynamic_pressure)
    assert fast.lift>slow.lift

def test_wing_area_increases_lift(aircraft):
    v=np.array([50.,0,4.]); a=calculate_aerodynamics(v,np.zeros(3),1.225,aircraft,controls())
    bigger={**aircraft,"wing_area":aircraft["wing_area"]*1.2}
    b=calculate_aerodynamics(v,np.zeros(3),1.225,bigger,controls())
    assert b.lift==pytest.approx(a.lift*1.2,rel=.03)

def test_drag_polar_and_lift_curve(aircraft):
    a=calculate_aerodynamics(np.array([50.,0,0]),np.zeros(3),1.225,aircraft,controls())
    ar=aircraft["wingspan"]**2/aircraft["wing_area"]
    expected=aircraft["CD0"]+a.cl**2/(np.pi*ar*aircraft["oswald_efficiency"])
    assert a.cd==pytest.approx(expected)
    assert lift_coefficient(np.deg2rad(4),aircraft)>lift_coefficient(np.deg2rad(1),aircraft)

def test_post_stall_lift_decreases(aircraft):
    before=lift_coefficient(np.deg2rad(aircraft["alpha_stall_deg"]-1),aircraft)
    stalled=lift_coefficient(np.deg2rad(aircraft["alpha_stall_deg"]+8),aircraft)
    assert stalled<before
    assert np.isfinite(stalled)

def test_stall_speed_increases_with_load_factor(aircraft):
    one=estimate_stall_speed(1.225,aircraft,1)
    two=estimate_stall_speed(1.225,aircraft,2)
    assert two==pytest.approx(one*np.sqrt(2))

def test_zero_rates_and_controls_create_no_control_moment(aircraft):
    level={**aircraft,"Cm0":0,"Cm_alpha":0}
    a=calculate_aerodynamics(np.array([50.,0,0]),np.zeros(3),1.225,level,controls())
    assert np.allclose(a.moments_body,0,atol=1e-9)

def test_control_surfaces_and_flaps_have_expected_effects(aircraft):
    base=calculate_aerodynamics(np.array([50.,0,3.]),np.zeros(3),1.225,aircraft,controls())
    elevator=calculate_aerodynamics(np.array([50.,0,3.]),np.zeros(3),1.225,aircraft,controls(elevator=1))
    aileron=calculate_aerodynamics(np.array([50.,0,3.]),np.zeros(3),1.225,aircraft,controls(aileron=1))
    flaps=calculate_aerodynamics(np.array([50.,0,3.]),np.zeros(3),1.225,aircraft,controls(flaps=1))
    assert elevator.moments_body[1]<base.moments_body[1]
    assert aileron.moments_body[0]>0
    assert flaps.lift>base.lift and flaps.drag>base.drag

def test_sideslip_creates_restoring_yaw(aircraft):
    a=calculate_aerodynamics(np.array([50.,8.,2.]),np.zeros(3),1.225,aircraft,controls())
    assert a.beta>0 and a.moments_body[2]>0
    assert a.side_force<0