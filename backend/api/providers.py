from concurrent.futures import ThreadPoolExecutor

import requests

HEADERS = {"User-Agent": "weather-truck-router/1.0"}
TIMEOUT = 25
MS_TO_MPH = 2.23694
MM_TO_INCH = 1 / 25.4
SNOW_LIQUID_RATIO = 7  # inches of snow per inch of liquid-equivalent precipitation


class ProviderError(Exception):
    pass


def geocode(query, limit=1):
    items = _geocode_open_meteo(query, limit)
    if not items:
        items = _geocode_nominatim(query, limit)
    if not items:
        raise ProviderError(f"Could not find a location for '{query}'.")
    return items if limit > 1 else items[0]


def _geocode_open_meteo(query, limit):
    name = query.split(",")[0].strip() or query
    try:
        r = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": name, "count": limit, "language": "en", "format": "json"},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        results = r.json().get("results") or []
    except requests.RequestException:
        return []
    return [
        {
            "label": ", ".join(
                p for p in [item.get("name"), item.get("admin1"), item.get("country_code")] if p
            ),
            "lat": float(item["latitude"]),
            "lon": float(item["longitude"]),
        }
        for item in results
    ]


def _geocode_nominatim(query, limit):
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": limit, "addressdetails": 0},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        results = r.json()
    except requests.RequestException:
        return []
    return [
        {
            "label": item["display_name"],
            "lat": float(item["lat"]),
            "lon": float(item["lon"]),
        }
        for item in results
    ]


def routes(origin, destination, count=3):
    coords = f"{origin['lon']},{origin['lat']};{destination['lon']},{destination['lat']}"
    r = requests.get(
        f"https://router.project-osrm.org/route/v1/driving/{coords}",
        params={
            "alternatives": count,
            "overview": "full",
            "geometries": "geojson",
            "annotations": "distance,duration",
        },
        headers=HEADERS,
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    data = r.json()
    if data.get("code") != "Ok" or not data.get("routes"):
        raise ProviderError("No driving route found between those points.")
    return data["routes"]


def weather(points, forecast_days):
    # Open-Meteo batches every point into one call but is rate-limited per IP;
    # on a shared cloud IP that quota can be exhausted, so fall back to MET Norway.
    try:
        return _weather_open_meteo(points, forecast_days)
    except ProviderError:
        return _weather_metno(points)


def _weather_open_meteo(points, forecast_days):
    lats = ",".join(f"{lat:.4f}" for lat, lon in points)
    lons = ",".join(f"{lon:.4f}" for lat, lon in points)
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lats,
            "longitude": lons,
            "hourly": "wind_speed_10m,rain,snowfall,precipitation,temperature_2m",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "temperature_unit": "fahrenheit",
            "timezone": "UTC",
            "forecast_days": forecast_days,
        },
        headers=HEADERS,
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        reason = ""
        try:
            reason = r.json().get("reason", "")
        except ValueError:
            reason = r.text[:200]
        raise ProviderError(f"weather {r.status_code}: {reason}")
    data = r.json()
    # Open-Meteo returns a list when several locations are requested, an object for one.
    return data if isinstance(data, list) else [data]


def _weather_metno(points):
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(_metno_point, points))
    if any(r is None for r in results):
        raise ProviderError("The weather service was unavailable.")
    return results


def _metno_point(point):
    lat, lon = point
    try:
        r = requests.get(
            "https://api.met.no/weatherapi/locationforecast/2.0/compact",
            params={"lat": round(lat, 4), "lon": round(lon, 4)},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        series = r.json()["properties"]["timeseries"]
    except (requests.RequestException, KeyError, ValueError):
        return None

    times, wind, rain, snow, temp = [], [], [], [], []
    for entry in series:
        hourly = entry.get("data", {}).get("next_1_hours")
        if not hourly:
            continue  # keep only hourly-resolution steps
        instant = entry["data"]["instant"]["details"]
        precip_in = hourly["details"].get("precipitation_amount", 0.0) * MM_TO_INCH
        air_c = instant.get("air_temperature", 10.0)
        times.append(entry["time"].rstrip("Z"))
        wind.append(instant.get("wind_speed", 0.0) * MS_TO_MPH)
        if air_c <= 0.5:
            snow.append(precip_in * SNOW_LIQUID_RATIO)
            rain.append(0.0)
        else:
            rain.append(precip_in)
            snow.append(0.0)
        temp.append(air_c)

    return {
        "hourly": {
            "time": times,
            "wind_speed_10m": wind,
            "rain": rain,
            "snowfall": snow,
            "temperature_2m": temp,
        }
    }
