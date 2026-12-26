from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.setup_models import BASE_DIR, REGISTRATION_FILE, read_image

df = pd.read_excel(REGISTRATION_FILE)
print("Registration data:\n", df, sep="")

for _, row in df.iterrows():
    status = "Image loaded" if read_image(BASE_DIR / str(row["Photo"])) is not None else "Image missing or unreadable"
    print(row["Name"], status)
