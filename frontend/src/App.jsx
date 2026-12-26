import { useEffect, useState } from "react";
import AttendanceLog from "./components/AttendanceLog.jsx";
import LiveCamera from "./components/LiveCamera.jsx";
import RegisteredFaces from "./components/RegisteredFaces.jsx";

export default function App() {
  const [tab, setTab] = useState("camera");
  const [stats, setStats] = useState({ registered_count: 0, today_count: 0, threshold: 0.363 });
  const [refreshKey, setRefreshKey] = useState(0);

  const loadHealth = async () => {
    try {
      const res = await fetch("/api/health");
      if (res.ok) setStats(await res.json());
    } catch {
      // Backend may still be starting
    }
  };

  useEffect(() => {
    loadHealth();
  }, [refreshKey]);

  const handleUpdated = () => setRefreshKey((k) => k + 1);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="title-group">
          <h1>Fascan</h1>
          <p>Face Attendance System &middot; YuNet + SFace recognition</p>
          <p>Build By Naveen Varadharajan</p>
        </div>

        <div className="stats-row">
          <div className="stat-pill">
            Registered<strong>{stats.registered_count}</strong>
          </div>
          <div className="stat-pill">
            Present Today<strong>{stats.today_count}</strong>
          </div>
          <div className="stat-pill">
            Threshold<strong>{stats.threshold}</strong>
          </div>
        </div>
      </header>

      <nav className="tabs">
        <button
          className={`tab-btn ${tab === "camera" ? "active" : ""}`}
          onClick={() => setTab("camera")}
        >
          Live Camera
        </button>
        <button
          className={`tab-btn ${tab === "attendance" ? "active" : ""}`}
          onClick={() => setTab("attendance")}
        >
          Attendance Log
        </button>
        <button
          className={`tab-btn ${tab === "faces" ? "active" : ""}`}
          onClick={() => setTab("faces")}
        >
          Registered Faces
        </button>
      </nav>

      {tab === "camera" && <LiveCamera onAttendanceUpdated={handleUpdated} />}
      {tab === "attendance" && <AttendanceLog refreshKey={refreshKey} />}
      {tab === "faces" && <RegisteredFaces onUpdated={handleUpdated} />}
    </div>
  );
}
