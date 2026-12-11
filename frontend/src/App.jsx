import { useState } from "react";
import RouteForm from "./components/RouteForm";
import RouteList from "./components/RouteList";
import MapView from "./components/MapView";
import { planRoute } from "./api";
import { LEVELS, LEVEL_COLORS, formatEta } from "./risk";

export default function App() {
  const [result, setResult] = useState(null);
  const [selected, setSelected] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [hour, setHour] = useState(0);
  const [showHeat, setShowHeat] = useState(true);

  const handleSubmit = async (payload) => {
    setLoading(true);
    setError("");
    try {
      const data = await planRoute(payload);
      setResult(data);
      setSelected(data.recommended_index);
      setHour(0);
    } catch (e) {
      setError(e.message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  const forecastTime = result
    ? formatEta(new Date(new Date(result.departure).getTime() + hour * 3600 * 1000).toISOString())
    : "";

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>Weather-Aware Truck Routing</h1>
        <p className="tagline">Pick the safest route for the load and the forecast.</p>
        <RouteForm onSubmit={handleSubmit} loading={loading} />
        {error && <div className="error">{error}</div>}
        {result && (
          <>
            <RouteList routes={result.routes} selected={selected} onSelect={setSelected} />
            <Legend />
          </>
        )}
      </aside>

      <main className="content">
        {result ? (
          <>
            <MapView
              routes={result.routes}
              selected={selected}
              heatmap={result.heatmap}
              hour={hour}
              showHeat={showHeat}
            />
            <div className="heatmap-controls">
              <label className="toggle">
                <input type="checkbox" checked={showHeat} onChange={(e) => setShowHeat(e.target.checked)} />
                Weather heatmap
              </label>
              <input
                type="range"
                min="0"
                max="48"
                value={hour}
                onChange={(e) => setHour(Number(e.target.value))}
              />
              <span className="hour-label">
                +{hour}h · {forecastTime}
              </span>
            </div>
          </>
        ) : (
          <div className="placeholder">
            <p>Enter a trip to see routes, checkpoints and the weather corridor.</p>
          </div>
        )}
      </main>
    </div>
  );
}

function Legend() {
  return (
    <div className="legend">
      {LEVELS.map((level) => (
        <span key={level} className="legend-item">
          <span className="swatch" style={{ background: LEVEL_COLORS[level] }} />
          {level}
        </span>
      ))}
    </div>
  );
}
