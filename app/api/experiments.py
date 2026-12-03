import json
from fastapi import APIRouter, Depends, HTTPException
from app.database.connection import get_db
from app.database.repository import Repository
from app.schemas.simulation import ExperimentRequest
from app.services.experiment_service import ExperimentService

router = APIRouter(prefix="/api/experiments", tags=["Experiments"])

@router.get("")
def list_experiments(db=Depends(get_db)):
    rows = Repository(db).list_experiments()
    return [{"id": r.id, "name": r.name, "kind": r.kind, "created_at": r.created_at.isoformat(),
             "config": json.loads(r.config), "results": json.loads(r.results or "{}")} for r in rows]

@router.post("", status_code=201)
def create_experiment(request: ExperimentRequest, db=Depends(get_db)):
    try:
        return ExperimentService(Repository(db)).run(request)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@router.post("/run", status_code=201)
def run_experiment(request: ExperimentRequest, db=Depends(get_db)):
    try:
        return ExperimentService(Repository(db)).run(request)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

@router.get("/{experiment_id}")
def get_experiment(experiment_id: int, db=Depends(get_db)):
    row = Repository(db).get_experiment(experiment_id)
    if not row:
        raise HTTPException(404, "Experiment not found")
    return {"id": row.id, "name": row.name, "kind": row.kind, "created_at": row.created_at.isoformat(),
            "config": json.loads(row.config), "results": json.loads(row.results or "{}")}