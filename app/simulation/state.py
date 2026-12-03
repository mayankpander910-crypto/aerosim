from dataclasses import dataclass, field
import numpy as np
from app.schemas.simulation import Controls, Environment

@dataclass
class SimulationState:
    y: np.ndarray
    time: float = 0.0
    controls: dict = field(default_factory=lambda: Controls().model_dump())
    actual_controls: dict = field(default_factory=lambda: Controls().model_dump())
    environment: dict = field(default_factory=lambda: Environment().model_dump())
    engine_temperature: float = 80.0
    fuel_kg: float = 0.0
    total_time: float = 0.0
    warnings: list = field(default_factory=list)
    version: int = 0