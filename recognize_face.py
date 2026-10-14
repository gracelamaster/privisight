import sqlite3
import pickle
import face_recognition
import cv2

DB_PATH = "data/faces.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
SELECT PersonID, EncodingData
FROM FaceEncodings
""")

known_encodings = []
known_ids = []

for row in cursor.fetchall():
    person_id = row[0]
    encoding = pickle.loads(row[1])

    known_ids.append(person_id)
    known_encodings.append(encoding)

conn.close()

cap = cv2.VideoCapture(0)

ret, frame = cap.read()

if not ret:
    print("Camera capture failed")
    exit()

rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

faces = face_recognition.face_encodings(rgb)

print("Faces Found:", len(faces))

for face in faces:

    matches = face_recognition.compare_faces(
        known_encodings,
        face
    )

    if True in matches:

        index = matches.index(True)

        print(
            "Match Found:",
            known_ids[index]
        )

    else:
        print("Unknown Person")

cap.release()