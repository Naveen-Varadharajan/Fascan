import os
from pathlib import Path
import cv2
import numpy as np
from huggingface_hub import hf_hub_download

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
YUNET_PATH = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
SFACE_PATH = MODELS_DIR / "face_recognition_sface_2021dec.onnx"
DATABASE = str(BASE_DIR / "Database" / "face_database.pkl")
REGISTRATION_FILE = BASE_DIR / "Sheets" / "registration.xlsx"
ATTENDANCE_FILE = BASE_DIR / "Sheets" / "attendance.xlsx"
DATASET_DIR = BASE_DIR / "dataset"

MODELS = [
    ("opencv/face_detection_yunet", "face_detection_yunet_2023mar.onnx"),
    ("opencv/face_recognition_sface", "face_recognition_sface_2021dec.onnx"),
]


def _cv_path(path):
    try:
        return os.path.relpath(path, Path.cwd())
    except ValueError:
        return str(path)


def read_image(path):
    p = Path(path)
    if not p.is_file():
        return None
    data = np.fromfile(str(p), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None


def write_image(path, image):
    p = Path(path)
    ok, buf = cv2.imencode(p.suffix or ".png", image)
    if not ok:
        raise ValueError(f"Failed to encode image: {p}")
    buf.tofile(str(p))


def load_models():
    detector = cv2.FaceDetectorYN.create(_cv_path(YUNET_PATH), "", (320, 320), 0.8, 0.3, 5000)
    recognizer = cv2.FaceRecognizerSF.create(_cv_path(SFACE_PATH), "")
    return detector, recognizer


def detect_faces(detector, image):
    detector.setInputSize((image.shape[1], image.shape[0]))
    _, faces = detector.detect(image)
    return faces


def extract_feature(recognizer, image, face):
    aligned = recognizer.alignCrop(image, face)
    return recognizer.feature(aligned)


if __name__ == "__main__":
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    for repo_id, filename in MODELS:
        path = hf_hub_download(repo_id=repo_id, filename=filename, local_dir=str(MODELS_DIR))
        print("Downloaded:", path)
