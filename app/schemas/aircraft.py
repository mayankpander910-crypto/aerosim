from pydantic import BaseModel, Field, model_validator, ConfigDict
from typing import Optional, Literal

class Inertia(BaseModel):
    ixx: float = Field(gt=0)
    iyy: float = Field(gt=0)
    izz: float = Field(gt=0)
    ixz: float = 0.0

class AircraftConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(default="Custom", max_length=80)
    description: str = ""
    mass: float = Field(gt=20, le=500000)
    wing_area: float = Field(gt=1, le=1000)
    wingspan: float = Field(gt=1, le=100)
    mean_chord: float = Field(gt=0.1, le=20)
    max_thrust: float = Field(gt=0, le=2_000_000)
    max_takeoff_mass: float = Field(gt=20, le=600000)
    cg_percent_mac: float = Field(default=25, ge=5, le=60)
    inertia: Inertia
    CL0: float = Field(default=0.2, ge=-1, le=1)
    CL_alpha: float = Field(default=5.2, gt=0, le=10)
    CL_max: float = Field(default=1.45, gt=0.2, le=3)
    alpha_stall_deg: float = Field(default=16, ge=6, le=35)
    CD0: float = Field(default=0.025, gt=0, le=0.5)
    oswald_efficiency: float = Field(default=0.78, gt=0.2, le=1)
    induced_drag_k: Optional[float] = Field(default=None, gt=0, le=2)
    CY_beta: float = -0.55
    Cl_beta: float = -0.08
    Cn_beta: float = 0.09
    Cl_p: float = -0.45
    Cn_r: float = -0.12
    Cm_q: float = -12.0
    Cm0: float = 0.02
    Cm_alpha: float = -0.85
    Cm_elevator: float = -1.25
    Cl_aileron: float = 0.16
    Cn_aileron: float = -0.018
    Cn_rudder: float = -0.085
    Cl_rudder: float = 0.012
    Cm_flaps: float = -0.06
    dCL_flaps: float = 0.42
    dCD_flaps: float = 0.035
    dCD_gear: float = 0.022
    elevator_limit_deg: float = Field(default=25, gt=1, le=45)
    aileron_limit_deg: float = Field(default=22, gt=1, le=45)
    rudder_limit_deg: float = Field(default=25, gt=1, le=45)
    engine_type: Literal["propeller", "jet"] = "propeller"
    engine_count: int = Field(default=1, ge=1, le=4)
    fuel_capacity: float = Field(default=100, gt=0)
    fuel_flow_max: float = Field(default=0.01, gt=0)
    engine_temp_max: float = Field(default=240, gt=50, le=1500)
    initial_altitude: float = Field(default=250, ge=0, le=10000)
    initial_airspeed: float = Field(default=50, gt=5, le=350)
    max_operating_speed: Optional[float] = Field(default=None, gt=10, le=500)
    max_load_factor: float = Field(default=3.8, gt=1, le=12)
    min_load_factor: float = Field(default=-1.52, ge=-6, lt=0)

    @model_validator(mode="after")
    def physical_consistency(self):
        if self.mass > self.max_takeoff_mass:
            raise ValueError("Aircraft mass cannot exceed maximum takeoff mass")
        i = self.inertia
        if i.ixx*i.izz <= i.ixz**2:
            raise ValueError("Inertia tensor must be positive definite")
        if self.max_operating_speed and self.max_operating_speed < self.initial_airspeed:
            raise ValueError("Maximum operating speed must exceed initial airspeed")
        return self

    @property
    def aspect_ratio(self):
        return self.wingspan**2/self.wing_area