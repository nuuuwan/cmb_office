from collections import defaultdict
from datetime import datetime, timedelta
from math import ceil

from .ColomboLand import ColomboLand
from .PastDeparture import PastDeparture


class ArrivalForecast:
    TOLERANCE_SECONDS = 120
    MAX_ROUNDS = 5

    def __init__(self, routes, destination, arrival):
        self.routes = routes
        self.destination = destination
        self.arrival = arrival
        self.land = ColomboLand()
        self.samples = defaultdict(dict)

    def populate(self, cells):
        groups = defaultdict(list)
        for cell in cells:
            cell.update(
                duration_seconds=None, departure=None, predicted_arrival=None
            )
            if self.land.offshore(cell):
                cell["status"] = "offshore"
            else:
                cell["status"] = "no_route_or_traffic"
                groups[self.arrival].append(cell)
        for _ in range(self.MAX_ROUNDS):
            if not groups:
                break
            groups = self.refine(groups)

    def refine(self, groups):
        pending = defaultdict(list)
        for departure, cells in groups.items():
            times = self.durations(cells, departure)
            for cell, seconds in zip(cells, times):
                if seconds is not None:
                    next_time = self.record(cell, departure, seconds)
                    if next_time is not None:
                        pending[next_time].append(cell)
        return pending

    def durations(self, cells, departure):
        if departure <= datetime.now(self.arrival.tzinfo):
            raise PastDeparture("The required departure has passed")
        return self.routes.durations(cells, self.destination, departure)

    def record(self, cell, departure, seconds):
        eta = departure + timedelta(seconds=seconds)
        error = (eta - self.arrival).total_seconds()
        on_time = -self.TOLERANCE_SECONDS <= error <= 0
        if on_time or abs(error) < abs(
            cell.get("arrival_error_seconds", float("inf"))
        ):
            cell.update(
                duration_seconds=seconds,
                departure=departure.isoformat(),
                predicted_arrival=eta.isoformat(),
                arrival_error_seconds=error,
                status="estimated" if on_time else "outside_tolerance",
            )
        if on_time:
            return None
        samples = self.samples[(cell["row"], cell["column"])]
        samples[departure] = error
        guess = self.arrival - timedelta(minutes=ceil((seconds + 30) / 60))
        return self.untried_departure(samples, guess)

    @staticmethod
    def untried_departure(samples, guess):
        if guess not in samples:
            return guess
        early = [t for t, error in samples.items() if error < 0]
        late = [t for t, error in samples.items() if error > 0]
        if early and late:
            midpoint = (max(early) + (min(late) - max(early)) / 2).replace(
                microsecond=0
            )
            if midpoint not in samples:
                return midpoint
        return None

    @classmethod
    def next_arrival(cls, now):
        days = (2 - now.weekday()) % 7
        morning = now.replace(hour=8, minute=30, second=0, microsecond=0)
        arrival = morning + timedelta(days=days)
        if arrival <= now:
            arrival += timedelta(weeks=1)
        return arrival
