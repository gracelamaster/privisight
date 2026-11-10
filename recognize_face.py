import sqlite3
import pickle

import face_recognition


DB_PATH = "data/faces.db"


def recognize_face(
    image_path
):

    conn = sqlite3.connect(
        DB_PATH
    )

    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        PersonID,
        EncodingData
    FROM FaceEncodings
    """)

    known_encodings = []
    known_ids = []

    for row in cursor.fetchall():

        known_ids.append(
            row[0]
        )

        known_encodings.append(
            pickle.loads(
                row[1]
            )
        )

    conn.close()

    image = face_recognition.load_image_file(
        image_path
    )

    encodings = (
        face_recognition.face_encodings(
            image
        )
    )

    if len(encodings) == 0:

        return None

    target_encoding = (
        encodings[0]
    )

    matches = (
        face_recognition.compare_faces(
            known_encodings,
            target_encoding
        )
    )

    if True not in matches:

        return None

    match_index = (
        matches.index(True)
    )

    person_id = (
        known_ids[match_index]
    )

    conn = sqlite3.connect(
        DB_PATH
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT Name
        FROM People
        WHERE PersonID = ?
        """,
        (person_id,)
    )

    row = cursor.fetchone()

    conn.close()

    return {
        "person_id": person_id,
        "name": row[0]
    }