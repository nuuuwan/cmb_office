import json
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from src.cmd_office import TravelTimeGrid


class TestTravelTimeCache(TestCase):
    GRID_MODULE = import_module(TravelTimeGrid.__module__)

    def test_reuses_previous_wednesday_without_a_google_client(self):
        grid = TravelTimeGrid((7, 80), radius=50, precision=100)
        with TemporaryDirectory() as folder:
            with patch.object(
                self.GRID_MODULE, "GoogleRouteMatrix"
            ) as client:
                client.return_value.durations.return_value = [None]
                original = grid.generate(folder)
            data = json.loads(original.read_text())
            data["target_arrival"] = "2020-01-01T08:30:00+05:30"
            legacy = (
                Path(folder) / "drive_7_80_50m_100m_20200101T0800+0530.json"
            )
            original.rename(legacy)
            legacy.write_text(json.dumps(data))
            equivalent = TravelTimeGrid(
                (7.0, 80.0), radius=50.0, precision=100
            )
            with patch.object(
                self.GRID_MODULE, "GoogleRouteMatrix"
            ) as client:
                self.assertEqual(equivalent.generate(folder), legacy)
                client.assert_not_called()

    def test_misses_for_different_grid_destination_or_timezone(self):
        grids = [
            TravelTimeGrid((7, 80), radius=10, precision=100),
            TravelTimeGrid((7, 80), radius=11, precision=100),
            TravelTimeGrid((7, 80), radius=10, precision=101),
            TravelTimeGrid((8, 80), radius=10, precision=100),
            TravelTimeGrid(
                (7, 80), radius=10, precision=100, timezone="Asia/Kolkata"
            ),
        ]
        with TemporaryDirectory() as folder, patch.object(
            self.GRID_MODULE, "GoogleRouteMatrix"
        ) as client:
            client.return_value.durations.return_value = [0]
            paths = [g.generate(folder) for g in grids]
            self.assertEqual(len(set(paths)), len(grids))
            self.assertEqual([g.generate(folder) for g in grids], paths)
            self.assertEqual(client.call_count, len(grids))
