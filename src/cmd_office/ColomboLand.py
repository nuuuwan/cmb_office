import json
from pathlib import Path


class ColomboLand:
    def __init__(self):
        path = Path(__file__).with_name("colombo_land.json")
        data = json.loads(path.read_text())
        self.bounds = data["bounds"]
        self.rings = data["rings"]

    def offshore(self, cell):
        x, y = cell["lng"], cell["lat"]
        west, south, east, north = self.bounds
        if not (west < x < east and south < y < north):
            return False
        return not any(self.contains(ring, x, y) for ring in self.rings)

    @staticmethod
    def contains(ring, x, y):
        inside = False
        for (ax, ay), (bx, by) in zip(ring, ring[1:]):
            if (ay > y) != (by > y):
                crossing = ax + (bx - ax) * (y - ay) / (by - ay)
                if x < crossing:
                    inside = not inside
        return inside
