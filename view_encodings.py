import sqlite3
import pickle

cursor.execute("""
SELECT PersonID, EncodingData
FROM FaceEncodings
""")

for person_id, blob in cursor.fetchall():

    encoding = pickle.loads(blob)

    print(f"\nPersonID: {person_id}")
    print(encoding)
    
conn = sqlite3.connect("data/faces.db")
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM FaceEncodings")

print("Rows:", cursor.fetchone()[0])

cursor.execute("SELECT * FROM FaceEncodings")

for row in cursor.fetchall():
    print(row)

conn.close()