import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from app.config import BASE_DIR, APP_NAME, APP_VERSION
from app.data_seed import init_database
from app.simulation.engine import sim_engine
from app.simulation.worker import SimulationWorker
from app.database.connection import SessionLocal
from app.database.repository import Repository
from app.api import aircraft, simulation, telemetry, recordings, experiments, reports, settings

worker = SimulationWorker(sim_engine)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    worker.start()
    yield
    if sim_engine.recorder.active:
        sim_engine.recorder.stop()
    worker.stop()

app = FastAPI(title=APP_NAME, version=APP_VERSION,
              description="Educational six-degree-of-freedom aircraft physics and flight analysis studio.",
              lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for router in (aircraft.router, simulation.router, telemetry.router, recordings.router,
               experiments.router, reports.router, settings.router):
    app.include_router(router)

FRONTEND = BASE_DIR / "frontend"
app.mount("/static", StaticFiles(directory=FRONTEND / "static"), name="static")

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND / "templates" / "index.html")

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(FRONTEND / "static" / "assets" / "favicon.svg")

@app.websocket("/ws/flight")
async def flight_socket(websocket: WebSocket):
    await websocket.accept()
    async def sender():
        import time
        rate = 20
        last_rate_check = 0.0
        while True:
            if time.monotonic()-last_rate_check > 2.0:
                db = SessionLocal()
                try:
                    rate = Repository(db).get_settings().get("broadcast_rate", 20)
                finally:
                    db.close()
                last_rate_check = time.monotonic()
            state = sim_engine.snapshot()
            await websocket.send_json({"type": "state", "data": state})
            await asyncio.sleep(1/max(2, min(60, rate)))
    async def receiver():
        while True:
            message = await websocket.receive_json()
            if message.get("type") == "controls" and sim_engine.started:
                try:
                    sim_engine.set_controls(message.get("data", {}))
                except (ValueError, TypeError) as exc:
                    await websocket.send_json({"type": "error", "message": str(exc)})
            elif message.get("type") == "ping":
                await websocket.send_json({"type": "pong", "time": message.get("time")})
    tasks = [asyncio.create_task(sender()), asyncio.create_task(receiver())]
    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
        for task in done:
            try:
                task.result()
            except (WebSocketDisconnect, RuntimeError):
                pass
    except WebSocketDisconnect:
        pass
    finally:
        for task in tasks:
            task.cancel()

@app.get("/api/worker")
def worker_status():
    return worker.status()