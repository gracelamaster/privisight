# dashboard_mobile.py

import sqlite3
import imaplib
import email
import os
import time
import asyncio
import pickle
import face_recognition
import cv2
import subprocess

from dotenv import load_dotenv
from alerts import broadcast_alert
from email.utils import parseaddr

load_dotenv()

DB_PATH = "data/faces.db"

USER_STATES = {}
USER_PENDING_ACTION = {}


# ----------------------------------
# DATABASE
# ----------------------------------

def get_connection():

    return sqlite3.connect(
        DB_PATH
    )

def add_person_from_camera(name):

    name = name.strip()

    if not name:

        return (
            False,
            "Person name cannot be blank."
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            SELECT PersonID
            FROM People
            WHERE LOWER(Name)=LOWER(?)
            """,
            (name,)
        )

        if cursor.fetchone():

            return (
                False,
                f"'{name}' is already enrolled."
            )

        camera = cv2.VideoCapture(0)

        ret, frame = camera.read()

        camera.release()

        if not ret:

            return (
                False,
                "Unable to capture image."
            )

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        encodings = (
            face_recognition.face_encodings(
                rgb_frame
            )
        )

        if len(encodings) == 0:

            return (
                False,
                "No face detected."
            )

        if len(encodings) > 1:

            return (
                False,
                "More than one face detected."
            )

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
            (
                PersonID,
                EncodingData
            )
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

        return (
            True,
            (
                f"'{name}' enrolled successfully.\n"
                f"PersonID: {person_id}"
            )
        )

    except Exception as exc:

        conn.rollback()

        return (
            False,
            f"Enrollment failed: {exc}"
        )

    finally:

        conn.close()

def add_person_from_latest_event(name):

    name = name.strip()

    if not name:

        return (
            False,
            "Person name cannot be blank."
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            SELECT ImagePath
            FROM Events
            WHERE ImagePath IS NOT NULL
              AND ImagePath != ''
            ORDER BY EventID DESC
            LIMIT 1
            """
        )

        event = cursor.fetchone()

        if not event:

            return (
                False,
                "No event snapshot is available. "
                "Trigger a camera event first."
            )

        image_path = event[0]

        if not os.path.exists(image_path):

            return (
                False,
                f"Snapshot file not found: {image_path}"
            )

        image = face_recognition.load_image_file(
            image_path
        )

        encodings = face_recognition.face_encodings(
            image
        )

        if len(encodings) == 0:

            return (
                False,
                "No face was detected in the latest "
                "event snapshot."
            )

        if len(encodings) > 1:

            return (
                False,
                "More than one face was detected in the "
                "latest event snapshot. Enrollment was "
                "cancelled to avoid assigning the wrong face."
            )

        cursor.execute(
            """
            SELECT PersonID
            FROM People
            WHERE LOWER(Name) = LOWER(?)
            """,
            (name,)
        )

        if cursor.fetchone():

            return (
                False,
                f"'{name}' is already enrolled."
            )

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
            (
                PersonID,
                EncodingData
            )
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

        return (
            True,
            (
                f"'{name}' was enrolled successfully.\n"
                f"PersonID: {person_id}\n"
                f"Reference image: {image_path}"
            )
        )

    except Exception as exc:

        conn.rollback()

        return (
            False,
            f"Enrollment failed: {exc}"
        )

    finally:

        conn.close()

