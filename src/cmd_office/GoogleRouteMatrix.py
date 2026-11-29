import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .GoogleDistanceMatrix import GoogleDistanceMatrix


class GoogleRouteMatrix:
    URL = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
    BATCH_SIZE = 100

    def __init__(self, api_key=None):
        self.legacy = None
        self.api_key = (
            api_key
            or os.getenv("GOOGLE_MAPS_API_KEY")
            or os.getenv("GMAPS_API_KEY")
        )
        if not self.api_key:
            raise ValueError("Set GOOGLE_MAPS_API_KEY to a Routes API key")

    @staticmethod
    def waypoint(lat, lng):
        coords = {"latitude": lat, "longitude": lng}
        return {"waypoint": {"location": {"latLng": coords}}}

    def durations(self, cells, destination, departure):
        if self.legacy is not None:
            yield from self.legacy.durations(cells, destination, departure)
            return
        for start in range(0, len(cells), self.BATCH_SIZE):
            end = start + self.BATCH_SIZE
            batch = cells[start:end]
            payload = {
                "origins": [self.waypoint(c["lat"], c["lng"]) for c in batch],
                "destinations": [self.waypoint(*destination)],
                "travelMode": "DRIVE",
                "routingPreference": "TRAFFIC_AWARE_OPTIMAL",
                "departureTime": departure.isoformat(),
            }
            try:
                elements = self.request(payload)
            except PermissionError:
                self.legacy = GoogleDistanceMatrix(self.api_key)
                yield from self.legacy.durations(
                    cells[start:], destination, departure
                )
                return
            yield from self.ordered_durations(elements, len(batch))

    def request(self, payload):
        request = Request(
            self.URL,
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": self.api_key,
                "X-Goog-FieldMask": "originIndex,status,condition,duration",
            },
        )
        try:
            with urlopen(request, timeout=90) as response:
                return json.load(response)
        except HTTPError as error:
            detail = error.read().decode(errors="replace")
            if error.code == 403:
                raise PermissionError(detail) from error
            raise RuntimeError(f"Google Routes HTTP {error.code}: {detail}")

    @classmethod
    def ordered_durations(cls, elements, count):
        times = {}
        for element in elements:
            index = element.get("originIndex", 0)
            if index in times:
                raise RuntimeError("Google returned a duplicate origin")
            times[index] = cls.duration(element)
        if times.keys() != set(range(count)):
            raise RuntimeError("Google returned an incomplete route matrix")
        return [times[i] for i in range(count)]

    @staticmethod
    def duration(element):
        if element.get("condition") == "ROUTE_NOT_FOUND":
            return None
        if element.get("status", {}).get("code"):
            raise RuntimeError(f"Google route error: {element['status']}")
        if element.get("condition") != "ROUTE_EXISTS":
            raise RuntimeError(f"Unexpected Google route result: {element}")
        return float(element["duration"].removesuffix("s"))
