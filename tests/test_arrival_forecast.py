from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from src.cmd_office.ArrivalForecast import ArrivalForecast


class TestArrivalForecast(TestCase):
    def test_driving_time_changes_with_departure(self):
        target = datetime(2099, 12, 2, 8, 30, tzinfo=ZoneInfo("Asia/Colombo"))
        routes = Mock()
        routes.durations.side_effect = [[3600], [3000], [3000]]
        forecast = ArrivalForecast(routes, (6.915811, 79.863764), target)
        land = dict(row=0, column=1, lat=6.93, lng=79.88)
        sea = dict(row=0, column=-1, lat=6.92, lng=79.70)
        forecast.populate([land, sea])
        self.assertEqual(sea["status"], "offshore")
        self.assertIsNone(sea["duration_seconds"])
        self.assertEqual(land["status"], "estimated")
        self.assertEqual(land["duration_seconds"], 3000)
        self.assertEqual(land["arrival_error_seconds"], -60)
        self.assertEqual(
            land["departure"], (target - timedelta(minutes=51)).isoformat()
        )
        for call in routes.durations.call_args_list:
            self.assertEqual(call.args[0], [land])

    def test_flags_unresolved_arrival(self):
        target = datetime(2099, 12, 2, 8, 30, tzinfo=ZoneInfo("Asia/Colombo"))
        forecast = ArrivalForecast(Mock(), (6.915811, 79.863764), target)
        cell = dict(row=1, column=1)
        forecast.record(cell, target - timedelta(minutes=20), 1800)
        self.assertEqual(cell["status"], "outside_tolerance")
        self.assertEqual(cell["arrival_error_seconds"], 600)
