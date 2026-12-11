import { useEffect, useMemo } from "react";
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet.heat";
import { LEVEL_COLORS, formatEta } from "../risk";

function FitBounds({ route }) {
  const map = useMap();
  useEffect(() => {
    if (route?.geometry?.length) {
      map.fitBounds(route.geometry, { padding: [30, 30] });
    }
  }, [route, map]);
  return null;
}

function HeatLayer({ heatmap, hour, visible }) {
  const map = useMap();
  useEffect(() => {
    if (!heatmap || !visible) return undefined;
    const points = heatmap.points.map((p) => [p.lat, p.lon, p.intensity[hour] ?? 0]);
    const layer = L.heatLayer(points, {
      radius: 32,
      blur: 22,
      max: 1,
      minOpacity: 0.35,
      gradient: {
        0.2: "#2e9e5b",
        0.4: "#e4b60a",
        0.65: "#e8730c",
        0.9: "#d92b2b",
        1.0: "#7a1fa2",
      },
    });
    layer.addTo(map);
    return () => map.removeLayer(layer);
  }, [heatmap, hour, visible, map]);
  return null;
}

export default function MapView({ routes, selected, heatmap, hour, showHeat }) {
  const center = useMemo(() => {
    const r = routes.find((x) => x.index === selected) || routes[0];
    const mid = r.geometry[Math.floor(r.geometry.length / 2)];
    return mid || [39.5, -105];
  }, [routes, selected]);

  const selectedRoute = routes.find((r) => r.index === selected);

  return (
    <MapContainer center={center} zoom={6} className="map" scrollWheelZoom>
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; OpenStreetMap contributors'
      />

      {routes.map((route) => (
        <Polyline
          key={route.index}
          positions={route.geometry}
          pathOptions={{
            color: route.index === selected ? "#1d4ed8" : "#9aa7bd",
            weight: route.index === selected ? 5 : 3,
            opacity: route.index === selected ? 0.9 : 0.5,
          }}
        />
      ))}

      {selectedRoute?.checkpoints.map((c, i) => (
        <CircleMarker
          key={i}
          center={[c.lat, c.lon]}
          radius={6}
          pathOptions={{
            color: "#222",
            weight: 1,
            fillColor: LEVEL_COLORS[c.level],
            fillOpacity: 0.95,
          }}
        >
          <Popup>
            <div className="popup">
              <strong>{c.dist_miles} mi · {c.level}</strong>
              <div>ETA {formatEta(c.eta)}</div>
              <div>Wind {c.wind_mph} mph</div>
              <div>Rain {c.rain_in} in/hr</div>
              <div>Snow {c.snow_in} in/hr</div>
            </div>
          </Popup>
        </CircleMarker>
      ))}

      <HeatLayer heatmap={heatmap} hour={hour} visible={showHeat} />
      <FitBounds route={selectedRoute} />
    </MapContainer>
  );
}
