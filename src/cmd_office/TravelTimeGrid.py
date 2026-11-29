import json
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from .ArrivalForecast import ArrivalForecast
from .PastDeparture import PastDeparture
from .GoogleRouteMatrix import GoogleRouteMatrix
from .LocationGrid import LocationGrid
from .TravelTimeCache import TravelTimeCache


class TravelTimeGrid:
    RADIUS = 30_000
    PRECISION = 1_000
    DATA_DIR = Path(__file__).resolve().parents[2] / "data"

    def __init__(
        self,
        latlng,
        *,
        radius=RADIUS,
        precision=PRECISION,
        timezone="Asia/Colombo",
        api_key=None,
    ):
        self.destination = tuple(latlng)
        self.grid = LocationGrid(self.destination, radius, precision)
        self.timezone = ZoneInfo(timezone)
        self.api_key = api_key

    def generate(self, data_dir=DATA_DIR):
        cache = TravelTimeCache(data_dir, self.grid, self.timezone)
        cached = cache.find()
        if cached is not None:
            return cached
        arrival = ArrivalForecast.next_arrival(datetime.now(self.timezone))
        cells = list(self.grid.centers())
        routes = GoogleRouteMatrix(self.api_key)
        try:
            ArrivalForecast(routes, self.destination, arrival).populate(cells)
        except PastDeparture:
            arrival += timedelta(weeks=1)
            cells = list(self.grid.centers())
            ArrivalForecast(routes, self.destination, arrival).populate(cells)
        lat, lng = self.destination
        dataset = dict(
            cache.metadata,
            target_arrival=arrival.isoformat(),
            arrival_tolerance_seconds=ArrivalForecast.TOLERANCE_SECONDS,
            cells=cells,
        )
        zone = self.timezone.key.replace("/", "-")
        filename = (
            f"drive_{lat}_{lng}_{self.grid.radius}m_{self.grid.precision}m_"
            f"arrive_{arrival:%Y%m%dT%H%M%z}_{zone}.json"
        )
        path = Path(data_dir) / filename
        self.save(dataset, path)
        return path

    @staticmethod
    def save(dataset, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode="w", dir=path.parent, delete=False, encoding="utf-8"
        ) as output:
            temporary = Path(output.name)
            try:
                json.dump(dataset, output, indent=2, allow_nan=False)
                output.write("\n")
                output.close()
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
