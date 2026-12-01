import sqlite3
import os

DB_PATH = os.path.join(
    "data",
    "faces.db"
)

def get_connection():

    return sqlite3.connect(
        DB_PATH
    )


def init_db():
    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            faces_found INTEGER,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

def create_tables():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Events (

        EventID INTEGER PRIMARY KEY AUTOINCREMENT,

        Timestamp DATETIME
            DEFAULT CURRENT_TIMESTAMP,

        ImagePath TEXT,

        MotionScore INTEGER,

        Reviewed INTEGER
            DEFAULT 0
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Detections (

        DetectionID INTEGER
            PRIMARY KEY AUTOINCREMENT,

        EventID INTEGER,

        PersonID INTEGER,

        Confidence REAL
    )
    """)

    conn.commit()

    conn.close()
    
def add_detection(filename, faces_found):
    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO detections
        (filename, faces_found)
        VALUES (?, ?)
    """, (filename, faces_found))

    conn.commit()
    conn.close()

    def add_recognition_detection(
    event_id,
    person_id,
    confidence
):

        conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO Detections
            (
                EventID,
                PersonID,
                Confidence
            )
            VALUES (?, ?, ?)
            """,
            (
                event_id,
                person_id,
                confidence
            )
        )

        detection_id = cursor.lastrowid

        conn.commit()

        return detection_id

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()