def rename_person(person_id, new_name):

    new_name = new_name.strip()

    if not new_name:

        return (
            False,
            "The new name cannot be blank."
        )

    try:

        person_id = int(person_id)

    except ValueError:

        return (
            False,
            "PersonID must be a number."
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            SELECT Name
            FROM People
            WHERE PersonID = ?
            """,
            (person_id,)
        )

        person = cursor.fetchone()

        if not person:

            return (
                False,
                f"PersonID {person_id} was not found."
            )

        cursor.execute(
            """
            SELECT PersonID
            FROM People
            WHERE LOWER(Name) = LOWER(?)
              AND PersonID != ?
            """,
            (
                new_name,
                person_id
            )
        )

        if cursor.fetchone():

            return (
                False,
                f"Another person is already named "
                f"'{new_name}'."
            )

        old_name = person[0]

        cursor.execute(
            """
            UPDATE People
            SET Name = ?
            WHERE PersonID = ?
            """,
            (
                new_name,
                person_id
            )
        )

        conn.commit()

        return (
            True,
            (
                f"PersonID {person_id} was renamed.\n"
                f"Previous name: {old_name}\n"
                f"New name: {new_name}"
            )
        )

    except Exception as exc:

        conn.rollback()

        return (
            False,
            f"Rename failed: {exc}"
        )

    finally:

        conn.close()


def delete_person(person_id):

    try:

        person_id = int(
            person_id.strip()
        )

    except ValueError:

        return (
            False,
            "PersonID must be a number."
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            SELECT Name
            FROM People
            WHERE PersonID = ?
            """,
            (person_id,)
        )

        person = cursor.fetchone()

        if not person:

            return (
                False,
                f"PersonID {person_id} was not found."
            )

        person_name = person[0]

        # Remove recognition records associated
        # with this person before deleting People.
        cursor.execute(
            """
            DELETE FROM FaceEncodings
            WHERE PersonID = ?
            """,
            (person_id,)
        )

        # Preserve Events, but remove their recognition
        # links to this deleted person.
        cursor.execute(
            """
            DELETE FROM Detections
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

        return (
            True,
            (
                f"Person deleted successfully.\n"
                f"PersonID: {person_id}\n"
                f"Name: {person_name}"
            )
        )

    except Exception as exc:

        conn.rollback()

        return (
            False,
            f"Delete failed: {exc}"
        )

    finally:

        conn.close()


def get_event_details(event_id):

    try:

        event_id = int(
            event_id.strip()
        )

    except ValueError:

        return (
            False,
            "EventID must be a number."
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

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

            return (
                False,
                f"EventID {event_id} was not found."
            )

        try:

            cursor.execute(
                """
                SELECT
                    People.Name,
                    Detections.Confidence
                FROM Detections
                LEFT JOIN People
                    ON Detections.PersonID =
                       People.PersonID
                WHERE Detections.EventID = ?
                ORDER BY Detections.DetectionID
                """,
                (event_id,)
            )

            detections = cursor.fetchall()

        except sqlite3.OperationalError:

            # Allows event viewing to continue if the
            # Detections schema is not fully integrated yet.
            detections = []

        reviewed_text = (
            "Yes"
            if event[4]
            else "No"
        )

        message = (
            f"EVENT {event[0]}\n"
            f"-----------------\n"
            f"Timestamp: {event[1]}\n"
            f"Image: {event[2]}\n"
            f"Motion Score: {event[3]}\n"
            f"Reviewed: {reviewed_text}\n"
            f"Recognized Faces: {len(detections)}\n"
        )

        if detections:

            message += "\nPeople Detected:\n"

            for name, confidence in detections:

                display_name = (
                    name
                    if name
                    else "Unknown"
                )

                if confidence is None:

                    message += (
                        f"- {display_name}\n"
                    )

                else:

                    message += (
                        f"- {display_name} "
                        f"(confidence: "
                        f"{confidence:.2f})\n"
                    )

        else:

            message += (
                "\nPeople Detected:\n"
                "- No linked recognition records\n"
            )

        return (
            True,
            {
                "message": message,
                "image": event[2]
            }
)

    except Exception as exc:

        return (
            False,
            f"Could not retrieve event: {exc}"
        )

    finally:

        conn.close()


def delete_event(event_id):

    try:

        event_id = int(
            event_id.strip()
        )

    except ValueError:

        return (
            False,
            "EventID must be a number."
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute(
            """
            SELECT ImagePath
            FROM Events
            WHERE EventID = ?
            """,
            (event_id,)
        )

        event = cursor.fetchone()

        if not event:

            return (
                False,
                f"EventID {event_id} was not found."
            )

        image_path = event[0]

        cursor.execute(
            """
            DELETE FROM Detections
            WHERE EventID = ?
            """,
            (event_id,)
        )

        cursor.execute(
            """
            DELETE FROM Events
            WHERE EventID = ?
            """,
            (event_id,)
        )

        conn.commit()

        image_message = (
            "No snapshot file was associated "
            "with this event."
        )

        if image_path:

            resolved_path = image_path

            if not os.path.isabs(
                resolved_path
            ):

                resolved_path = os.path.join(
                    os.path.dirname(
                        os.path.abspath(__file__)
                    ),
                    resolved_path
                )

            if os.path.exists(
                resolved_path
            ):

                try:

                    os.remove(
                        resolved_path
                    )

                    image_message = (
                        "Associated snapshot deleted."
                    )

                except OSError as exc:

                    image_message = (
                        "Event record deleted, but "
                        f"snapshot removal failed: {exc}"
                    )

            else:

                image_message = (
                    "Event record deleted. The snapshot "
                    "file was already missing."
                )

        return (
            True,
            (
                f"EventID {event_id} was deleted.\n"
                f"{image_message}"
            )
        )

    except Exception as exc:

        conn.rollback()

        return (
            False,
            f"Event deletion failed: {exc}"
        )

    finally:

        conn.close()

        
# ----------------------------------
# MENU BUILDERS
# ----------------------------------

def build_main_menu():

    return """
PRIVISIGHT DASHBOARD

1. Manage People
2. Manage Events
3. System Status
4. Detector Control
5. Exit

Reply with your selection.
"""


def build_people_menu():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        PersonID,
        Name
    FROM People
    ORDER BY PersonID
    """)

    rows = cursor.fetchall()

    conn.close()

    message = "\nMANAGE PEOPLE\n"
    message += "-----------------\n"

    if not rows:

        message += "\nNo people found.\n"

    else:

        for row in rows:

            message += (
                f"{row[0]}: "
                f"{row[1]}\n"
            )

    message += """

1. Add Person
2. Rename Person
3. Delete Person
4. Back

Reply with your selection.
"""

    return message


