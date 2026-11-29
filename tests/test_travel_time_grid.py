import json
from datetime import datetime
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from src.cmd_office import TravelTimeGrid
from src.cmd_office.ArrivalForecast import ArrivalForecast
from src.cmd_office.GoogleRouteMatrix import GoogleRouteMatrix


class TestTravelTimeGrid(TestCase):
    def test_wednesday_cutoff(self):
        tz = ZoneInfo("Asia/Colombo")
        for hour, expected_day in ((7, 2), (8, 2), (9, 9)):
            now = datetime(2026, 12, 2, hour, tzinfo=tz)
            expected = datetime(2026, 12, expected_day, 8, 30, tzinfo=tz)
            self.assertEqual(ArrivalForecast.next_arrival(now), expected)

    def test_inbound_matrix_and_saved_grid(self):
        destination = (6.915811, 79.863764)
        grid = TravelTimeGrid(destination, radius=100, precision=100)
        elements = [
            {"originIndex": i, "condition": "ROUTE_EXISTS", "duration": "2s"}
            for i in (4, 3, 2, 1)
        ]
        elements.append({"condition": "ROUTE_NOT_FOUND"})
        with TemporaryDirectory() as folder:
            grid.api_key = "test"
            with patch.object(
                GoogleRouteMatrix,
                "request",
                side_effect=[elements, self.second_batch()],
            ) as request:
                data = json.loads(grid.generate(folder).read_text())
        cells = data["cells"]
        self.assertEqual(len(cells), 5)
        self.assertIsNone(cells[0]["duration_seconds"])
        self.assertEqual(cells[1]["duration_seconds"], 2)
        self.assertEqual((cells[2]["lat"], cells[2]["lng"]), destination)
        payload = request.call_args_list[0].args[0]
        self.assertEqual(payload["departureTime"], data["target_arrival"])
        self.assertEqual(payload["travelMode"], "DRIVE")
        self.assertEqual(
            payload["routingPreference"], "TRAFFIC_AWARE_OPTIMAL"
        )
        self.assertLess(cells[1]["departure"], data["target_arrival"])
        self.assertLessEqual(
            cells[1]["predicted_arrival"], data["target_arrival"]
        )
        waypoint = GoogleRouteMatrix.waypoint
        self.assertEqual(payload["destinations"], [waypoint(*destination)])
        self.assertEqual(
            payload["origins"], [waypoint(c["lat"], c["lng"]) for c in cells]
        )

    @staticmethod
    def second_batch():
        return [
            {"originIndex": i, "condition": "ROUTE_EXISTS", "duration": "2s"}
            for i in range(4)
        ]

    def test_missing_route_response(self):
        with self.assertRaisesRegex(RuntimeError, "incomplete"):
            GoogleRouteMatrix.ordered_durations([], 1)
