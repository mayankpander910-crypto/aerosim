from fastapi import APIRouter, Depends
from app.database.connection import get_db
from app.database.repository import Repository

router = APIRouter(prefix="/api", tags=["Application"])

@router.get("/settings")
def get_settings(db=Depends(get_db)):
    return Repository(db).get_settings()

@router.put("/settings")
def update_settings(data: dict, db=Depends(get_db)):
    allowed = {"units", "time_step", "simulation_speed", "control_sensitivity", "broadcast_rate",
              "recording_interval", "show_forces", "reduced_motion"}
    values = {k: v for k, v in data.items() if k in allowed}
    if "units" in values and values["units"] not in ("si", "aviation"):
        values["units"] = "si"
    return Repository(db).save_settings(values)

@router.get("/dashboard")
def dashboard(db=Depends(get_db)):
    repo = Repository(db)
    aircraft = repo.list_aircraft()
    recordings = [ {"id": r.id, "name": r.name, "aircraft_name": r.aircraft_name,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "duration": r.duration, "sample_count": r.sample_count} for r in repo.list_recordings()[:5]]
    experiments = [{"id": e.id, "name": e.name, "kind": e.kind,
                    "created_at": e.created_at.isoformat() if e.created_at else None}
                   for e in repo.list_experiments(5)]
    return {"aircraft_count": len(aircraft), "aircraft": aircraft,
            "last_recording": recordings[0] if recordings else None,
            "recent_recordings": recordings, "recent_experiments": experiments,
            "total_simulation_time": repo.total_simulation_time(),
            "recording_count": len(repo.list_recordings()),
            "experiment_count": len(repo.list_experiments(10000))}

@router.get("/health")
def health():
    from app.simulation.engine import sim_engine
    from app.simulation.worker import SimulationWorker
    return {"status": "ok", "application": "AeroSim", "version": "1.0.0",
            "simulation_started": sim_engine.started, "simulation_running": sim_engine.running}