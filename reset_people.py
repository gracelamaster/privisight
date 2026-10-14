import sqlite3

conn = sqlite3.connect("data/faces.db")
cursor = conn.cursor()

cursor.execute("DELETE FROM FaceEncodings")
cursor.execute("DELETE FROM People")

cursor.execute("""
INSERT INTO People (Name)
VALUES (?)
""", ("Steve",))

conn.commit()
conn.close()

print("Database reset.")