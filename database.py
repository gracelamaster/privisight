"""
database.py

SQLite database setup and shared operations for Privisight.
"""

import os
import sqlite3


BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DB_PATH = os.path.join(
    BASE_DIR,
    "data",
    "faces.db"
)


def get_connection():

    conn = sqlite3.connect(
        DB_PATH
    )

    conn.execute(
        "PRAGMA foreign_keys = ON"
    )

    return conn


def create_tables():

    os.makedirs(
        os.path.dirname(DB_PATH),
        exist_ok=True
    )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS People
            (
                PersonID INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                Name TEXT
                    NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS FaceEncodings
            (
                EncodingID INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                PersonID INTEGER
                    NOT NULL,

                EncodingData BLOB
                    NOT NULL,

                FOREIGN KEY (PersonID)
                    REFERENCES People(PersonID)
                    ON DELETE CASCADE
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Events
            (
                EventID INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                Timestamp DATETIME
                    DEFAULT CURRENT_TIMESTAMP,

                ImagePath TEXT,

                MotionScore INTEGER,

                Reviewed INTEGER
                    DEFAULT 0
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Detections
            (
                DetectionID INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                EventID INTEGER
                    NOT NULL,

                PersonID INTEGER,

                Confidence REAL,

                FOREIGN KEY (EventID)
                    REFERENCES Events(EventID)
                    ON DELETE CASCADE,

                FOREIGN KEY (PersonID)
                    REFERENCES People(PersonID)
                    ON DELETE SET NULL
            )
            """
        )

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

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
            SELECT EventID
            FROM Events
            WHERE EventID = ?
            """,
            (event_id,)
        )

        if cursor.fetchone() is None:

            raise ValueError(
                f"EventID {event_id} does not exist."
            )

        cursor.execute(
            """
            SELECT PersonID
            FROM People
            WHERE PersonID = ?
            """,
            (person_id,)
        )

        if cursor.fetchone() is None:

            raise ValueError(
                f"PersonID {person_id} does not exist."
            )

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