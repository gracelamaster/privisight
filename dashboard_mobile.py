# dashboard_mobile.py

import sqlite3
import imaplib
import email
import os
import time
import asyncio

from dotenv import load_dotenv
from alerts import broadcast_alert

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


# ----------------------------------
# MENU BUILDERS
# ----------------------------------

def build_main_menu():

    return """
PRIVISIGHT DASHBOARD

1. Manage People
2. Manage Events
3. System Status
4. Exit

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

    return message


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

            Reply with:

            Person Name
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

        return (
            "MAIN",
            build_main_menu()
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

    if pending_action == "ADD_PERSON":

        clear_pending_action(
            sender
        )

        return (
            f"Person '{command}' "
            f"would be added.\n\n"
            f"(Database integration "
            f"coming next.)\n\n"
            f"{build_people_menu()}"
        )

    elif pending_action == "RENAME_PERSON":

        clear_pending_action(
            sender
        )

        return (
            f"Rename request:\n"
            f"{command}\n\n"
            f"{build_people_menu()}"
        )

    elif pending_action == "DELETE_PERSON":

        clear_pending_action(
            sender
        )

        return (
            f"Delete request:\n"
            f"{command}\n\n"
            f"{build_people_menu()}"
        )

    elif pending_action == "VIEW_EVENT":

        clear_pending_action(
            sender
        )

        return (
            f"Event requested:\n"
            f"{command}\n\n"
            f"{build_events_menu()}"
        )

    elif pending_action == "DELETE_EVENT":

        clear_pending_action(
            sender
        )

        return (
            f"Delete Event:\n"
            f"{command}\n\n"
            f"{build_events_menu()}"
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

    sender = msg["From"]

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

        time.sleep(15)
        
if __name__ == "__main__":

    run_mobile_dashboard()