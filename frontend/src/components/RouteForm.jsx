import { useState } from "react";

function defaultDeparture() {
  const d = new Date();
  d.setMinutes(0, 0, 0);
  d.setHours(d.getHours() + 1);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function RouteForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    origin: "Denver, CO",
    destination: "Salt Lake City, UT",
    departure: defaultDeparture(),
    load_weight: 35000,
    interval_miles: 25,
  });

  const update = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const submit = (e) => {
    e.preventDefault();
    onSubmit({
      ...form,
      load_weight: Number(form.load_weight),
      interval_miles: Number(form.interval_miles),
    });
  };

  return (
    <form className="route-form" onSubmit={submit}>
      <label>
        Origin
        <input value={form.origin} onChange={update("origin")} required />
      </label>
      <label>
        Destination
        <input value={form.destination} onChange={update("destination")} required />
      </label>
      <label>
        Departure
        <input type="datetime-local" value={form.departure} onChange={update("departure")} required />
      </label>
      <label>
        Load weight (lb)
        <input type="number" min="0" step="500" value={form.load_weight} onChange={update("load_weight")} required />
      </label>
      <label>
        Sampling interval
        <select value={form.interval_miles} onChange={update("interval_miles")}>
          <option value={10}>Every 10 miles</option>
          <option value={25}>Every 25 miles</option>
          <option value={50}>Every 50 miles</option>
        </select>
      </label>
      <button type="submit" disabled={loading}>
        {loading ? "Planning…" : "Plan route"}
      </button>
    </form>
  );
}
