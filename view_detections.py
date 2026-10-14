import sqlite3

conn=sqlite3.connect("data/faces.db")

cursor = conn.cursor()

cursor.execute("""
SELECT *
FROM Detections
""")

rows = cursor.fetchall()

print("\nDetections")
print("--------------")

if len(rows) ==0:
    print("No detections found.")

for row in rows:
    print(row)

conn.close()
