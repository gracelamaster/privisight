import sqlite3
import os

DB_PATH = os.path.join("data", "faces.db")

os.makedirs("data", exist_ok=True)

conn = sqlite3.connect(DB_PATH)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS People (
    PersonID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT NOT NULL,
    CreatedDate DATETIME DEFAULT CURRENT_TIMESTAMP,
    ActiveStatus INTEGER DEFAULT 1
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS FaceEncodings (
    EncodingID INTEGER PRIMARY KEY AUTOINCREMENT,
    PersonID INTEGER NOT NULL,
    EncodingData BLOB NOT NULL,
    CreatedDate DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (PersonID)
        REFERENCES People(PersonID)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Events (
    EventID INTEGER PRIMARY KEY AUTOINCREMENT,
    Timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    MotionDetected INTEGER,
    VideoFilename TEXT,
    Reviewed INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Detections (
    DetectionID INTEGER PRIMARY KEY AUTOINCREMENT,
    PersonID INTEGER,
    EventID INTEGER,
    Confidence REAL,
    Timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (PersonID)
        REFERENCES People(PersonID),
    FOREIGN KEY (EventID)
        REFERENCES Events(EventID)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Devices (
    DeviceID INTEGER PRIMARY KEY AUTOINCREMENT,
    DeviceName TEXT,
    Location TEXT,
    LastSeen DATETIME
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Settings (
    SettingID INTEGER PRIMARY KEY AUTOINCREMENT,
    SettingName TEXT,
    SettingValue TEXT
)
""")

conn.commit()
conn.close()

print("Database initialized successfully.")