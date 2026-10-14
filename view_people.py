import sqlite3

conn = sqlite3.connect("data/faces.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM People")

rows = cursor.fetchall()

for row in rows:
    print(row)

conn.close()