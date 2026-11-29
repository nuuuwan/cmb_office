import math


class LocationGrid:
    EARTH_RADIUS_METERS = 6_371_008.8

    def __init__(self, latlng, radius, precision):
        self.latitude, self.longitude = latlng
        if not -90 <= self.latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90")
        if not -180 <= self.longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180")
        if not 0 < radius < math.pi * self.EARTH_RADIUS_METERS:
            raise ValueError("Radius must be positive and below half a globe")
        if not 0 < precision < math.inf:
            raise ValueError("Precision must be a positive finite cell size")
        self.radius = radius
        self.precision = precision

    def centers(self):
        extent = math.floor(self.radius / self.precision)
        indices = range(-extent, extent + 1)
        for row in indices:
            for column in indices:
                east = column * self.precision
                north = row * self.precision
                if math.hypot(east, north) <= self.radius:
                    lat, lng = self.coordinates(east, north)
                    yield dict(row=row, column=column, lat=lat, lng=lng)

    def coordinates(self, east, north):
        distance = math.hypot(east, north)
        if not distance:
            return self.latitude, self.longitude
        angle = distance / self.EARTH_RADIUS_METERS
        lat = math.radians(self.latitude)
        radial = math.cos(angle)
        along = math.sin(angle) * north / distance
        across = math.sin(angle) * east / distance
        x = radial * math.cos(lat) - along * math.sin(lat)
        z = radial * math.sin(lat) + along * math.cos(lat)
        latitude = math.degrees(math.atan2(z, math.hypot(x, across)))
        longitude = self.longitude + math.degrees(math.atan2(across, x))
        return latitude, (longitude + 180) % 360 - 180
