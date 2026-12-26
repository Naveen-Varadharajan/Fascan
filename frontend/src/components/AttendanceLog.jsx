import { useEffect, useState } from "react";

export default function AttendanceLog({ refreshKey }) {
  const [records, setRecords] = useState([]);
  const [dateFilter, setDateFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);

  const fetchRecords = async () => {
    setLoading(true);
    try {
      const qs = dateFilter ? `?date=${encodeURIComponent(dateFilter)}` : "";
      const res = await fetch(`/api/attendance${qs}`);
      const data = await res.json();
      setRecords(data.records || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecords();
  }, [dateFilter, refreshKey]);

  const filtered = records.filter((r) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return String(r.Name).toLowerCase().includes(q) || String(r.ID).toLowerCase().includes(q);
  });

  return (
    <div className="card">
      <div className="toolbar">
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", alignItems: "center" }}>
          <input
            className="input"
            type="text"
            placeholder="Search ID or Name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <input
            className="input"
            type="date"
            value={dateFilter}
            onChange={(e) => setDateFilter(e.target.value)}
          />
          {dateFilter && (
            <button className="btn btn-secondary" onClick={() => setDateFilter("")}>
              Clear Date
            </button>
          )}
        </div>
        <button className="btn btn-secondary" onClick={fetchRecords} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Date</th>
              <th>Time</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan="5" style={{ textAlign: "center", color: "#64748b", padding: "24px" }}>
                  No attendance records found.
                </td>
              </tr>
            ) : (
              filtered.map((row, idx) => (
                <tr key={`${row.ID}-${row.Date}-${row.Time}-${idx}`}>
                  <td>{row.ID}</td>
                  <td style={{ fontWeight: 600 }}>{row.Name}</td>
                  <td>{row.Date}</td>
                  <td>{row.Time}</td>
                  <td>
                    <span className="badge badge-green">{row.Status}</span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
