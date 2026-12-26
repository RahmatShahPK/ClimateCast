"""Optional: download historical temperature reanalysis and cache it in SQLite."""
import argparse
import csv
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from datetime import date
import math

ENDPOINT = "https://archive-api.open-meteo.com/v1/archive"

def store_rows(db_path, location, rows):
    with sqlite3.connect(db_path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS observations (
            location TEXT NOT NULL, timestamp TEXT NOT NULL, temperature_c REAL NOT NULL,
            PRIMARY KEY (location, timestamp)
        )""")
        db.executemany("""INSERT INTO observations VALUES (?, ?, ?)
            ON CONFLICT(location,timestamp) DO UPDATE SET temperature_c=excluded.temperature_c""",
            [(location,t,v) for t,v in rows])
        return db.execute("SELECT timestamp, temperature_c FROM observations WHERE location=? ORDER BY timestamp",
                          (location,)).fetchall()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--latitude",type=float,required=True)
    p.add_argument("--longitude",type=float,required=True)
    p.add_argument("--start",type=date.fromisoformat,required=True)
    p.add_argument("--end",type=date.fromisoformat,required=True)
    p.add_argument("--db",type=Path,default=Path("weather.sqlite"))
    p.add_argument("--csv",type=Path,default=Path("history.csv"))
    a=p.parse_args()
    if not (-90<=a.latitude<=90 and -180<=a.longitude<=180 and a.start<=a.end):
        p.error("Invalid coordinates/date range.")
    query=urlencode({"latitude":a.latitude,"longitude":a.longitude,"start_date":a.start.isoformat(),"end_date":a.end.isoformat(),
                     "hourly":"temperature_2m","timezone":"GMT"})
    with urlopen(ENDPOINT+"?"+query, timeout=60) as r:
        data=json.load(r)
    if data.get("error"):
        raise RuntimeError(data.get("reason","Archive API returned an error."))
    timestamps=data["hourly"]["time"]; temperatures=data["hourly"]["temperature_2m"]
    if len(timestamps)!=len(temperatures) or not timestamps or any(v is None or not math.isfinite(v) for v in temperatures):
        raise ValueError("Missing or invalid historical values. Choose a different date range.")
    key=f"{a.latitude:.6f},{a.longitude:.6f}"
    store_rows(a.db,key,zip(timestamps,temperatures))
    with a.csv.open("w",newline="") as file:
        writer=csv.writer(file);writer.writerow(["timestamp","temperature_c"]);writer.writerows(zip(timestamps,temperatures))
    print(f"Stored {len(timestamps)} hourly rows in {a.db}; exported requested range to {a.csv}. Historical reanalysis, not station observations.")

if __name__=="__main__":main()
