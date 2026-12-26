import base64
from datetime import datetime
from pathlib import Path
import re
import sys
import threading
import cv2
import numpy as np
import pandas as pd
import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.attendance import mark_attendance, read_attendance
from backend.recognize import THRESHOLD, load_database, recognize
from backend.register_faces import build_database
from backend.setup_models import (
    BASE_DIR,
    DATABASE,
    DATASET_DIR,
    REGISTRATION_FILE,
    detect_faces,
    extract_feature,
    load_models,
    read_image,
    write_image,
)

FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
app = FastAPI(title="Fascan API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

model_lock = threading.Lock()
detector, recognizer = load_models()


class FrameRequest(BaseModel):
    image: str


@app.exception_handler(HTTPException)
async def http_exception_handler(_, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail, "detail": exc.detail})


def get_database():
    return load_database() if Path(DATABASE).exists() else []


def safe_name(value: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return cleaned or fallback


@app.get("/api/health")
def health():
    db = get_database()
    att = read_attendance()
    today = datetime.now().strftime("%Y-%m-%d")
    today_count = int((att["Date"].astype(str).str[:10] == today).sum()) if not att.empty else 0
    return {
        "status": "ok",
        "registered_count": len(db),
        "today_count": today_count,
        "total_records": len(att),
        "threshold": THRESHOLD,
    }


@app.get("/api/registered")
def list_registered():
    df = (
        pd.read_excel(REGISTRATION_FILE)
        if REGISTRATION_FILE.exists()
        else pd.DataFrame(columns=["ID", "Name", "Photo"])
    )
    db_ids = {str(p["ID"]) for p in get_database()}
    people = []
    for _, row in df.iterrows():
        photo_rel = str(row["Photo"]).replace("\\", "/")
        people.append({
            "id": str(row["ID"]),
            "name": str(row["Name"]),
            "photo": photo_rel,
            "photo_url": f"/api/photo/{Path(photo_rel).name}",
            "indexed": str(row["ID"]) in db_ids,
        })
    return {"people": people}


@app.get("/api/photo/{filename}")
def serve_photo(filename: str):
    target = (DATASET_DIR / Path(filename).name).resolve()
    if not target.is_file() or target.parent != DATASET_DIR.resolve():
        raise HTTPException(status_code=404, detail="Photo not found")
    return FileResponse(target)


@app.get("/api/attendance")
def get_attendance(date: str = ""):
    df = read_attendance()
    date_filter = date.strip()
    if not df.empty:
        df["ID"] = df["ID"].astype(str)
        df["Date"] = df["Date"].astype(str).str[:10]
        if date_filter:
            df = df[df["Date"] == date_filter]
        records = df.iloc[::-1].to_dict(orient="records")
    else:
        records = []
    return {"records": records}


@app.post("/api/recognize-frame")
def recognize_frame(payload: FrameRequest):
    image_data = payload.image.strip()
    if not image_data:
        raise HTTPException(status_code=400, detail="Missing image payload")

    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    raw = np.frombuffer(base64.b64decode(image_data), dtype=np.uint8)
    frame = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid image frame")

    db = get_database()
    if not db:
        raise HTTPException(status_code=400, detail="Face database is empty. Register faces first.")

    results = []
    with model_lock:
        faces = detect_faces(detector, frame)
        if faces is not None:
            for face in faces:
                x, y, w, h = [int(v) for v in face[:4]]
                feature = extract_feature(recognizer, frame, face)
                person, score = recognize(feature, db, recognizer)
                if person:
                    status = mark_attendance(person["ID"], person["Name"])
                    results.append({
                        "box": [x, y, w, h],
                        "matched": True,
                        "id": person["ID"],
                        "name": person["Name"],
                        "score": round(score, 3),
                        "status": status,
                    })
                else:
                    results.append({
                        "box": [x, y, w, h],
                        "matched": False,
                        "id": None,
                        "name": "Can't find you",
                        "score": round(score, 3),
                        "status": "Unknown",
                    })

    return {"faces": results}


@app.post("/api/register")
async def register_person(
    id: str = Form(...),
    name: str = Form(...),
    photo: UploadFile | None = File(default=None),
    snapshot: str = Form(default=""),
):
    person_id = id.strip()
    person_name = name.strip()
    if not person_id or not person_name:
        raise HTTPException(status_code=400, detail="ID and Name are required")

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    stem = safe_name(person_name, f"person_{person_id}")

    if photo and photo.filename:
        ext = Path(photo.filename).suffix or ".png"
        target_path = DATASET_DIR / f"{stem}{ext}"
        target_path.write_bytes(await photo.read())
    elif snapshot.strip():
        encoded = snapshot.split(",", 1)[1] if "," in snapshot else snapshot
        raw = np.frombuffer(base64.b64decode(encoded), dtype=np.uint8)
        img = cv2.imdecode(raw, cv2.IMREAD_COLOR)
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid webcam snapshot")
        target_path = DATASET_DIR / f"{stem}.png"
        write_image(target_path, img)
    else:
        raise HTTPException(status_code=400, detail="Please upload a photo or capture from webcam")

    image = read_image(target_path)
    if image is None:
        raise HTTPException(status_code=400, detail="Unable to read saved image")

    with model_lock:
        faces = detect_faces(detector, image)
    if faces is None or len(faces) == 0:
        target_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="No face detected in the provided photo")

    rel_photo = f"dataset/{target_path.name}"
    df = (
        pd.read_excel(REGISTRATION_FILE)
        if REGISTRATION_FILE.exists()
        else pd.DataFrame(columns=["ID", "Name", "Photo"])
    )
    df = df[df["ID"].astype(str) != person_id]
    df.loc[len(df)] = [int(person_id) if person_id.isdigit() else person_id, person_name, rel_photo]
    REGISTRATION_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(REGISTRATION_FILE, index=False)

    with model_lock:
        registered = build_database()

    return {"message": f"Registered {person_name}", "total_registered": len(registered)}


@app.post("/api/rebuild-db")
def rebuild_db():
    with model_lock:
        registered = build_database()
    return {"message": "Database rebuilt", "total_registered": len(registered)}


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_index():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        target = (FRONTEND_DIST / full_path).resolve()
        if full_path and target.is_file() and str(target).startswith(str(FRONTEND_DIST.resolve())):
            return FileResponse(target)
        return FileResponse(FRONTEND_DIST / "index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5000)
