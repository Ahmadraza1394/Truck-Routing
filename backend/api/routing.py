METERS_PER_MILE = 1609.344


def _cumulative(route):
    coords = route["geometry"]["coordinates"]
    seg_dist = []
    seg_dur = []
    for leg in route["legs"]:
        ann = leg.get("annotation", {})
        seg_dist.extend(ann.get("distance", []))
        seg_dur.extend(ann.get("duration", []))

    cum_dist = [0.0]
    cum_dur = [0.0]
    for i in range(len(coords) - 1):
        d = seg_dist[i] if i < len(seg_dist) else 0.0
        t = seg_dur[i] if i < len(seg_dur) else 0.0
        cum_dist.append(cum_dist[-1] + d)
        cum_dur.append(cum_dur[-1] + t)
    return coords, cum_dist, cum_dur


def _interpolate(coords, cum_dist, cum_dur, target_m):
    if target_m <= 0:
        lon, lat = coords[0]
        return lat, lon, cum_dur[0]
    if target_m >= cum_dist[-1]:
        lon, lat = coords[-1]
        return lat, lon, cum_dur[-1]
    for i in range(1, len(cum_dist)):
        if cum_dist[i] >= target_m:
            span = cum_dist[i] - cum_dist[i - 1]
            frac = (target_m - cum_dist[i - 1]) / span if span else 0.0
            lon0, lat0 = coords[i - 1]
            lon1, lat1 = coords[i]
            lat = lat0 + (lat1 - lat0) * frac
            lon = lon0 + (lon1 - lon0) * frac
            dur = cum_dur[i - 1] + (cum_dur[i] - cum_dur[i - 1]) * frac
            return lat, lon, dur
    lon, lat = coords[-1]
    return lat, lon, cum_dur[-1]


def sample_checkpoints(route, interval_miles):
    coords, cum_dist, cum_dur = _cumulative(route)
    total_m = cum_dist[-1]
    total_miles = total_m / METERS_PER_MILE

    targets = []
    d = 0.0
    while d < total_miles:
        targets.append(d)
        d += interval_miles
    targets.append(total_miles)

    checkpoints = []
    for miles in targets:
        lat, lon, eta = _interpolate(coords, cum_dist, cum_dur, miles * METERS_PER_MILE)
        checkpoints.append(
            {
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "dist_miles": round(miles, 1),
                "eta_offset_sec": eta,
            }
        )

    line = [[round(lat, 5), round(lon, 5)] for lon, lat in coords]
    return {
        "geometry": line,
        "total_miles": round(total_miles, 1),
        "total_duration_sec": cum_dur[-1],
        "checkpoints": checkpoints,
    }


def corridor_points(route, max_points=18):
    coords = route["geometry"]["coordinates"]
    if len(coords) <= max_points:
        step = 1
    else:
        step = len(coords) // max_points
    points = [[lat, lon] for lon, lat in coords[::step]]
    last = coords[-1]
    if points[-1] != [last[1], last[0]]:
        points.append([last[1], last[0]])
    return points
