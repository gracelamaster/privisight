# Email compatible dashboard engine
# Instead of printing menus and calling input(),
# this file returns menu text and processes email replies.

import sqlite3
import imaplib
import email
import time
import asyncio
from alerts import broadcast_alert

DB_PATH = "data/faces.db"

USER_STATES = {}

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

    body = ""

    if msg.is_multipart():

        for part in msg.walk():

            if (
                part.get_content_type()
                == "text/plain"
            ):

                body = (
                    part.get_payload(
                        decode=True
                    )
                    .decode()
                )

                break

    else:

        body = (
            msg.get_payload(
                decode=True
            )
            .decode()
        )

    mail.logout()

    return sender, body


def get_connection():

    return sqlite3.connect(
        DB_PATH
    )


# -------------------------
# MENU BUILDERS
# -------------------------

def build_main_menu():

    return """
PRIVISIGHT DASHBOARD

1. Manage People
2. Manage Events
3. System Status
4. Exit

> Selection:
"""


def build_people_menu():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            PersonID,
            Name
        FROM People
        ORDER BY PersonID
        """
    )

    rows = cursor.fetchall()

    conn.close()

    message = "\nMANAGE PEOPLE\n"
    message += "---------------\n"

    if len(rows) == 0:

        message += "\nNo People Found\n"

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

> Selection:
"""

    return 

async def send_menu(
    body
):

    await broadcast_alert(

        subject=
        "PRIVISIGHT DASHBOARD",

        message_body=body
    )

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

            response = (
                process_email(
                    sender,
                    command
                )
            )

            asyncio.run(

                send_menu(
                    response
                )
            )

        time.sleep(15)

if __name__ == "__main__":

    run_mobile_dashboard()