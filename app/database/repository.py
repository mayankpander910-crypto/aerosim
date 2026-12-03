import json
from sqlalchemy import select, func
from app.database.models import Aircraft, FlightSession, Recording, Experiment, Setting

class Repository:
    def __init__(self, db):
        self.db = db

    @staticmethod
    def _aircraft_dict(row):
        if not row:
            return None
        data = json.loads(row.config)
        data.update({"id": row.id, "is_default": row.is_default,
                     "created_at": row.created_at.isoformat() if row.created_at else None,
                     "updated_at": row.updated_at.isoformat() if row.updated_at else None})
        return data

    def list_aircraft(self):
        rows = self.db.scalars(select(Aircraft).order_by(Aircraft.is_default.desc(), Aircraft.id)).all()
        return [self._aircraft_dict(r) for r in rows]

    def get_aircraft(self, aircraft_id):
        return self._aircraft_dict(self.db.get(Aircraft, aircraft_id))

    def get_aircraft_by_name(self, name):
        return self.db.scalar(select(Aircraft).where(Aircraft.name == name))

    def create_aircraft(self, config, is_default=False):
        row = Aircraft(name=config["name"], category=config.get("category", "Custom"),
                       config=json.dumps(config), is_default=is_default)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return self._aircraft_dict(row)

    def update_aircraft(self, aircraft_id, config):
        row = self.db.get(Aircraft, aircraft_id)
        if not row:
            return None
        row.name = config["name"]
        row.category = config.get("category", "Custom")
        row.config = json.dumps(config)
        self.db.commit()
        self.db.refresh(row)
        return self._aircraft_dict(row)

    def delete_aircraft(self, aircraft_id):
        row = self.db.get(Aircraft, aircraft_id)
        if not row:
            return False
        self.db.delete(row)
        self.db.commit()
        return True

    def create_session(self, aircraft_id, aircraft_name):
        row = FlightSession(aircraft_id=aircraft_id, aircraft_name=aircraft_name)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def finish_session(self, session_id, duration, status="completed"):
        row = self.db.get(FlightSession, session_id)
        if row:
            row.duration = duration
            row.status = status
            row.ended_at = func.now()
            self.db.commit()
        return row

    def total_simulation_time(self):
        return float(self.db.scalar(select(func.coalesce(func.sum(FlightSession.duration), 0.0))) or 0.0)

    def recent_sessions(self, limit=5):
        return list(self.db.scalars(select(FlightSession).order_by(FlightSession.started_at.desc()).limit(limit)))

    def create_recording(self, **kwargs):
        row = Recording(**kwargs)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_recordings(self):
        return list(self.db.scalars(select(Recording).order_by(Recording.created_at.desc())).all())

    def get_recording(self, recording_id):
        return self.db.get(Recording, recording_id)

    def delete_recording(self, recording_id):
        row = self.db.get(Recording, recording_id)
        if not row:
            return None
        self.db.delete(row)
        self.db.commit()
        return row

    def create_experiment(self, name, kind, config, results):
        row = Experiment(name=name, kind=kind, config=json.dumps(config), results=json.dumps(results))
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_experiments(self, limit=100):
        return list(self.db.scalars(select(Experiment).order_by(Experiment.created_at.desc()).limit(limit)).all())

    def get_experiment(self, experiment_id):
        return self.db.get(Experiment, experiment_id)

    def get_settings(self):
        from app.config import DEFAULT_SETTINGS
        result = dict(DEFAULT_SETTINGS)
        for row in self.db.scalars(select(Setting)).all():
            try:
                result[row.key] = json.loads(row.value)
            except json.JSONDecodeError:
                result[row.key] = row.value
        return result

    def save_settings(self, values):
        for key, value in values.items():
            row = self.db.get(Setting, key)
            if row:
                row.value = json.dumps(value)
            else:
                self.db.add(Setting(key=key, value=json.dumps(value)))
        self.db.commit()
        return self.get_settings()