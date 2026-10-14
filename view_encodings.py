import sqlite3

conn = sqlite3.connect("data/faces.db")
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM FaceEncodings")

print("Rows:", cursor.fetchone()[0])

cursor.execute("SELECT * FROM FaceEncodings")

for row in cursor.fetchall():
    print(row)

conn.close()