import { useEffect, useState } from "react";

export default function RegisteredFaces({ onUpdated }) {
  const [people, setPeople] = useState([]);
  const [personId, setPersonId] = useState("");
  const [name, setName] = useState("");
  const [photo, setPhoto] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const loadPeople = async () => {
    const res = await fetch("/api/registered");
    const data = await res.json();
    setPeople(data.people || []);
  };

  useEffect(() => {
    loadPeople();
  }, []);

  const handleRegister = async (e) => {
    e.preventDefault();
    if (!personId.trim() || !name.trim() || !photo) {
      setMessage({ type: "error", text: "Provide ID, Name, and a face photo." });
      return;
    }

    setBusy(true);
    setMessage(null);
    try {
      const form = new FormData();
      form.append("id", personId.trim());
      form.append("name", name.trim());
      form.append("photo", photo);

      const res = await fetch("/api/register", { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) {
        setMessage({ type: "error", text: data.error || "Registration failed" });
        return;
      }

      setPersonId("");
      setName("");
      setPhoto(null);
      e.target.reset();
      setMessage({ type: "ok", text: data.message });
      await loadPeople();
      onUpdated?.();
    } catch {
      setMessage({ type: "error", text: "Backend connection failed." });
    } finally {
      setBusy(false);
    }
  };

  const handleRebuild = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const res = await fetch("/api/rebuild-db", { method: "POST" });
      const data = await res.json();
      setMessage({
        type: res.ok ? "ok" : "error",
        text: data.message || data.error || "Done",
      });
      await loadPeople();
      onUpdated?.();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <div className="card">
        <div className="toolbar">
          <strong>Register New Person</strong>
          <button className="btn btn-secondary" onClick={handleRebuild} disabled={busy}>
            Rebuild Embeddings
          </button>
        </div>

        <form className="form-row" onSubmit={handleRegister}>
          <label className="field">
            ID
            <input
              className="input"
              type="text"
              placeholder="e.g. 4"
              value={personId}
              onChange={(e) => setPersonId(e.target.value)}
            />
          </label>
          <label className="field">
            Name
            <input
              className="input"
              type="text"
              placeholder="Full name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
          <label className="field">
            Face Photo
            <input
              className="input"
              type="file"
              accept="image/*"
              onChange={(e) => setPhoto(e.target.files?.[0] || null)}
            />
          </label>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? "Processing..." : "Register Face"}
          </button>
        </form>

        {message && (
          <div className={`alert ${message.type === "ok" ? "alert-ok" : "alert-error"}`}>
            {message.text}
          </div>
        )}
      </div>

      <div className="card">
        <strong>Enrolled Dataset ({people.length})</strong>
        <div className="faces-grid">
          {people.map((person) => (
            <div className="face-card" key={`${person.id}-${person.name}`}>
              <img src={person.photo_url} alt={person.name} />
              <div className="face-card-body">
                <h4>{person.name}</h4>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontSize: "0.82rem", color: "#64748b" }}>ID: {person.id}</span>
                  <span className={`badge ${person.indexed ? "badge-green" : "badge-red"}`}>
                    {person.indexed ? "Indexed" : "Missing"}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
