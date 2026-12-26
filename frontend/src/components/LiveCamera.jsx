import { useEffect, useRef, useState } from "react";

export default function LiveCamera({ onAttendanceUpdated }) {
  const videoRef = useRef(null);
  const overlayRef = useRef(null);
  const captureRef = useRef(null);
  const timerRef = useRef(null);
  const inFlightRef = useRef(false);

  const [running, setRunning] = useState(false);
  const [faces, setFaces] = useState([]);
  const [error, setError] = useState("");

  const stopCamera = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    const stream = videoRef.current?.srcObject;
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      videoRef.current.srcObject = null;
    }
    const ctx = overlayRef.current?.getContext("2d");
    if (ctx && overlayRef.current) {
      ctx.clearRect(0, 0, overlayRef.current.width, overlayRef.current.height);
    }
    setRunning(false);
    setFaces([]);
  };

  const drawBoxes = (detected, width, height) => {
    const canvas = overlayRef.current;
    if (!canvas) return;
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, width, height);

    detected.forEach((item) => {
      const [x, y, w, h] = item.box;
      const color = item.matched ? "#16a34a" : "#dc2626";
      const label = item.matched
        ? `${item.name} | ${item.status} (${item.score})`
        : "Can't find you";

      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(x, y, w, h);

      ctx.font = "bold 16px Inter, sans-serif";
      const textWidth = ctx.measureText(label).width;
      const labelY = Math.max(y - 28, 4);
      ctx.fillStyle = color;
      ctx.fillRect(x, labelY, textWidth + 14, 24);
      ctx.fillStyle = "#ffffff";
      ctx.fillText(label, x + 7, labelY + 17);
    });
  };

  const processFrame = async () => {
    const video = videoRef.current;
    if (!video || video.readyState < 2 || inFlightRef.current) return;

    inFlightRef.current = true;
    try {
      const capture = captureRef.current || document.createElement("canvas");
      captureRef.current = capture;
      capture.width = video.videoWidth;
      capture.height = video.videoHeight;
      capture.getContext("2d").drawImage(video, 0, 0);

      const image = capture.toDataURL("image/jpeg", 0.8);
      const res = await fetch("/api/recognize-frame", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || "Recognition failed");
        return;
      }

      setError("");
      setFaces(data.faces || []);
      drawBoxes(data.faces || [], video.videoWidth, video.videoHeight);

      if ((data.faces || []).some((f) => f.status === "Attendance Marked")) {
        onAttendanceUpdated?.();
      }
    } catch {
      setError("Cannot reach Flask backend on port 5000.");
    } finally {
      inFlightRef.current = false;
    }
  };

  const startCamera = async () => {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      videoRef.current.srcObject = stream;
      await videoRef.current.play();
      setRunning(true);
      timerRef.current = setInterval(processFrame, 650);
    } catch {
      setError("Webcam access denied or camera not available.");
    }
  };

  useEffect(() => () => stopCamera(), []);

  return (
    <div className="camera-grid">
      <div className="card">
        <div className="toolbar">
          <strong>Live Webcam Recognition</strong>
          {running ? (
            <button className="btn btn-danger" onClick={stopCamera}>
              Stop Camera
            </button>
          ) : (
            <button className="btn btn-primary" onClick={startCamera}>
              Start Camera
            </button>
          )}
        </div>

        <div className="video-stage">
          <video ref={videoRef} muted playsInline />
          <canvas ref={overlayRef} />
          {!running && (
            <div className="video-placeholder">
              Click <strong>Start Camera</strong> to detect faces and mark daily attendance.
            </div>
          )}
        </div>

        {error && <div className="alert alert-error">{error}</div>}
      </div>

      <div className="card">
        <div className="toolbar">
          <strong>Detected Faces</strong>
          <span className="badge badge-blue">{faces.length} in frame</span>
        </div>

        {faces.length === 0 ? (
          <p style={{ color: "#64748b", fontSize: "0.9rem" }}>
            {running ? "Scanning frame for faces..." : "Camera is idle."}
          </p>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            {faces.map((f, idx) => (
              <div
                key={idx}
                style={{
                  border: "1px solid #e2e8f0",
                  borderRadius: "8px",
                  padding: "10px 12px",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <div>
                  <div style={{ fontWeight: 600 }}>{f.name}</div>
                  <div style={{ fontSize: "0.8rem", color: "#64748b" }}>
                    Cosine score: {f.score}
                  </div>
                </div>
                <span
                  className={`badge ${
                    f.matched
                      ? f.status === "Attendance Marked"
                        ? "badge-green"
                        : "badge-blue"
                      : "badge-red"
                  }`}
                >
                  {f.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
