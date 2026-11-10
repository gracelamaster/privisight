import asyncio
import os

from send_mms_alert import send_mms


def send_event_alert(
    event_id,
    image_path,
    person_name=None,
    motion_score=None
):

    if person_name:

        body = (
            f"PRIVISIGHT EVENT #{event_id}\n"
            f"Person: {person_name}\n"
            f"Motion Score: {motion_score}"
        )

    else:

        body = (
            f"PRIVISIGHT EVENT #{event_id}\n"
            "Unknown Person"
        )

    asyncio.run(

        send_mms(

            recipient_num=os.getenv(
                "ALERT_RECIPIENT_PHONE"
            ),

            carrier=os.getenv(
                "ALERT_CARRIER"
            ),

            subject="PRIVISIGHT ALERT",

            body_text=body,

            media_path=image_path
        )
    )