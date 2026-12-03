from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from app.database.connection import get_db
from app.database.repository import Repository
from app.simulation.engine import sim_engine
from app.services.recording_service import RecordingService
from app.services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["Reports"])

@router.get("/{recording_id}")
def get_report(recording_id: int, db=Depends(get_db)):
    try:
        path = ReportService(RecordingService(Repository(db), sim_engine)).generate_pdf(recording_id)
        return FileResponse(path, media_type="application/pdf", filename=f"AeroSim_Flight_Report_{recording_id}.pdf")
    except ValueError as exc:
        raise HTTPException(422, str(exc))