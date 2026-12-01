"""
detector.py

Privisight motion detector.

Features:
- Motion detection
- Rolling snapshot buffer
- Event image creation
- Face recognition
- Detection database logging
- Alert cooldown protection
- Clean camera release on shutdown
"""

import cv2

from datetime import datetime, timedelta

from database import add_recognition_detection
from rolling_buffer import RollingSnapshotBuffer
from event_manager import EventManager
from recognize_face import recognize_face


# -----------------------------
# Configuration
# -----------------------------

EVENT_THRESHOLD = 2500
MOTION_DISPLAY_THRESHOLD = 500
PIXEL_THRESHOLD = 25
ALERT_COOLDOWN_SECONDS = 30


# -----------------------------
# Initialize Components
# -----------------------------

buffer = RollingSnapshotBuffer(
    max_frames=90
)

event_manager = EventManager(
    snapshot_buffer=buffer
)

camera = cv2.VideoCapture(0)

ret, previous_frame = camera.read()

if not ret:

    camera.release()

    raise RuntimeError(
        "Unable to access camera."
    )


last_alert = datetime.min


# -----------------------------
# Main Detection Loop
# -----------------------------

try:

    while True:

        ret, frame = camera.read()

        if not ret:

            print(
                "[CAMERA] Frame capture failed."
            )

            continue

        gray_previous = cv2.cvtColor(
            previous_frame,
            cv2.COLOR_BGR2GRAY
        )

        gray_current = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        difference = cv2.absdiff(
            gray_previous,
            gray_current
        )

        difference = cv2.GaussianBlur(
            difference,
            (21, 21),
            0
        )

        _, thresh = cv2.threshold(
            difference,
            PIXEL_THRESHOLD,
            255,
            cv2.THRESH_BINARY
        )

        motion_score = cv2.countNonZero(
            thresh
        )

        # if motion_score > MOTION_DISPLAY_THRESHOLD:

        #     print(
        #         f"[MOTION] Score: {motion_score}"
        #     )

        success, encoded = cv2.imencode(
            ".jpg",
            frame
        )

        if success:

            buffer.add_frame(
                encoded.tobytes(),
                motion_score
            )

        now = datetime.utcnow()

        cooldown_expired = (
            now - last_alert
        ) >= timedelta(
            seconds=ALERT_COOLDOWN_SECONDS
        )

        if (
            motion_score > EVENT_THRESHOLD
            and cooldown_expired
        ):

            event_id, image_path = (
                event_manager.create_event(
                    motion_score
                )
            )

            # print(
            #     "\n[EVENT] Motion Detected"
            # )

            # print(
            #     f"[EVENT] ID: {event_id}"
            # )

            # print(
            #     f"[EVENT] Motion Score: "
            #     f"{motion_score}"
            # )

            # print(
            #     f"[EVENT] Snapshot Saved: "
            #     f"{image_path}"
            # )

            try:

                result = recognize_face(
                    image_path
                )

                if result:

                    detection_id = (
                        add_recognition_detection(
                            event_id=event_id,
                            person_id=result[
                                "person_id"
                            ],
                            confidence=result[
                                "confidence"
                            ]
                        )
                    )

                    print(
                        f"[EVENT] Person: "
                        f"{result['name']}"
                    )

                    print(
                        f"[EVENT] Confidence: "
                        f"{result['confidence']:.2%}"
                    )

                    print(
                        f"[EVENT] Detection ID: "
                        f"{detection_id}"
                    )

                else:

                    print(
                        "[EVENT] Unknown Person"
                    )

            except Exception as exc:

                print(
                    f"[RECOGNITION ERROR] "
                    f"{exc}"
                )

            last_alert = now

            buffer.clear()

        previous_frame = frame

except KeyboardInterrupt:

    print(
        "\nDetector stopped."
    )

finally:

    camera.release()

    print(
        "Camera released."
    )