from database import init_db
from database import add_detection
from recognition import detect_faces


def main():

    init_db()

    image = "test_images/test.jpg"

    faces_found = detect_faces(image)

    add_detection(image, faces_found)

    print("Image:", image)
    print("Faces Found:", faces_found)
    print("Detection saved to database.")


if __name__ == "__main__":
    main()

#Part of Email-to-MMS Gateway#
import asyncio
import cv2
from alerts import broadcast_alert

async def handle_security_event(frame, detected_name, confidence):
    if detected_name == "Unknown":
        snapshot_path = "captures/stranger_latest.jpg"
        cv2.imwrite(snapshot_path, frame)

        # Broadcasts text + photo to every number in ALERT_RECIPIENT_PHONES
        await broadcast_alert(
            subject="PRIVISIGHT ALERT",
            message_body=f"Stranger detected! Confidence: {confidence}%.",
            image_path=snapshot_path
        )
    else:
        # Broadcasts text-only to every number in ALERT_RECIPIENT_PHONES
        await broadcast_alert(
            subject="PRIVISIGHT NOTICE",
            message_body=f"Known user verified: {detected_name} ({confidence}%)."
        )
