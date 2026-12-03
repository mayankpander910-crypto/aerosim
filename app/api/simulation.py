from fastapi import APIRouter, Depends, HTTPException
from app.database.connection import get_db
from app.database.repository import Repository
from app.schemas.simulation import StartRequest, Controls, Environment, SimulationSettings, ReplayRequest
from app.simulation.engine import sim_engine
from app.services.aircraft_service import AircraftService

router = APIRouter(prefix="/api/simulation", tags=["Simulation"])

@router.post("/start")
def start_simulation(request: StartRequest, db=Depends(get_db)):
    repo = Repository(db)
    aircraft = repo.get_aircraft(request.aircraft_id)
    if not aircraft:
        raise HTTPException(404, "Aircraft configuration not found")
    if sim_engine.recorder.active:
        raise HTTPException(409, "Stop the active recording before starting a new flight")
    if sim_engine.started and sim_engine.session_id:
        repo.finish_session(sim_engine.session_id, sim_engine.state.total_time, "replaced")
    session = repo.create_session(aircraft.get("id"), aircraft["name"])
    env = request.environment.model_dump() if request.environment else Environment().model_dump()
    settings = request.settings.model_dump() if request.settings else {}
    return sim_engine.configure(aircraft, env, settings, session.id)

@router.post("/pause")
def pause_simulation(db=Depends(get_db)):
    result = sim_engine.pause()
    if sim_engine.session_id and sim_engine.state:
        Repository(db).finish_session(sim_engine.session_id, sim_engine.state.total_time, "paused")
    return result

@router.post("/resume")
def resume_simulation(db=Depends(get_db)):
    if not sim_engine.started:
        raise HTTPException(409, "No simulation has been started")
    repo = Repository(db)
    session = repo.create_session(sim_engine.aircraft.get("id"), sim_engine.aircraft["name"])
    sim_engine.session_id = session.id
    sim_engine.state.total_time = 0.0
    return sim_engine.resume()

@router.post("/reset")
def reset_simulation(db=Depends(get_db)):
    if not sim_engine.started:
        raise HTTPException(409, "No simulation has been started")
    repo = Repository(db)
    if sim_engine.session_id and sim_engine.state:
        repo.finish_session(sim_engine.session_id, sim_engine.state.total_time, "reset")
    session = repo.create_session(sim_engine.aircraft.get("id"), sim_engine.aircraft["name"])
    result = sim_engine.reset()
    sim_engine.session_id = session.id
    return result

@router.post("/stop")
def stop_simulation(db=Depends(get_db)):
    if sim_engine.recorder.active:
        raise HTTPException(409, "Stop the active recording before ending the flight")
    if sim_engine.session_id and sim_engine.state:
        Repository(db).finish_session(sim_engine.session_id, sim_engine.state.total_time, "completed")
    return sim_engine.stop_session()

@router.get("/state")
def simulation_state():
    return sim_engine.snapshot()

@router.post("/controls")
def update_controls(controls: Controls):
    if not sim_engine.started:
        raise HTTPException(409, "Start a flight before sending controls")
    return sim_engine.set_controls(controls.model_dump(exclude_unset=True))

@router.post("/controls/center")
def center_controls():
    if not sim_engine.started:
        raise HTTPException(409, "No active simulation")
    return sim_engine.center_controls()

@router.put("/environment")
def update_environment(environment: Environment):
    if not sim_engine.started:
        raise HTTPException(409, "No active simulation")
    return sim_engine.set_environment(environment.model_dump())

@router.put("/settings")
def update_settings(settings: SimulationSettings):
    return sim_engine.configure_runtime(settings.time_step, settings.speed)

@router.post("/settings/runtime")
def runtime_settings(data: dict):
    try:
        return sim_engine.configure_runtime(data.get("time_step"), data.get("speed"))
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@router.post("/replay/{recording_id}")
def replay(recording_id: int, request: ReplayRequest, db=Depends(get_db)):
    from app.services.recording_service import RecordingService
    data = RecordingService(Repository(db), sim_engine).get(recording_id)
    return {"recording_id": recording_id, "name": data["name"], "aircraft": data["aircraft"],
            "frames": data["frames"], "playing": request.playing, "speed": request.speed,
            "position": request.position, "duration": data["duration"]}