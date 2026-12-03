from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("AEROSIM_DATA_DIR", BASE_DIR / "data"))
DATABASE_URL = os.getenv("AEROSIM_DATABASE_URL", f"sqlite:///{DATA_DIR / 'database' / 'aerosim.db'}")
RECORDING_DIR = DATA_DIR / "recordings"
REPORT_DIR = DATA_DIR / "reports"
AIRCRAFT_DIR = DATA_DIR / "aircraft"
for _path in (DATA_DIR, DATA_DIR / "database", RECORDING_DIR, REPORT_DIR, AIRCRAFT_DIR):
    if isinstance(_path, Path):
        _path.mkdir(parents=True, exist_ok=True)

APP_NAME = "AeroSim"
APP_VERSION = "1.0.0"
DEFAULT_DT = 0.01
MAX_STEPS_PER_CYCLE = 200
STATE_BROADCAST_HZ = 20
G = 9.80665
RHO0 = 1.225

DEFAULT_SETTINGS = {
    "units": "aviation",
    "time_step": 0.01,
    "simulation_speed": 1.0,
    "control_sensitivity": 1.0,
    "broadcast_rate": 20,
    "recording_interval": 0.1,
    "show_forces": True,
    "reduced_motion": False,
}