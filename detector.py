The file is suppossed to manage the actual dectection portion of the camera and registering it as an event, I had copilot add in a cooldown as well so the systems not constantly flagged when someone is actually standing there 

"""
detector.py

Simple motion detector for Privisight.

Features:
- Motion detection
- Rolling snapshot buffer
- Event image creation
- Alert cooldown protection
"""

import cv2

from datetime import datetime, timedelta

from rolling_buffer import RollingSnapshotBuffer
from event_manager import EventManager


# -----------------------------
# Configuration
# -----------------------------

EVENT_THRESHOLD = 5000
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
    raise RuntimeError(
        "Unable to access camera."
    )


# Last alert timestamp
last_alert = datetime.min


# -----------------------------
# Main Detection Loop
# -----------------------------

while True:

    ret, frame = camera.read()

    if not ret:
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
        25,
        255,
        cv2.THRESH_BINARY
    )

    motion_score = cv2.countNonZero(
        thresh
    )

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

        print(
            "\n[EVENT] Motion Detected"
        )

        print(
            f"[EVENT] ID: {event_id}"
        )

        print(
            f"[EVENT] Motion Score: "
            f"{motion_score}"
        )

        print(
            f"[EVENT] Snapshot Saved: "
            f"{image_path}"
        )

        # -------------------------------------------------
        # Future Workflow
        #
        # recognize_face(image_path)
        # ↓
        # create_detection()
        # ↓
        # send_event_alert()
        #
        # -------------------------------------------------

        last_alert = now

        buffer.clear()

    previous_frame = frame