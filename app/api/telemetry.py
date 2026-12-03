from fastapi import APIRouter
from app.simulation.engine import sim_engine
from app.services.telemetry_service import TelemetryService

router = APIRouter(prefix="/api/telemetry", tags=["Telemetry"])
service = TelemetryService(sim_engine)

@router.get("")
def telemetry():
    return service.compact()

@router.get("/full")
def full_telemetry():
    return service.snapshot()