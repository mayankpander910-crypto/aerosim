import numpy as np
import pytest
from app.physics.atmosphere import isa_conditions, wind_ned

def test_standard_sea_level_density():
    a=isa_conditions(0)
    assert a["density"]==pytest.approx(1.225,rel=.002)
    assert a["pressure_hpa"]==pytest.approx(1013.25)
    assert a["temperature_c"]==pytest.approx(15)

def test_density_decreases_with_altitude():
    assert isa_conditions(3000)["density"]<isa_conditions(0)["density"]
    assert isa_conditions(3000)["pressure_pa"]<isa_conditions(0)["pressure_pa"]

def test_manual_density_override():
    assert isa_conditions(1000,density_override=.9)["density"]==pytest.approx(.9)

def test_temperature_offset_changes_density():
    cold=isa_conditions(0,temperature_offset_c=-10)["density"]
    hot=isa_conditions(0,temperature_offset_c=20)["density"]
    assert cold>hot

def test_wind_direction_is_meteorological_from_direction():
    north=wind_ned(10,0)
    east=wind_ned(10,90)
    assert north[0]<0  # air moves toward the south
    assert east[1]<0   # air moves toward the west
    assert np.linalg.norm(north)==pytest.approx(10)

def test_turbulence_is_repeatable_and_bounded():
    a=wind_ned(5,40,2,12.3,True)
    b=wind_ned(5,40,2,12.3,True)
    assert np.allclose(a,b)
    assert np.linalg.norm(a)<30