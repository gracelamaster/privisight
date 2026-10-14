import sqlite3

DB_PATH = "data/faces.db"


def view_people():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM People")

    print("\nPEOPLE")
    print("------")

    for row in cursor.fetchall():
        print(row)

    conn.close()


def view_encodings():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM FaceEncodings")

    print("\nENCODINGS")
    print("---------")

    rows = cursor.fetchall()

    print(f"Rows: {len(rows)}")

    for row in rows:
        print(f"EncodingID={row[0]} PersonID={row[1]}")

    conn.close()


def view_detections():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM Detections")

    print("\nDETECTIONS")
    print("----------")

    rows = cursor.fetchall()

    if not rows:
        print("No detections found.")

    for row in rows:
        print(row)

    conn.close()


while True:

    print("\n========================")
    print(" PRIVISIGHT DASHBOARD")
    print("========================")
    print("1. View People")
    print("2. View Encodings")
    print("3. View Detections")
    print("4. Exit")

    choice = input("\nSelection: ")

    if choice == "1":
        view_people()

    elif choice == "2":
        view_encodings()

    elif choice == "3":
        view_detections()

    elif choice == "4":
        print("Goodbye.")
        break

    else:
        print("Invalid choice.")