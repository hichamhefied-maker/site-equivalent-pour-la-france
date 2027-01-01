"""Lambert-93 (EPSG:2154) projection + point-in-polygon, pure python."""
import math

A = 6378137.0
E2 = 0.00669438002290
E = math.sqrt(E2)
LAT0, LON0 = math.radians(46.5), math.radians(3.0)
LAT1, LAT2 = math.radians(44.0), math.radians(49.0)
X0, Y0 = 700000.0, 6600000.0

def _m(lat):  # m(lat)
    s = math.sin(lat)
    return math.cos(lat) / math.sqrt(1 - E2 * s * s)

def _t(lat):
    s = math.sin(lat)
    return math.tan(math.pi / 4 - lat / 2) / ((1 - E * s) / (1 + E * s)) ** (E / 2)

_n = math.log(_m(LAT1) / _m(LAT2)) / math.log(_t(LAT1) / _t(LAT2))
_F = _m(LAT1) / (_n * _t(LAT1) ** _n)
_rho0 = A * _F * _t(LAT0) ** _n

def to_l93(lon, lat):
    la, lo = math.radians(lat), math.radians(lon)
    rho = A * _F * _t(la) ** _n
    th = _n * (lo - LON0)
    return X0 + rho * math.sin(th), Y0 + _rho0 - rho * math.cos(th)

def from_l93(x, y):
    xp, yp = x - X0, _rho0 - (y - Y0)
    rho = math.copysign(math.hypot(xp, yp), _n)
    th = math.atan2(xp, yp)
    t = (rho / (A * _F)) ** (1 / _n)
    chi = math.pi / 2 - 2 * math.atan(t)
    la = chi
    for _ in range(8):
        s = math.sin(la)
        la = math.pi / 2 - 2 * math.atan(t * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    return math.degrees(LON0 + th / _n), math.degrees(la)

def rings_of(geom):
    """GeoJSON Polygon/MultiPolygon -> list of (outer, [holes])."""
    t = geom["type"]; c = geom["coordinates"]
    polys = [c] if t == "Polygon" else c
    out = []
    for p in polys:
        out.append((p[0], p[1:]))
    return out

def ring_bbox(r):
    xs = [p[0] for p in r]; ys = [p[1] for p in r]
    return min(xs), min(ys), max(xs), max(ys)

def in_ring(x, y, r):
    inside = False
    n = len(r)
    j = n - 1
    for i in range(n):
        xi, yi = r[i][0], r[i][1]
        xj, yj = r[j][0], r[j][1]
        if (yi > y) != (yj > y):
            if x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
        j = i
    return inside
