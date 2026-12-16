import sqlite3
import os
from datetime import datetime

# Absolute path — project folder के अंदर data/traffic.db
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DB_DIR, "traffic.db")


def init_db():
    os.makedirs(DB_DIR, exist_ok=True)
    print(f"📁 DB path: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS traffic_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            north INTEGER, south INTEGER, east INTEGER, west INTEGER,
            green_north INTEGER, green_south INTEGER,
            green_east INTEGER, green_west INTEGER
        )
    """)
    conn.commit()
    conn.close()
    print("✅ Database ready")


def save_record(counts, green_times):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO traffic_history
        (timestamp, north, south, east, west,
         green_north, green_south, green_east, green_west)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(timespec="seconds"),
        counts["north"], counts["south"], counts["east"], counts["west"],
        green_times["north"], green_times["south"],
        green_times["east"], green_times["west"]
    ))
    conn.commit()
    conn.close()


def get_history(limit=20):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT timestamp, north, south, east, west,
               green_north, green_south, green_east, green_west
        FROM traffic_history
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    conn.close()

    history = []
    for row in rows:
        history.append({
            "timestamp": row[0],
            "counts": {"north": row[1], "south": row[2], "east": row[3], "west": row[4]},
            "green_times": {"north": row[5], "south": row[6], "east": row[7], "west": row[8]}
        })
    return history