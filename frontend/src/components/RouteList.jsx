import { LEVELS, LEVEL_COLORS, formatDuration } from "../risk";

export default function RouteList({ routes, selected, onSelect }) {
  return (
    <div className="route-list">
      {routes.map((route) => {
        const active = route.index === selected;
        return (
          <div
            key={route.index}
            className={`route-card ${active ? "active" : ""}`}
            onClick={() => onSelect(route.index)}
          >
            <div className="route-card-head">
              <strong>Route {route.index + 1}</strong>
              {route.recommended && <span className="badge">Recommended</span>}
            </div>
            <div className="route-stats">
              <span>{route.total_miles} mi</span>
              <span>{formatDuration(route.duration_min)}</span>
              <span>avg risk {route.avg_risk}</span>
            </div>
            <div className="risk-bar">
              {LEVELS.map((level) => {
                const miles = route.miles_by_level[level] || 0;
                if (!miles) return null;
                const pct = (miles / route.total_miles) * 100;
                return (
                  <div
                    key={level}
                    className="risk-bar-seg"
                    style={{ width: `${pct}%`, background: LEVEL_COLORS[level] }}
                    title={`${level}: ${miles} mi`}
                  />
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}
