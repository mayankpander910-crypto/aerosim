from app.schemas.aircraft import AircraftConfig
from fastapi import HTTPException

class AircraftService:
    def __init__(self, repo):
        self.repo = repo

    def list(self):
        return self.repo.list_aircraft()

    def get(self, aircraft_id):
        item = self.repo.get_aircraft(aircraft_id)
        if not item:
            raise HTTPException(404, "Aircraft configuration not found")
        return item

    @staticmethod
    def clean_config(data):
        values = {k: v for k, v in data.items() if k not in ("id", "is_default", "created_at", "updated_at", "aspect_ratio")}
        try:
            return AircraftConfig.model_validate(values).model_dump()
        except Exception as exc:
            raise HTTPException(422, f"Invalid aircraft configuration: {exc}")

    def create(self, data):
        config = self.clean_config(data)
        if self.repo.get_aircraft_by_name(config["name"]):
            raise HTTPException(409, "An aircraft with this name already exists")
        return self.repo.create_aircraft(config)

    def update(self, aircraft_id, data):
        existing = self.repo.get_aircraft(aircraft_id)
        if not existing:
            raise HTTPException(404, "Aircraft configuration not found")
        config = self.clean_config(data)
        duplicate = self.repo.get_aircraft_by_name(config["name"])
        if duplicate and duplicate.id != aircraft_id:
            raise HTTPException(409, "An aircraft with this name already exists")
        return self.repo.update_aircraft(aircraft_id, config)

    def duplicate(self, aircraft_id):
        source = self.get(aircraft_id)
        config = self.clean_config(source)
        base = source["name"] + " Copy"
        config["name"] = base
        n = 2
        while self.repo.get_aircraft_by_name(config["name"]):
            config["name"] = f"{base} {n}"
            n += 1
        return self.repo.create_aircraft(config)

    def delete(self, aircraft_id):
        item = self.get(aircraft_id)
        if item.get("is_default"):
            raise HTTPException(409, "Default profiles cannot be deleted. Duplicate and modify a custom copy instead.")
        return self.repo.delete_aircraft(aircraft_id)