def build_events_menu():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        EventID,
        Timestamp
    FROM Events
    ORDER BY EventID DESC
    LIMIT 10
    """)

    rows = cursor.fetchall()

    conn.close()

    message = "\nMANAGE EVENTS\n"
    message += "-----------------\n"

    if not rows:

        message += "\nNo events found.\n"

    else:

        for row in rows:

            message += (
                f"Event "
                f"{row[0]} | "
                f"{row[1]}\n"
            )

    message += """

1. View Event
2. Delete Event
3. Back

Reply with your selection.
"""

    return message


def build_status_menu():

    conn = get_connection()
    cursor = conn.cursor()

    tables = [
        "People",
        "FaceEncodings",
        "Detections",
        "Events"
    ]

    message = "\nSYSTEM STATUS\n"
    message += "-----------------\n"

    for table in tables:

        try:

            cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            )

            count = (
                cursor.fetchone()[0]
            )

            message += (
                f"{table}: "
                f"{count}\n"
            )

        except:

            message += (
                f"{table}: "
                f"Unavailable\n"
            )

    conn.close()
    message += """

0. Back

Reply with your selection.
"""
    return message

def build_detector_menu():

    return """
DETECTOR CONTROL

1. Start Detector
2. Stop Detector
3. Status
0. Back

Reply with your selection.
"""

# ----------------------------------
# STATE ENGINE
# ----------------------------------

def process_command(
    sender,
    current_state,
    command
):

    command = command.strip()

    if current_state == "MAIN":

        if command == "1":

            return (
                "PEOPLE",
                build_people_menu()
            )

        elif command == "2":

            return (
                "EVENTS",
                build_events_menu()
            )

        elif command == "3":

            return (
                "STATUS",
                build_status_menu()
            )
        elif command == "4":

            return (
                "DETECTOR",
                build_detector_menu()
            )

        elif command == "5":

            return (
                "EXIT",
                "Session ended."
            )
        
        else:

            return (
                "MAIN",
                build_main_menu()
            )

    elif current_state == "PEOPLE":

        if command == "1":

            set_pending_action(
                sender,
                "ADD_PERSON"
            )

            return (
                "PEOPLE",
                """
ADD PERSON

The camera will capture a new image when
you submit the person's name.

Make sure only the new person is visible.

Reply with the person's name.

Reply with '0' to CANCEL.
"""
        )

        elif command == "2":

            set_pending_action(
                sender,
                "RENAME_PERSON"
            )

            return (
                "PEOPLE",
                """
RENAME PERSON

Reply with:

PersonID,NewName

Example:

5,Rachel Lamaster

Reply with '0' to CANCEL.
"""
            )

        elif command == "3":

            set_pending_action(
                sender,
                "DELETE_PERSON"
            )

            return (
                "PEOPLE",
                """
DELETE PERSON

Reply with:

PersonID

Example:

5

