import sqlite3
import os
from datetime import datetime

DB_PATH = "data/faces.db"


class EventManager:

    def __init__(
        self,
        snapshot_buffer
    ):

        self.snapshot_buffer = snapshot_buffer

        os.makedirs(
            "events",
            exist_ok=True
        )

    def create_event(
        self,
        motion_score
    ):

        best_frame = (
            self.snapshot_buffer
            .get_best_frame()
        )

        if best_frame is None:

            raise RuntimeError(
                "No frames available."
            )

        timestamp = datetime.utcnow()

        filename = (
            f"event_{timestamp:%Y%m%d_%H%M%S}.jpg"
        )

        image_path = (
            f"events/{filename}"
        )

        with open(
            image_path,
            "wb"
        ) as outfile:

            outfile.write(
                best_frame.image_bytes
            )

        conn = sqlite3.connect(
            DB_PATH
        )

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO Events
            (
                ImagePath,
                MotionScore
            )
            VALUES (?, ?)
            """,
            (
                image_path,
                motion_score
            )
        )

        event_id = (
            cursor.lastrowid
        )

        conn.commit()
        conn.close()

        return (
            event_id,
            image_path
        )