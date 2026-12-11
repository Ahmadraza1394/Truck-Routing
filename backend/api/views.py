import json
from datetime import datetime, timedelta, timezone

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from . import providers, risk, routing


def health(request):
    return JsonResponse({"status": "ok", "service": "weather-truck-router"})


def geocode_suggest(request):
    q = request.GET.get("q", "").strip()
    if len(q) < 3:
        return JsonResponse({"results": []})
    try:
        results = providers.geocode(q, limit=5)
    except Exception:
        return JsonResponse({"results": []})
    return JsonResponse({"results": results})


@csrf_exempt
def plan_route(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        body = json.loads(request.body or "{}")
        origin_q = body["origin"].strip()
        dest_q = body["destination"].strip()
        load_lb = float(body["load_weight"])
        interval = float(body.get("interval_miles", 25))
        departure = _parse_departure(body["departure"])
    except (KeyError, ValueError, TypeError):
        return JsonResponse({"error": "Please fill in all fields correctly."}, status=400)

    try:
        origin = providers.geocode(origin_q)
        destination = providers.geocode(dest_q)
        raw_routes = providers.routes(origin, destination, count=3)
    except providers.ProviderError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception:
        return JsonResponse({"error": "A routing or geocoding service was unavailable. Try again."}, status=502)

    sampled = [routing.sample_checkpoints(r, interval) for r in raw_routes[:3]]

    # One weather request covering every checkpoint on every route.
    points = [(c["lat"], c["lon"]) for s in sampled for c in s["checkpoints"]]
    max_eta = max((c["eta_offset_sec"] for s in sampled for c in s["checkpoints"]), default=0)
    days = _forecast_days(departure, max_eta)

    try:
        forecasts = providers.weather(points, days)
    except providers.ProviderError as exc:
        return JsonResponse({"error": str(exc), "points": len(points), "days": days}, status=502)
    except Exception as exc:
        return JsonResponse({"error": f"weather call failed: {type(exc).__name__}: {exc}"}, status=502)

    idx = 0
    routes_out = []
    for i, s in enumerate(sampled):
        enriched = []
        for c in s["checkpoints"]:
            wind, rain, snow = _weather_at(forecasts[idx], departure + timedelta(seconds=c["eta_offset_sec"]))
            idx += 1
            level, parts = risk.classify(wind, rain, snow, load_lb)
            eta = departure + timedelta(seconds=c["eta_offset_sec"])
            enriched.append(
                {
                    "lat": c["lat"],
                    "lon": c["lon"],
                    "dist_miles": c["dist_miles"],
                    "eta": eta.isoformat(),
                    "wind_mph": round(wind, 1),
                    "rain_in": round(rain, 2),
                    "snow_in": round(snow, 2),
                    "level": level,
                    "parts": parts,
                }
            )
        routes_out.append(_summarize(i, s, enriched))

    best = _rank(routes_out)
    routes_out[best]["recommended"] = True

    heatmap = _build_heatmap(raw_routes[best], departure)

    return JsonResponse(
        {
            "origin": origin,
            "destination": destination,
            "departure": departure.isoformat(),
            "recommended_index": best,
            "routes": routes_out,
            "heatmap": heatmap,
        }
    )


def _parse_departure(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _forecast_days(departure, max_eta_sec):
    midnight = departure.replace(hour=0, minute=0, second=0, microsecond=0)
    latest = departure + timedelta(seconds=max(max_eta_sec, 48 * 3600))
    hours = (latest - midnight).total_seconds() / 3600
    days = int(hours // 24) + 2
    for allowed in (3, 7, 14, 16):
        if days <= allowed:
            return allowed
    return 16


def _weather_at(forecast, when):
    hourly = forecast["hourly"]
    times = hourly["time"]
    t0 = datetime.fromisoformat(times[0]).replace(tzinfo=timezone.utc)
    index = round((when - t0).total_seconds() / 3600)
    index = max(0, min(len(times) - 1, index))

    def val(key):
        series = hourly.get(key) or []
        v = series[index] if index < len(series) else None
        return float(v) if v is not None else 0.0

    return val("wind_speed_10m"), val("rain"), val("snowfall")


def _summarize(index, sampled, checkpoints):
    total = sampled["total_miles"] or 1
    miles_by_level = {name: 0.0 for name in risk.LEVELS}
    weighted_score = 0.0

    for i, c in enumerate(checkpoints):
        if i + 1 < len(checkpoints):
            seg = checkpoints[i + 1]["dist_miles"] - c["dist_miles"]
        else:
            seg = 0.0
        miles_by_level[c["level"]] += seg
        weighted_score += risk.score(c["level"]) * seg

    return {
        "index": index,
        "geometry": sampled["geometry"],
        "total_miles": sampled["total_miles"],
        "duration_min": round(sampled["total_duration_sec"] / 60),
        "checkpoints": checkpoints,
        "miles_by_level": {k: round(v, 1) for k, v in miles_by_level.items()},
        "avg_risk": round(weighted_score / total, 2),
        "recommended": False,
    }


def _rank(routes_out):
    def key(r):
        m = r["miles_by_level"]
        return (
            m["No Travel"],
            m["Severe"],
            m["High"],
            r["avg_risk"],
            r["duration_min"],
        )

    best = min(range(len(routes_out)), key=lambda i: key(routes_out[i]))
    return best


def _build_heatmap(route, departure):
    points = routing.corridor_points(route)
    coords = [(lat, lon) for lat, lon in points]
    days = _forecast_days(departure, 0)
    forecasts = providers.weather(coords, days)

    hours = list(range(0, 49))
    grid = []
    for p, forecast in zip(points, forecasts):
        hourly = forecast["hourly"]
        times = hourly["time"]
        t0 = datetime.fromisoformat(times[0]).replace(tzinfo=timezone.utc)
        base = round((departure - t0).total_seconds() / 3600)
        series = []
        for h in hours:
            idx = max(0, min(len(times) - 1, base + h))
            wind = _num(hourly.get("wind_speed_10m"), idx)
            rain = _num(hourly.get("rain"), idx)
            snow = _num(hourly.get("snowfall"), idx)
            level = max(
                risk.wind_level(wind), risk.rain_level(rain), risk.snow_level(snow),
                key=risk.score,
            )
            series.append(round(risk.score(level) / 4, 2))
        grid.append({"lat": p[0], "lon": p[1], "intensity": series})

    return {"hours": hours, "points": grid}


def _num(series, index):
    if not series or index >= len(series):
        return 0.0
    v = series[index]
    return float(v) if v is not None else 0.0
