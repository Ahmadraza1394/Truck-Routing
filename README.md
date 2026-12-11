# Weather-Aware Truck Routing

A web app that helps a truck driver pick the safest route based on weather, load weight and travel time.

The driver enters an origin, destination, departure time and load weight. The app pulls a few candidate routes, samples the weather along each one at the time the truck is expected to be there, scores the risk at every checkpoint, and recommends the safest route. Everything is shown on a map with a weather heatmap and a 0–48 hour forecast slider.

## Stack

- **Frontend:** React (Vite), Leaflet + React-Leaflet for the map, leaflet.heat for the heatmap
- **Backend:** Django, `requests` for outbound calls
- **External APIs (all free, no key needed):**
  - Geocoding — Nominatim (OpenStreetMap)
  - Routing + alternatives — OSRM
  - Weather forecast — Open-Meteo

## How it works

1. Geocode the origin and destination into coordinates.
2. Ask OSRM for up to 3 driving routes.
3. Place a checkpoint every 10 / 25 / 50 miles along each route (the driver picks the interval) and work out the arrival time at each one from the route's travel time.
4. Fetch the hourly forecast for every checkpoint **at its arrival time** (one batched request to Open-Meteo).
5. Classify each checkpoint using the risk rules below, then apply the load overrides.
6. Rank the routes and recommend the best one.

The whole weather/risk pipeline lives in the backend. The frontend just renders what it gets back.

## Risk rules

| Condition | Low | Moderate | High | Severe | No Travel |
|-----------|-----|----------|------|--------|-----------|
| Wind | <25 mph | 25–34 | 35–44 | 45–54 | ≥55 mph |
| Rain | <0.10 in/hr | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 |
| Snow | <0.5 in/hr | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 |

Load overrides:

- Wind ≥55 mph → No Travel for any load
- Wind 45–54 mph + load >30,000 lb → No Travel
- Wind 35–44 mph + load >40,000 lb → Severe

A checkpoint takes the worst of wind/rain/snow, then the load rule is applied.

Routes are ranked by: fewest No Travel miles → fewest Severe miles → fewest High miles → lowest average risk → shortest travel time.

## Running locally

You need Python 3.11+ and Node 18+. Run the backend and frontend in two terminals.

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
python manage.py runserver 8000
```

Check it at http://localhost:8000/ — you should see `{"status": "ok", ...}`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the printed URL (http://localhost:5173). In development the frontend proxies `/api` calls to the backend, so no extra config is needed.

## API

**POST** `/api/plan`

```json
{
  "origin": "Denver, CO",
  "destination": "Salt Lake City, UT",
  "departure": "2026-12-12T14:00",
  "load_weight": 35000,
  "interval_miles": 25
}
```

Returns the geocoded endpoints, each route with its checkpoints (risk level, ETA, wind/rain/snow), per-route mileage by risk level, the recommended route index, and the corridor heatmap data.

## Deployment

Frontend and backend are deployed separately.

- **Backend** runs on any host that supports Django (e.g. Render): build with `pip install -r requirements.txt`, start with `gunicorn config.wsgi`. Set `DEBUG=0`, `SECRET_KEY` and `ALLOWED_HOSTS`.
- **Frontend** builds to static files (`npm run build`) and can be hosted on Vercel/Netlify. Set `VITE_API_BASE` to the backend URL so the live site knows where to send API calls.

## Notes

- Departure time is treated as UTC for the forecast lookup.
- The public OSRM and Nominatim servers are rate-limited; occasional lookups may need a retry under heavy use.
