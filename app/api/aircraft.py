from fastapi import APIRouter, Depends, HTTPException
from app.database.connection import get_db
from app.database.repository import Repository
from app.services.aircraft_service import AircraftService
from app.data_seed import default_aircraft

router = APIRouter(prefix="/api/aircraft", tags=["Aircraft"])

def service(db=Depends(get_db)):
    return AircraftService(Repository(db))

@router.get("")
def list_aircraft(svc: AircraftService = Depends(service)):
    return svc.list()

@router.post("", status_code=201)
def create_aircraft(data: dict, svc: AircraftService = Depends(service)):
    return svc.create(data)

@router.get("/{aircraft_id}")
def get_aircraft(aircraft_id: int, svc: AircraftService = Depends(service)):
    return svc.get(aircraft_id)

@router.put("/{aircraft_id}")
def update_aircraft(aircraft_id: int, data: dict, svc: AircraftService = Depends(service)):
    return svc.update(aircraft_id, data)

@router.delete("/{aircraft_id}")
def delete_aircraft(aircraft_id: int, svc: AircraftService = Depends(service)):
    svc.delete(aircraft_id)
    return {"deleted": True, "id": aircraft_id}

@router.post("/{aircraft_id}/duplicate", status_code=201)
def duplicate_aircraft(aircraft_id: int, svc: AircraftService = Depends(service)):
    return svc.duplicate(aircraft_id)

@router.post("/{aircraft_id}/restore")
def restore_aircraft(aircraft_id: int, svc: AircraftService = Depends(service)):
    item = svc.get(aircraft_id)
    original = next((x for x in default_aircraft() if x["name"] == item["name"] or
                     (item["name"].startswith(x["name"] + " Copy") and x["category"] == item["category"]) or
                     (item.get("is_default") and x["category"] == item["category"])), None)
    if not original:
        raise HTTPException(409, "No factory profile matches this custom aircraft")
    original = dict(original)
    original["name"] = item["name"]
    return svc.update(aircraft_id, original)


@router.get("/{aircraft_id}/envelope")
def aircraft_envelope(aircraft_id: int, load_factor: float = 1.0, svc: AircraftService = Depends(service)):
    from app.physics.flight_envelope import envelope_curve
    aircraft = svc.get(aircraft_id)
    if not 0.2 <= load_factor <= 8:
        raise HTTPException(422, "Load factor must be between 0.2 and 8")
    return envelope_curve(aircraft, load_factor=load_factor)