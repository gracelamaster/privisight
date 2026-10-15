import sqlite3
import pickle
import os
import cv2

DB_PATH = "data/faces.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def view_people():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM People
    """)

    rows = cursor.fetchall()

    print("\nPEOPLE")
    print("-----------------------------")

    if not rows:
        print("No people found.")

    for row in rows:
        print(row)

    conn.close()


def add_person():

    print("\nENROLL PERSON")
    print("---------------------")

    name = input(
        "Enter person's name: "
    ).strip()

    if not name:

        print(
            "Name cannot be blank."
        )

        return

    print()
    print("Enrollment Method")
    print("1. Existing Image")
    print("2. Webcam Capture")

    method = input(
        "\nSelection: "
    )

    image_path = ""

    if method == "1":

        image_path = input(
            "\nImage path: "
        ).strip()

        if not os.path.exists(image_path):

            print(
                "Image not found."
            )

            return

    elif method == "2":

        print(
            "\nOpening camera..."
        )

        cap = cv2.VideoCapture(0)

        ret, frame = cap.read()

        cap.release()

        if not ret:

            print(
                "Could not capture image."
            )

            return

        os.makedirs(
            "known_faces",
            exist_ok=True
        )

        image_path = (
            f"known_faces/"
            f"{name.lower()}.jpg"
        )

        cv2.imwrite(
            image_path,
            frame
        )

        print(
            f"Saved image: {image_path}"
        )

    else:

        print(
            "Invalid option."
        )

        return

    image = face_recognition.load_image_file(
        image_path
    )

    encodings = face_recognition.face_encodings(
        image
    )

    if len(encodings) == 0:

        print(
            "No face found in image."
        )

        return

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO People (Name)
        VALUES (?)
        """,
        (name,)
    )

    person_id = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO FaceEncodings
        (PersonID, EncodingData)
        VALUES (?, ?)
        """,
        (
            person_id,
            pickle.dumps(
                encodings[0]
            )
        )
    )

    conn.commit()

    conn.close()

    print()
    print(
        f"{name} enrolled successfully."
    )

    print(
        f"PersonID = {person_id}"
    )


def view_encodings():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM FaceEncodings
    """)

    rows = cursor.fetchall()

    print("\nENCODINGS")
    print("-----------------------------")

    print(f"Rows: {len(rows)}")

    for row in rows:
        print(
            f"EncodingID={row[0]}  PersonID={row[1]}"
        )

    conn.close()


def view_detections():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM Detections
    """)

    rows = cursor.fetchall()

    print("\nDETECTIONS")
    print("-----------------------------")

    if len(rows) == 0:
        print("No detections found.")

    for row in rows:
        print(row)

    conn.close()


def view_events():
    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
        SELECT *
        FROM Events
        """)

        rows = cursor.fetchall()

        print("\nEVENTS")
        print("-----------------------------")

        if len(rows) == 0:
            print("No events found.")

        for row in rows:
            print(row)

    except Exception as e:

        print("Error:")
        print(e)

    conn.close()


def review_unknown_faces():

    folder = "unknown_faces"

    print("\nUNKNOWN FACES")
    print("-----------------------------")

    if not os.path.exists(folder):

        print(
            "unknown_faces folder not found."
        )

        return

    faces = os.listdir(folder)

    if not faces:

        print("No unknown faces found.")

        return

    for face in faces:
        print(face)


def system_status():

    conn = get_connection()
    cursor = conn.cursor()

    print("\nSYSTEM STATUS")
    print("-----------------------------")

    tables = [
        "People",
        "FaceEncodings",
        "Detections",
        "Events"
    ]

    for table in tables:

        try:

            cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            )

            count = cursor.fetchone()[0]

            print(
                f"{table}: {count}"
            )

        except:
            print(
                f"{table}: unavailable"
            )

    conn.close()
def enroll_person():

    import pickle
    import face_recognition

    name = input("\nEnter person's name: ").strip()

    if not name:
        print("Name cannot be empty.")
        return

    image_path = input(
        "Enter image path (e.g. known_faces/rachel.jpg): "
    ).strip()

    if not os.path.exists(image_path):
        print("Image not found.")
        return

    conn = get_connection()
    cursor = conn.cursor()

    image = face_recognition.load_image_file(
        image_path
    )

    encodings = face_recognition.face_encodings(
        image
    )

    if len(encodings) == 0:
        print("No face found in image.")
        conn.close()
        return

    cursor.execute(
        """
        INSERT INTO People (Name)
        VALUES (?)
        """,
        (name,)
    )

    person_id = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO FaceEncodings
        (PersonID, EncodingData)
        VALUES (?, ?)
        """,
        (
            person_id,
            pickle.dumps(encodings[0])
        )
    )

    conn.commit()
    conn.close()

    print()
    print(f"{name} enrolled successfully.")
    print(f"PersonID = {person_id}")

while True:

    print("\n============================")
    print("    PRIVISIGHT DASHBOARD")
    print("============================")

    print("1. View People")
    print("2. Add Person")
    print("3. Enroll Person")
    print("4. View Face Encodings")
    print("5. View Detections")
    print("6. View Events")
    print("7. Review Unknown Faces")
    print("8. System Status")
    print("9. Exit")

    choice = input("\nSelection: ")

    if choice == "1":
        view_people()

    elif choice == "2":
        add_person()
    elif choice == "3":
        enroll_person()
    elif choice == "4":
        view_encodings()

    elif choice == "5":
        view_detections()

    elif choice == "6":
        view_events()

    elif choice == "7":
        review_unknown_faces()

    elif choice == "8":
        system_status()

    elif choice == "9":
        print("Goodbye.")
        break

    else:
        print("Invalid selection.")