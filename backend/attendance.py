from datetime import datetime
from pathlib import Path
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.setup_models import ATTENDANCE_FILE

COLUMNS = ["ID", "Name", "Date", "Time", "Status"]


def read_attendance():
    if not ATTENDANCE_FILE.exists():
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_excel(ATTENDANCE_FILE)


def mark_attendance(person_id, name):
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")
    df = read_attendance()

    if not df.empty and (
        (df["ID"].astype(str) == str(person_id)) & (df["Date"].astype(str).str[:10] == today)
    ).any():
        return "Already Present"

    ATTENDANCE_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.loc[len(df)] = [str(person_id), name, today, now.strftime("%H:%M:%S"), "Present"]
    df.to_excel(ATTENDANCE_FILE, index=False)
    return "Attendance Marked"
