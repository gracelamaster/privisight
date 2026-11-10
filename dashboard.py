import sqlite3
import pickle
import os
import cv2
import face_recognition

DB_PATH = "data/faces.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


# def view_people():
#     conn = get_connection()
#     cursor = conn.cursor()

#     cursor.execute("""
#     SELECT *
#     FROM People
#     """)

#     rows = cursor.fetchall()

#     print("\nPEOPLE")
#     print("-----------------------------")

#     if not rows:
#         print("No people found.")

#     for row in rows:
#         print(row)

#     conn.close()


def add_person():

    print("\nADD PERSON")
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

def view_event():

    event_id = input(
        "Event ID: "
    )

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            EventID,
            Timestamp,
            ImagePath,
            MotionScore,
            Reviewed
        FROM Events
        WHERE EventID = ?
        """,
        (event_id,)
    )

    event = cursor.fetchone()

    if not event:

        print("Event not found.")

        conn.close()

        return

    cursor.execute(
        """
        SELECT
            People.Name
        FROM Detections
        JOIN People
        ON Detections.PersonID = People.PersonID
        WHERE Detections.EventID = ?
        """,
        (event_id,)
    )

    people = cursor.fetchall()

    print("\n===================")
    print(f"EVENT {event[0]}")
    print("===================")

    print(
        f"Timestamp: {event[1]}"
    )

    print(
        f"Image Path: {event[2]}"
    )

    print(
        f"Motion Score: {event[3]}"
    )

    print(
        f"Reviewed: {event[4]}"
    )

    print(
        f"Faces Detected: {len(people)}"
    )

    print(
        "\nPeople Detected:"
    )

    if not people:

        print("Unknown")

    else:

        for person in people:

            print(
                f"- {person[0]}"
            )

    conn.close()

def manage_people():

    conn = get_connection()
    cursor = conn.cursor()

    while True:

        print("\nMANAGE PEOPLE")
        print("---------------------------")

        cursor.execute("""
        SELECT PersonID, Name
        FROM People
        ORDER BY PersonID
        """)

        rows = cursor.fetchall()

        for row in rows:
            print(row)
        print("1. Add Person")
        print("2. Rename Person")
        print("3. Delete Person")
        print("4. Back")

        choice = input(
            "\nSelection: "
        )
        if choice == "1":

            add_person()

        elif choice == "2":

            person_id = input(
                "Person ID: "
            )

            new_name = input(
                "New Name: "
            )

            cursor.execute(
                """
                UPDATE People
                SET Name = ?
                WHERE PersonID = ?
                """,
                (new_name, person_id)
            )

            conn.commit()

            print("Updated.")

        elif choice == "3":

            person_id = input(
                "Person ID: "
            )

            confirm = input(
                f"Delete PersonID {person_id}? (y/n): "
            )

            if confirm.lower() == "y":

                cursor.execute(
                    """
                    DELETE FROM FaceEncodings
                    WHERE PersonID = ?
                    """,
                    (person_id,)
                )

                cursor.execute(
                    """
                    DELETE FROM People
                    WHERE PersonID = ?
                    """,
                    (person_id,)
                )

                conn.commit()

                print("Deleted.")

        elif choice == "4":

            break

    conn.close()

def manage_events():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        while True:

            print("\nMANAGE EVENTS")
            print("-----------------------------")

            cursor.execute("""
            SELECT *
            FROM Events
            """)

            rows = cursor.fetchall()

            if len(rows) == 0:
                print("No events found.")
            else:
                for row in rows:
                    print(row)

            print("\n1. View Event")
            print("2. Delete Event")
            print("3. Back")

            choice = input("\nSelection: ")

            if choice == "1":

                view_event()

            elif choice == "2":

                event_id = input(
                    "Event ID: "
                )

                confirm = input(
                    f"Delete EventID {event_id}? (y/n): "
                )

                if confirm.lower() == "y":

                    cursor.execute(
                        """
                        DELETE FROM Events
                        WHERE EventID = ?
                        """,
                        (event_id,)
                    )

                    conn.commit()

                    print("Event deleted.")

            elif choice == "3":

                break

            else:

                print("Invalid selection.")

    except Exception as e:

        print("Error:")
        print(e)

    finally:

        conn.close()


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


while True:

    print("\n============================")
    print("    PRIVISIGHT DASHBOARD")
    print("============================")

    print("1. Manage People")
    print("2. Manage Events")
    print("3. System Status")
    print("4. Exit")

    choice = input("\nSelection: ")


    if choice == "1":
        manage_people()

    elif choice == "2":
        manage_events();

    elif choice == "3":
        system_status()

    elif choice == "4":
        print("Goodbye.")
        break

    else:
        print("Invalid selection.")