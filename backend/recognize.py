from pathlib import Path
import pickle
import sys
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.attendance import mark_attendance
from backend.setup_models import DATABASE, detect_faces, extract_feature, load_models

THRESHOLD = 0.363  # SFace cosine similarity threshold (calibrate before deployment)


def load_database():
    with open(DATABASE, "rb") as f:
        return pickle.load(f)


def recognize(feature, database, recognizer):
    feature = feature.reshape(1, -1).astype(np.float32)
    best_person, best_score = None, -1.0

    for person in database:
        score = recognizer.match(
            feature, person["Embedding"].reshape(1, -1), cv2.FaceRecognizerSF_FR_COSINE
        )
        if score > best_score:
            best_score, best_person = score, person

    return (best_person, float(best_score)) if best_person and best_score >= THRESHOLD else (None, float(best_score))


def run_webcam():
    database = load_database()
    detector, recognizer = load_models()

    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        raise RuntimeError("Webcam not found")

    print("Press Q to quit")
    while True:
        ret, frame = camera.read()
        if not ret:
            break

        faces = detect_faces(detector, frame)
        if faces is not None:
            for face in faces:
                x, y, w, h = face[:4].astype(int)
                person, _ = recognize(extract_feature(recognizer, frame, face), database, recognizer)

                if person:
                    status = mark_attendance(person["ID"], person["Name"])
                    label, color = f'{person["Name"]} | {status}', (0, 255, 0)
                else:
                    label, color = "Can't find you", (0, 0, 255)

                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, label, (x, max(y - 10, 25)), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        cv2.imshow("Fascan", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    run_webcam()
