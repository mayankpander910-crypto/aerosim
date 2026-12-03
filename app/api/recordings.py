from fastapi import APIRouter, Depends
from fastapi.responses import Response, FileResponse
from app.database.connection import get_db
from app.database.repository import Repository
from app.schemas.simulation import RecordingStart
from app.simulation.engine import sim_engine
from app.services.recording_service import RecordingService

router = APIRouter(prefix="/api/recordings", tags=["Flight Recorder"])

def service(db=Depends(get_db)):
    return RecordingService(Repository(db), sim_engine)

@router.get("")
def list_recordings(svc: RecordingService = Depends(service)):
    return [svc.serialize(r) for r in svc.repo.list_recordings()]

@router.post("/start")
def start_recording(request: RecordingStart, svc: RecordingService = Depends(service)):
    return svc.start(request.name, request.sample_interval)

@router.post("/stop")
def stop_recording(svc: RecordingService = Depends(service)):
    return svc.stop()

@router.get("/status")
def recording_status():
    return sim_engine.recorder.status()

@router.get("/{recording_id}")
def get_recording(recording_id: int, max_points: int | None = None, svc: RecordingService = Depends(service)):
    return svc.get(recording_id, max_points=max_points)

@router.delete("/{recording_id}")
def delete_recording(recording_id: int, svc: RecordingService = Depends(service)):
    return svc.delete(recording_id)

@router.get("/{recording_id}/csv")
def recording_csv(recording_id: int, svc: RecordingService = Depends(service)):
    csv = svc.csv(recording_id)
    return Response(csv, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=aerosim_flight_{recording_id}.csv"})

@router.get("/{recording_id}/json")
def recording_json(recording_id: int, svc: RecordingService = Depends(service)):
    data = svc.get(recording_id)
    row = svc.repo.get_recording(recording_id)
    return FileResponse(row.file_path, media_type="application/json", filename=f"aerosim_flight_{recording_id}.json")


@router.post("/{recording_id}/replay")
def replay_recording(recording_id: int, request: dict | None = None, svc: RecordingService = Depends(service)):
    data = svc.get(recording_id)
    request = request or {}
    return {"recording_id": recording_id, "name": data["name"], "aircraft": data["aircraft"],
            "frames": data["frames"], "playing": request.get("playing", True),
            "speed": request.get("speed", 1.0), "position": request.get("position", 0.0),
            "duration": data["duration"]}