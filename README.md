# cmb_office

Estimate the Wednesday morning drive to an office from nearby neighborhoods.
Each square on the grid represents a starting point at its center. The default
grid uses 1 km squares within 30 km of the destination.

With a Google Maps key in `GOOGLE_MAPS_API_KEY` or `GMAPS_API_KEY`, run
this from the project directory to generate the grid for Colombo Town Hall.

```sh
PYTHONPATH=src python3 -c 'from cmd_office import TravelTimeGrid; print(TravelTimeGrid((6.915811, 79.863764)).generate())'
```

The JSON file in `data/` gives the predicted drive time in seconds from each
cell for an 8:30 a.m. Wednesday arrival in Colombo. Each estimate includes
the departure tested against Google's traffic forecast and the predicted arrival.
The planner adjusts departure times up to five times, aiming for 8:28–8:30 a.m.
It flags estimates outside that window. Offshore cells around Colombo and
cells without a driving forecast have a blank travel time. The class uses
Google Routes and falls back to Distance Matrix when Routes access is denied.
Pass `radius` and `precision` in meters to change the grid, or `timezone` to
use another destination's local time. Later runs reuse the most recent
complete Wednesday 8:30 a.m. arrival file for the same destination, grid, and timezone,
even in a later week. A cache hit needs no API key.

[View the Colombo Town Hall driving-time map](data/colombo_town_hall_drive_times.png).
