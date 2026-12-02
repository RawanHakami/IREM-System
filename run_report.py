"""Step 8 - stored traffic data for reports:   python run_report.py
Shows the latest stored readings and decisions and saves them as CSV files in reports/ (FR8).
Run python run_barrier.py first so there is data in the database.
"""
import csv
import os

import config
from database import Database, BASE_DIR


def save_csv(name, rows):
    folder = os.path.join(BASE_DIR, "reports")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved {path}")
    except PermissionError:
        # SPECIFIC: the file is open in Excel (Windows locks open files)
        print(f"Cannot save {path} - close it in Excel and run again.")


def main():
    db = Database(config.DB_FILE)
    readings = db.retrieveData(1000)
    decisions = db.getDecisions(1000)
    print(f"Stored readings: {len(readings)}   stored decisions: {len(decisions)}")
    if not readings:
        print("No data yet - run python run_barrier.py first.")
        return
    print("\nLatest readings:")
    for r in readings[:5]:
        print(f"  {r['timestamp']}  {r['vehicleCount']} vehicles  {r['congestionLevel']}")
    if decisions:
        print("\nLatest decisions:")
        for d in decisions[:5]:
            print(f"  {d['Time']}  {d['Decision']:5s}  {d['Traffic']:13s}  source {d['Source']}  confirmed {d['Confirmed']}")
    save_csv("traffic_data.csv", readings)
    if decisions:
        save_csv("decisions.csv", decisions)


if __name__ == "__main__":
    main()
