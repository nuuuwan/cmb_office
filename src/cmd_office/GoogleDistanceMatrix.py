import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen


class GoogleDistanceMatrix:
    URL = "https://maps.googleapis.com/maps/api/distancematrix/json"
    BATCH_SIZE = 25

    def __init__(self, api_key):
        self.api_key = api_key

    def durations(self, cells, destination, departure):
        for start in range(0, len(cells), self.BATCH_SIZE):
            end = start + self.BATCH_SIZE
            batch = cells[start:end]
            params = {
                "origins": "|".join(f"{c['lat']},{c['lng']}" for c in batch),
                "destinations": f"{destination[0]},{destination[1]}",
                "mode": "driving",
                "departure_time": int(departure.timestamp()),
                "traffic_model": "best_guess",
                "key": self.api_key,
            }
            rows = self.request(params)
            if len(rows) != len(batch):
                raise RuntimeError("Google returned an incomplete matrix")
            for row in rows:
                yield self.duration(row["elements"][0])

    def request(self, params):
        try:
            with urlopen(f"{self.URL}?{urlencode(params)}", timeout=90) as r:
                result = json.load(r)
        except HTTPError as error:
            raise RuntimeError(
                f"Google Distance Matrix HTTP {error.code}"
            ) from None
        if result["status"] != "OK":
            detail = result.get("error_message", result["status"])
            raise RuntimeError(f"Google Distance Matrix: {detail}")
        return result["rows"]

    @staticmethod
    def duration(element):
        if element["status"] in ("ZERO_RESULTS", "NOT_FOUND"):
            return None
        if element["status"] != "OK":
            raise RuntimeError(f"Google route error: {element['status']}")
        if element["duration"]["value"] == 0:
            return 0
        return element.get("duration_in_traffic", {}).get("value")
