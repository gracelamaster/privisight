import sqlite3
import pickle
import face_recognition

DB_PATH = "data/faces.db"

PERSON_ID = 3
IMAGE_PATH = "test_images/test.jpg"

image = face_recognition.load_image_file(IMAGE_PATH)

encodings = face_recognition.face_encodings(image)

if len(encodings) == 0:
    print("No face found.")
    quit()

encoding = encodings[0]

conn = sqlite3.connect(DB_PATH)

cursor = conn.cursor()

cursor.execute("""
INSERT INTO FaceEncodings
(PersonID, EncodingData)
VALUES (?, ?)
""", (
    PERSON_ID,
    pickle.dumps(encoding)
))

conn.commit()
conn.close()

print("Face encoding saved.")
