from pathlib import Path
import pickle
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.setup_models import (
    BASE_DIR,
    DATABASE,
    REGISTRATION_FILE,
    detect_faces,
    extract_feature,
    load_models,
    read_image,
)


def build_database():
    detector, recognizer = load_models()
    df = pd.read_excel(REGISTRATION_FILE)

    if not {"ID", "Name", "Photo"}.issubset(df.columns):
        raise ValueError("Excel must contain ID, Name, Photo columns")

    registered = []
    for _, row in df.iterrows():
        photo_path = BASE_DIR / str(row["Photo"])
        image = read_image(photo_path)
        if image is None:
            print("Cannot read:", row["Photo"])
            continue

        faces = detect_faces(detector, image)
        if faces is None or len(faces) == 0:
            print("No face found:", row["Name"])
            continue

        if len(faces) > 1:
            print("Multiple faces found; using largest:", row["Name"])

        face = max(faces, key=lambda f: f[2] * f[3])
        feature = extract_feature(recognizer, image, face)
        registered.append({
            "ID": str(row["ID"]),
            "Name": str(row["Name"]),
            "Embedding": feature.flatten().astype(np.float32),
        })
        print("Registered:", row["Name"])

    if not registered:
        raise RuntimeError("No faces registered!")

    Path(DATABASE).parent.mkdir(parents=True, exist_ok=True)
    with open(DATABASE, "wb") as f:
        pickle.dump(registered, f)

    print(f"Database created: {DATABASE} (Total registered: {len(registered)})")
    return registered


if __name__ == "__main__":
    build_database()
