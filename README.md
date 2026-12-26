# Fascan

**Fascan** is a real-time face recognition and daily attendance logging system powered by **OpenCV YuNet + SFace**, **FastAPI**, **React (Vite)**, and **Excel**.

## Features

- **Face Detection & Alignment:** OpenCV `FaceDetectorYN` (`face_detection_yunet_2023mar.onnx`)
- **Face Recognition:** OpenCV `FaceRecognizerSF` (`face_recognition_sface_2021dec.onnx`, 128-D cosine similarity, threshold `0.363`)
- **Web Dashboard (React + Vite):**
  - **Live Camera:** Browser webcam feed with live bounding boxes, cosine scores, and status badges
  - **Attendance Log:** Searchable and date-filterable records from `Sheets/attendance.xlsx`
  - **Registered Faces:** Photo gallery from `Sheets/registration.xlsx`, new-person upload, and embedding rebuild
- **FastAPI Backend:** REST API + automatic Swagger docs at `/docs`, also serves the built React app
- **Duplicate Prevention:** Logs at most one `Present` entry per `ID` per calendar date (`YYYY-MM-DD`)

## Project Structure

```text
Fascan/
├── backend/
│   ├── __init__.py
│   ├── app.py              # FastAPI server & static React serving
│   ├── attendance.py       # Daily Excel attendance logger
│   ├── main.py             # CLI pipeline runner
│   ├── recognize.py        # CLI OpenCV webcam recognizer
│   ├── register_faces.py   # Embedding builder -> Database/face_database.pkl
│   ├── setup_models.py     # Shared paths, OpenCV helpers & ONNX downloader
│   └── test_dataset.py     # Registration sheet & image integrity check
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AttendanceLog.jsx
│   │   │   ├── LiveCamera.jsx
│   │   │   └── RegisteredFaces.jsx
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── Database/               # Serialized face_database.pkl embeddings
├── dataset/                # Enrolled face portraits
├── Documentation/          # Technical Word documentation
├── models/                 # YuNet & SFace ONNX weights
├── Sheets/                 # registration.xlsx & attendance.xlsx
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## Setup

### 1. Python Backend

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Download the ONNX models into `models/`:

```powershell
python -m backend.setup_models
```

### 2. React Frontend

```powershell
cd frontend
npm install
npm run build
cd ..
```

## Where to Place Sheets & Photos

All Excel spreadsheets live in the **`Sheets/`** directory, and face portraits live in **`dataset/`**:

1. **Registration Sheet — `Sheets/registration.xlsx`**
   - Place your enrollment workbook at **`Sheets/registration.xlsx`**.
   - Must contain exact column headers: `ID`, `Name`, `Photo`.
   - Store portrait images in **`dataset/`** and reference them with relative paths in the `Photo` column:

   | ID | Name | Photo |
   | :--- | :--- | :--- |
   | `1` | `Alice` | `dataset/alice.png` |
   | `2` | `Bob` | `dataset/bob.jpeg` |

   - You can also register new people directly from the **Registered Faces** tab in the React UI, which saves the uploaded photo to `dataset/` and updates `Sheets/registration.xlsx` automatically.

2. **Attendance Sheet — `Sheets/attendance.xlsx`**
   - Attendance logs are written to **`Sheets/attendance.xlsx`** with columns `ID`, `Name`, `Date`, `Time`, `Status`.
   - `Sheets/attendance.xlsx` is excluded by `.gitignore` so runtime logs are not committed. If it does not exist on a fresh clone, **Fascan creates it automatically** the first time a face is recognized (or you can place an existing `attendance.xlsx` inside `Sheets/`).

## Usage

### Prepare Dataset

After placing `Sheets/registration.xlsx` and photos in `dataset/`, validate the images and build `Database/face_database.pkl`:

```powershell
python -m backend.test_dataset
python -m backend.register_faces
```

### Run Web App (FastAPI + React)

**Single server (serves built React app + API):**

```powershell
python -m backend.app
```

Open `http://127.0.0.1:5000` (UI) or `http://127.0.0.1:5000/docs` (Swagger API docs).

**Development mode (Vite hot reload + FastAPI):**

```powershell
# Terminal 1
python -m backend.app

# Terminal 2
cd frontend
npm run dev
```

Open `http://localhost:5173`.

### Run CLI Mode (OpenCV Window)

```powershell
python -m backend.recognize
# Or run all CLI stages sequentially:
python -m backend.main
```

Press `q` in the OpenCV window to quit.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status, registered count, today's count, threshold |
| `GET` | `/api/registered` | List enrolled people from `Sheets/registration.xlsx` |
| `GET` | `/api/photo/{filename}` | Serve enrolled photo from `dataset/` |
| `GET` | `/api/attendance` | List attendance records (optional `?date=YYYY-MM-DD`) |
| `POST` | `/api/recognize-frame` | Detect & match faces from base64 JPEG frame |
| `POST` | `/api/register` | Register a new person (`id`, `name`, `photo` or `snapshot`) |
| `POST` | `/api/rebuild-db` | Rebuild `Database/face_database.pkl` |

## License

[MIT](LICENSE)
