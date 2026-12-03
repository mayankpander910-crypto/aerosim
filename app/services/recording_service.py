import json
import time
import uuid
from pathlib import Path
import numpy as np
from fastapi import HTTPException
from app.config import RECORDING_DIR

class RecordingService:
    def __init__(self, repo, engine):
        self.repo = repo
        self.engine = engine

    @staticmethod
    def summarize(samples):
        if not samples:
            return {"duration": 0, "distance": 0, "max_altitude": 0, "max_airspeed": 0,
                    "max_load_factor": 0, "stall_samples": 0, "fuel_used": 0}
        duration = max(0, samples[-1]["time"]-samples[0]["time"])
        speeds = np.array([s.get("ground_speed", 0) for s in samples])
        times = np.array([s.get("time", 0) for s in samples])
        distance = float(np.trapezoid(speeds, times)) if len(samples) > 1 else 0.0
        return {
            "duration": duration,
            "distance": distance,
            "max_altitude": max(s["position"]["altitude"] for s in samples),
            "min_altitude": min(s["position"]["altitude"] for s in samples),
            "max_airspeed": max(s.get("airspeed", 0) for s in samples),
            "max_ground_speed": max(s.get("ground_speed", 0) for s in samples),
            "max_load_factor": max(s.get("load_factor", 0) for s in samples),
            "min_load_factor": min(s.get("load_factor", 0) for s in samples),
            "max_angle_of_attack": max(s.get("angle_of_attack", 0) for s in samples),
            "stall_samples": sum(1 for s in samples if s.get("stalled")),
            "fuel_used": max(0, samples[0].get("fuel_kg", 0)-samples[-1].get("fuel_kg", 0)),
            "sample_count": len(samples),
        }

    def start(self, name=None, interval=0.1):
        if not self.engine.started:
            raise HTTPException(409, "Start a flight before recording")
        aircraft = self.engine.aircraft
        status = self.engine.recorder.start(name or f"{aircraft['name']} flight", interval)
        self.engine.recorder.capture(self.engine.snapshot())
        return status

    def stop(self):
        payload = self.engine.recorder.stop()
        if payload is None:
            raise HTTPException(409, "No active recording")
        samples = payload["samples"]
        if not samples:
            raise HTTPException(422, "Recording contains no telemetry samples")
        summary = self.summarize(samples)
        filename = f"flight_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}.json"
        path = RECORDING_DIR / filename
        aircraft = self.engine.aircraft
        document = {"format": "AeroSim Flight Recording 1.0", "name": payload["name"],
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "aircraft": aircraft, "sample_interval": payload["interval"],
                    "summary": summary, "frames": samples}
        path.write_text(json.dumps(document, separators=(",", ":")))
        row = self.repo.create_recording(name=payload["name"], aircraft_id=aircraft.get("id"),
                                         aircraft_name=aircraft["name"], duration=summary["duration"],
                                         sample_count=len(samples), sample_interval=payload["interval"],
                                         file_path=str(path), summary=json.dumps(summary))
        return self.serialize(row)

    @staticmethod
    def serialize(row, include_path=False):
        result = {"id": row.id, "name": row.name, "aircraft_id": row.aircraft_id,
                  "aircraft_name": row.aircraft_name,
                  "created_at": row.created_at.isoformat() if row.created_at else None,
                  "duration": row.duration, "sample_count": row.sample_count,
                  "sample_interval": row.sample_interval, "summary": json.loads(row.summary or "{}")}
        if include_path:
            result["file_path"] = row.file_path
        return result

    def get(self, recording_id, include_frames=True, max_points=None):
        row = self.repo.get_recording(recording_id)
        if not row:
            raise HTTPException(404, "Flight recording not found")
        path = Path(row.file_path)
        if not path.exists():
            raise HTTPException(410, "Recording data file is missing")
        data = json.loads(path.read_text())
        if max_points and len(data["frames"]) > max_points:
            step = int(np.ceil(len(data["frames"])/max_points))
            data["frames"] = data["frames"][::step]
        result = self.serialize(row)
        result["aircraft"] = data.get("aircraft")
        if include_frames:
            result["frames"] = data["frames"]
        return result

    def delete(self, recording_id):
        row = self.repo.delete_recording(recording_id)
        if not row:
            raise HTTPException(404, "Flight recording not found")
        path = Path(row.file_path)
        if path.exists():
            path.unlink()
        return {"deleted": True, "id": recording_id}

    def csv(self, recording_id):
        data = self.get(recording_id)
        fields = ["time", "airspeed", "ground_speed", "altitude", "vertical_speed", "heading",
                  "roll", "pitch", "yaw", "angle_of_attack", "sideslip", "lift", "drag", "thrust",
                  "load_factor", "throttle", "elevator", "aileron", "rudder", "flaps", "density"]
        lines = [",".join(fields)]
        for f in data["frames"]:
            values = {"time": f["time"], "airspeed": f.get("airspeed"),
                      "ground_speed": f.get("ground_speed"),
                      "altitude": f["position"]["altitude"], "vertical_speed": f.get("vertical_speed"),
                      "heading": f.get("heading"), "roll": f["attitude"]["roll"],
                      "pitch": f["attitude"]["pitch"], "yaw": f["attitude"]["yaw"],
                      "angle_of_attack": f.get("angle_of_attack"), "sideslip": f.get("sideslip"),
                      "lift": f.get("lift"), "drag": f.get("drag"), "thrust": f.get("thrust"),
                      "load_factor": f.get("load_factor"), "throttle": f["controls"]["throttle"],
                      "elevator": f["controls"]["elevator"], "aileron": f["controls"]["aileron"],
                      "rudder": f["controls"]["rudder"], "flaps": f["controls"]["flaps"],
                      "density": f.get("density")}
            lines.append(",".join("" if values[k] is None else f"{values[k]:.8g}" if isinstance(values[k], (float, int)) else str(values[k]) for k in fields))
        return "\n".join(lines)+"\n"