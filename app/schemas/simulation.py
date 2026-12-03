from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal

class Controls(BaseModel):
    throttle: float = Field(default=0.55, ge=0, le=1)
    elevator: float = Field(default=0.0, ge=-1, le=1)
    aileron: float = Field(default=0.0, ge=-1, le=1)
    rudder: float = Field(default=0.0, ge=-1, le=1)
    flaps: float = Field(default=0.0, ge=0, le=1)
    gear: bool = False
    brakes: float = Field(default=0.0, ge=0, le=1)

class Environment(BaseModel):
    wind_speed: float = Field(default=0.0, ge=0, le=100)
    wind_direction: float = Field(default=0.0, ge=0, lt=360)
    temperature_c: float = Field(default=15.0, ge=-70, le=60)
    pressure_hpa: float = Field(default=1013.25, ge=500, le=1100)
    density_kg_m3: Optional[float] = Field(default=None, gt=0.2, le=2.0)
    turbulence: float = Field(default=0.0, ge=0, le=10)
    visibility: float = Field(default=20.0, gt=0, le=200)
    ground_elevation: float = Field(default=0.0, ge=-500, le=5000)
    gusts: bool = False

class SimulationSettings(BaseModel):
    time_step: float = Field(default=0.01, ge=0.002, le=0.05)
    speed: float = Field(default=1.0, ge=0.1, le=16.0)
    integrator: Literal["rk4", "euler"] = "rk4"

class StartRequest(BaseModel):
    aircraft_id: int
    environment: Optional[Environment] = None
    settings: Optional[SimulationSettings] = None

class ReplayRequest(BaseModel):
    speed: float = Field(default=1.0, ge=0.1, le=16)
    position: float = Field(default=0.0, ge=0)
    playing: bool = True

class RecordingStart(BaseModel):
    name: Optional[str] = Field(default=None, max_length=160)
    sample_interval: float = Field(default=0.1, ge=0.02, le=2.0)

class ExperimentRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    kind: str = Field(min_length=2, max_length=80)
    aircraft_id: int
    compare_aircraft_id: Optional[int] = None
    parameter: Optional[str] = None
    value_a: Optional[float] = None
    value_b: Optional[float] = None
    duration: float = Field(default=20, ge=1, le=180)
    environment: Environment = Environment()
    controls: Controls = Controls(throttle=0.65)
    save: bool = True