Reply with '0' to CANCEL.
"""
            )

        elif command == "4":

            return (
                "MAIN",
                build_main_menu()
            )

        return (
            "PEOPLE",
            build_people_menu()
        )

    elif current_state == "EVENTS":

        if command == "1":

            set_pending_action(
                sender,
                "VIEW_EVENT"
            )

            return (
                "EVENTS",
                """
VIEW EVENT

Reply with:

EventID

Reply with '0' to CANCEL.
"""
            )

        elif command == "2":

            set_pending_action(
                sender,
                "DELETE_EVENT"
            )

            return (
                "EVENTS",
                """
DELETE EVENT

Reply with:

EventID

Reply with '0' to CANCEL.
"""
            )

        elif command == "3":

            return (
                "MAIN",
                build_main_menu()
            )

        return (
            "EVENTS",
            build_events_menu()
        )

    elif current_state == "STATUS":

        if command == "0":

            return (
                "MAIN",
                build_main_menu()
            )

        return (
            "STATUS",
            build_status_menu()
        )

    elif current_state == "DETECTOR":

        if command == "1":

            result = subprocess.run(
                [
                    "pgrep",
                    "-f",
                    "detector.py"
                ],
                capture_output=True,
                text=True
            )

            if result.stdout.strip():

                return (
                    "DETECTOR",
                    "Detector already running.\n\n"
                    + build_detector_menu()
                )

            subprocess.Popen(
                [
                    "python",
                    "detector.py"
                ]
            )

            return (
                "DETECTOR",
                "Detector started.\n\n"
                + build_detector_menu()
            )

        elif command == "2":

            subprocess.run(
                [
                    "pkill",
                    "-f",
                    "detector.py"
                ]
            )

            return (
                "DETECTOR",
                "Detector stopped.\n\n"
                + build_detector_menu()
            )

        elif command == "3":

            result = subprocess.run(
                [
                    "pgrep",
                    "-f",
                    "detector.py"
                ],
                capture_output=True,
                text=True
            )

            if result.stdout.strip():

                status = "RUNNING"

            else:

                status = "STOPPED"

            return (
                "DETECTOR",
                f"Detector Status: {status}\n\n"
                + build_detector_menu()
            )

        elif command == "0":

            return (
                "MAIN",
                build_main_menu()
            )

        return (
            "DETECTOR",
            build_detector_menu()
        )


    return (
        "MAIN",
        build_main_menu()
    )


# ----------------------------------
# USER SESSION STATE
# ----------------------------------

def get_state(sender):

    return USER_STATES.get(
        sender,
        "MAIN"
    )


def set_state(
    sender,
    state
):

    USER_STATES[sender] = state

def get_pending_action(
    sender
):

    return USER_PENDING_ACTION.get(
        sender
    )


def set_pending_action(
    sender,
    action
):

    USER_PENDING_ACTION[sender] = action


def clear_pending_action(
    sender
):

    USER_PENDING_ACTION.pop(
        sender,
        None
    )

def process_pending_action(
    sender,
    pending_action,
    command
):

    command = command.strip()

    if command.upper() == "0":

        clear_pending_action(
            sender
        )

        current_state = get_state(
            sender
        )

        if current_state == "PEOPLE":

            return (
                "Action cancelled.\n\n"
                f"{build_people_menu()}"
            )

        if current_state == "EVENTS":

            return (
                "Action cancelled.\n\n"
                f"{build_events_menu()}"
            )

        return (
            "Action cancelled.\n\n"
            f"{build_main_menu()}"
        )

    if pending_action == "ADD_PERSON":

        success, result_message = (
            add_person_from_camera(
                command
            )
        )

        if success:

            clear_pending_action(
                sender
            )

            return (
                f"{result_message}\n\n"
                f"{build_people_menu()}"
            )

        return (
            f"{result_message}\n\n"
            "Reply with another name to try again, "
            "or reply with '0' to CANCEL."
        )

    elif pending_action == "RENAME_PERSON":

        parts = command.split(
            ",",
            1
        )

        if len(parts) != 2:

            return (
                "Invalid rename format.\n\n"
                "Reply with:\n"
                "PersonID,NewName\n\n"
                "Example:\n"
                "5,Rachel Lamaster\n\n"
                "Reply with '0' to CANCEL."
            )

        person_id = parts[0].strip()
        new_name = parts[1].strip()

        success, result_message = (
            rename_person(
                person_id,
                new_name
            )
        )

        if success:

            clear_pending_action(
                sender
            )

            return (
                f"{result_message}\n\n"
                f"{build_people_menu()}"
            )

        return (
            f"{result_message}\n\n"
            "Reply with PersonID,NewName to try "
            "again, or reply with '0' to CANCEL."
        )

    elif pending_action == "DELETE_PERSON":

        success, result_message = (
            delete_person(
                command
            )
        )

        if success:

            clear_pending_action(
                sender
            )

            return (
                f"{result_message}\n\n"
                f"{build_people_menu()}"
            )

        return (
            f"{result_message}\n\n"
            "Reply with another PersonID to try "
            "again, or reply with '0' to CANCEL."
        )

    elif pending_action == "VIEW_EVENT":

        success, result_message = (
            get_event_details(
                command
            )
        )

        if success:

            clear_pending_action(
                sender
            )

            return (
                result_message
            )

        return (
            f"{result_message}\n\n"
            "Reply with another EventID to try "
            "again, or reply with '0' to CANCEL."
        )

    elif pending_action == "DELETE_EVENT":

        success, result_message = (
            delete_event(
                command
            )
        )

        if success:

            clear_pending_action(
                sender
            )

            return (
                f"{result_message}\n\n"
                f"{build_events_menu()}"
            )

        return (
            f"{result_message}\n\n"
            "Reply with another EventID to try "
            "again, or reply with '0' to CANCEL."
        )

    clear_pending_action(
        sender
    )

    return build_main_menu()

def process_email(
    sender,
    command
):

    pending_action = (
        get_pending_action(
            sender
        )
    )

    if pending_action:

        return process_pending_action(
            sender,
            pending_action,
            command
        )

    current_state = get_state(
        sender
    )

    new_state, response = process_command(
        sender,
        current_state,
        command
    )

    set_state(
        sender,
        new_state
    )

    return response

# ----------------------------------
# EMAIL FUNCTIONS
# ----------------------------------

def get_latest_command():

    username = os.getenv(
        "SMTP_SENDER_EMAIL"
    )

    password = os.getenv(
        "SMTP_APP_PASSWORD"
    )

    mail = imaplib.IMAP4_SSL(
        "imap.gmail.com"
    )

    mail.login(
        username,
        password
    )

    mail.select("inbox")

    status, data = mail.search(
        None,
        "UNSEEN"
    )

    ids = data[0].split()

    if not ids:

        mail.logout()

        return None, None

    latest = ids[-1]

    status, msg_data = mail.fetch(
        latest,
        "(RFC822)"
    )

    raw = msg_data[0][1]

    msg = email.message_from_bytes(
        raw
    )

    sender = parseaddr(
    msg["From"]
)[1].lower()

    print(
        f"\nSENDER: {sender}"
    )

    body = ""

    if msg.is_multipart():

        for part in msg.walk():

            if (
                part.get_content_type()
                == "text/plain"
            ):

                body = (
                    part
                    .get_payload(
                        decode=True
                    )
                    .decode(
                        errors="ignore"
                    )
                )

                break

    else:

        body = (
            msg
            .get_payload(
                decode=True
            )
            .decode(
                errors="ignore"
            )
        )

    print(
        "\nEMAIL RECEIVED:"
    )

    print(
        repr(body)
    )

    mail.logout()

    command = (
        body.strip()
        .splitlines()[0]
        .strip()
    )

    print(
        f"\nCOMMAND: {command}"
    )

    return sender, command

async def send_menu(
    body
):

    await broadcast_alert(

        subject=
        "PRIVISIGHT DASHBOARD",

        message_body=body
    )


# ----------------------------------
# MAIN APPLICATION
# ----------------------------------

def run_mobile_dashboard():

    print(
        "Dashboard Email Service Running..."
    )

    asyncio.run(
        send_menu(
            build_main_menu()
        )
    )

    while True:

        sender, command = (
            get_latest_command()
        )

        if command:

            print(
                f"\nCOMMAND RECEIVED: {command}"
            )

            response = process_email(
                sender,
                command
            )

            print(
                "\nRESPONSE:"
            )

            print(
                response
            )

            asyncio.run(
                send_menu(
                    response
                )
            )

        time.sleep(5)
        
if __name__ == "__main__":

    run_mobile_dashboard()