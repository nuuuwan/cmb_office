import json
from datetime import datetime, time
from pathlib import Path


class TravelTimeCache:
    def __init__(self, folder, grid, timezone):
        self.folder = Path(folder)
        self.grid = grid
        self.metadata = {
            "destination": {"lat": grid.latitude, "lng": grid.longitude},
            "timezone": timezone.key,
            "travel_mode": "DRIVE",
            "radius_meters": grid.radius,
            "precision_meters": grid.precision,
        }

    def find(self):
        matches = []
        for path in self.folder.glob("drive_*.json"):
            arrival = self.saved_arrival(path)
            if arrival is not None:
                matches.append((arrival, path))
        return max(matches)[1] if matches else None

    def saved_arrival(self, path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return self.matching_arrival(data)
        except (KeyError, TypeError, ValueError):
            return None

    def matching_arrival(self, data):
        if not self.matches_metadata(data):
            return None
        arrival = datetime.fromisoformat(data["target_arrival"])
        slot = (arrival.weekday(), arrival.time())
        if (
            arrival.tzinfo
            and slot == (2, time(8, 30))
            and self.complete(data["cells"])
        ):
            return arrival
        return None

    def matches_metadata(self, data):
        return isinstance(data, dict) and all(
            data.get(k) == v for k, v in self.metadata.items()
        )

    def complete(self, cells):
        expected = {(c["row"], c["column"]) for c in self.grid.centers()}
        actual = {
            (c["row"], c["column"])
            for c in cells
            if {
                "lat",
                "lng",
                "duration_seconds",
                "departure",
                "predicted_arrival",
                "status",
            }.issubset(c)
        }
        return len(cells) == len(expected) and actual == expected
