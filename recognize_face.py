"""
recognize_face.py

Recognizes the first detectable face in an event image
using face encodings stored in SQLite.
"""

import sqlite3
import pickle

import face_recognition


DB_PATH = "data/faces.db"

MATCH_TOLERANCE = 0.50


def recognize_face(
    image_path
):

    conn = sqlite3.connect(
        DB_PATH
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            FaceEncodings.PersonID,
            People.Name,
            FaceEncodings.EncodingData
        FROM FaceEncodings
        JOIN People
            ON FaceEncodings.PersonID =
               People.PersonID
        """
    )

    rows = cursor.fetchall()

    conn.close()

    if not rows:

        return None

    known_ids = []
    known_names = []
    known_encodings = []

    for person_id, name, encoding_data in rows:

        known_ids.append(
            person_id
        )

        known_names.append(
            name
        )

        known_encodings.append(
            pickle.loads(
                encoding_data
            )
        )

    image = face_recognition.load_image_file(
        image_path
    )

    face_encodings = (
        face_recognition.face_encodings(
            image
        )
    )

    if not face_encodings:

        return None

    detected_encoding = face_encodings[0]

    distances = face_recognition.face_distance(
        known_encodings,
        detected_encoding
    )

    best_index = distances.argmin()
    best_distance = float(
        distances[best_index]
    )

    if best_distance > MATCH_TOLERANCE:

        return None

    confidence = max(
        0.0,
        min(
            1.0,
            1.0 - best_distance
        )
    )

    return {
        "person_id": known_ids[best_index],
        "name": known_names[best_index],
        "confidence": confidence,
        "distance": best_distance
    }