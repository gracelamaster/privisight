
import asyncio
import os
import mimetypes
import logging
import aiosmtplib
import cv2
import json
from email.message import EmailMessage
from typing import Optional, List, Tuple
from dotenv import load_dotenv

# Load variables from .env file
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("privisight_alerts")

# MMS Gateway Mapping for US Carriers
MMS_CARRIER_MAP = {
    "att": "mms.att.net",
    "verizon": "vzwpix.com",
    "tmobile": "tmomail.net",
    "cricket": "mms.cricketwireless.net",
    "boost": "myboostmobile.com",
    "uscellular": "mms.uscc.net",
    "googlefi": "msg.fi.google.com",
}


def get_recipients_from_env() -> List[Tuple[str, str]]:
    """
    Parses comma-separated phones and carriers from .env.
    Returns a list of tuples: [('9035550199', 'att'), ('9035550123', 'verizon')]
    """
    raw_phones = os.getenv("ALERT_RECIPIENT_PHONES", "")
    raw_carriers = os.getenv("ALERT_RECIPIENT_CARRIERS", "")

    phones = [p.strip() for p in raw_phones.split(",") if p.strip()]
    carriers = [c.strip().lower() for c in raw_carriers.split(",") if c.strip()]

    if len(phones) != len(carriers):
        logger.error(
            f"Mismatched configuration: Found {len(phones)} phone(s) and {len(carriers)} carrier(s). "
            "Each phone number must have a corresponding carrier."
        )
        return []

    return list(zip(phones, carriers))

def capture_demo_snapshot():

    cap = cv2.VideoCapture(0)

    ret, frame = cap.read()

    cap.release()

    if not ret:

        return None

    os.makedirs(
        "captures",
        exist_ok=True
    )

    image_path = (
        "events/live_demo.jpg"
    )

    cv2.imwrite(
        image_path,
        frame
    )

    return image_path

async def send_single_mms(
    phone_number: str,
    carrier: str,
    subject: str,
    message_body: str,
    media_data: Optional[bytes] = None,
    media_filename: Optional[str] = None,
    maintype: Optional[str] = None,
    subtype: Optional[str] = None,
    sender_email: Optional[str] = None,
    app_password: Optional[str] = None,
) -> bool:
    """Dispatches a single MMS payload to an individual recipient."""
    sender = sender_email or os.getenv("SMTP_SENDER_EMAIL")
    password = app_password or os.getenv("SMTP_APP_PASSWORD")

    if not sender or not password:
        logger.error("Missing SMTP credentials in environment.")
        return False

    carrier_key = carrier.strip().lower()
    if carrier_key not in MMS_CARRIER_MAP:
        logger.error(f"Unsupported carrier '{carrier}' for phone {phone_number}.")
        return False

    # Normalize phone digits (10 digits)
    digits = "".join(filter(str.isdigit, phone_number))
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]

    recipient_gateway = "privisight.demo@gmail.com"

    # Build EmailMessage container
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient_gateway
    msg["Subject"] = subject
    msg.set_content(message_body)

    # Attach pre-read media if present
    if media_data and maintype and subtype and media_filename:
        msg.add_attachment(
            media_data,
            maintype=maintype,
            subtype=subtype,
            filename=media_filename
        )

    try:
        logger.info(f"Dispatching MMS to {recipient_gateway}...")
        res = await aiosmtplib.send(
            msg,
            hostname="smtp.gmail.com",
            port=587,
            username=sender,
            password=password,
            start_tls=True,
            timeout=15,
        )
        logger.info(f"Delivered to {recipient_gateway}: {res[1]}")
        return True
    except Exception as exc:
        logger.error(f"Failed to deliver to {recipient_gateway}: {exc}")
        return False


async def broadcast_alert(
    subject: str,
    message_body: str,
    image_path: Optional[str] = None,
    recipients: Optional[List[Tuple[str, str]]] = None,
) -> List[bool]:
    """
    Broadcasts an alert simultaneously to all configured recipients.
    Reads image from disk once into memory before fanning out concurrently.
    """
    targets = recipients if recipients is not None else get_recipients_from_env()

    if not targets:
        logger.warning("No valid recipients configured. Alert suppressed.")
        return []

    # Read image into memory once for all outbound messages
    media_data = None
    media_filename = None
    maintype, subtype = None, None

    if image_path:
        if os.path.exists(image_path):
            file_size_mb = os.path.getsize(image_path) / (1024 * 1024)
            if file_size_mb > 1.0:
                logger.warning(
                    f"File '{image_path}' is {file_size_mb:.2f} MB. "
                    "Carriers may drop MMS messages larger than 1 MB."
                )

            ctype, _ = mimetypes.guess_type(image_path)
            if ctype is None:
                ctype = "image/jpeg"
            maintype, subtype = ctype.split("/", 1)
            media_filename = os.path.basename(image_path)

            with open(image_path, "rb") as f:
                media_data = f.read()
            logger.info(f"Loaded '{media_filename}' for broadcast.")
        else:
            logger.warning(f"File '{image_path}' not found on disk. Falling back to text-only broadcast.")

    # Dispatch to all recipients concurrently
    tasks = [
        send_single_mms(
            phone_number=phone,
            carrier=carrier,
            subject=subject,
            message_body=message_body,
            media_data=media_data,
            media_filename=media_filename,
            maintype=maintype,
            subtype=subtype,
        )
        for phone, carrier in targets
    ]

    results = await asyncio.gather(*tasks)
    return results


def write_web_alert(
    message,
    image_path=None
):

    with open(
        "web_alerts.txt",
        "a"
    ) as f:

        f.write(
            json.dumps(
                {
                    "message": message,
                    "image": image_path
                }
            ) + "\n"
        )

# ================= Testing & Verification =================
if __name__ == "__main__":
    async def run_tests():
        # print("\n--- Testing Text-Only Broadcast ---")
        # await broadcast_alert(
        #     subject="PRIVISIGHT TEST ALERT",
        #     message_body="Daneil Morris detected. (98% match) at entryway."
        # )

        print("\n--- Testing Text + LIVE Snapshot Broadcast ---")
        # Ensure a test snapshot exists or set image_path to a valid path
        snapshot = capture_demo_snapshot()

        write_web_alert(
            "STRANGER DETECTED",
            snapshot
        )

        await broadcast_alert(
        subject="PRIVISIGHT ALERT",
        message_body="Stranger detected at entryway! Snapshot attached.",
        image_path=snapshot
    )

    asyncio.run(run_tests())
