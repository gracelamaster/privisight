import sqlite3

conn = sqlite3.connect("data/faces.db")

cursor = conn.cursor()

cursor.execute("""
INSERT INTO People (Name)
VALUES (?)
""", ("Rachel",))

conn.commit()

print("Rachel added.")

conn.close()