# rolling_buffer.py

# Provides a rolling in-memory frame buffer for Privisight.

# Purpose:
# - Store recent camera frames
# - Associate each frame with a motion score
# - Return the frame with the highest motion
# - Clear the buffer after an event

from collections import deque


class SnapshotFrame:

    def __init__(
        self,
        image_bytes,
        motion_score
    ):

        self.image_bytes = image_bytes

        self.motion_score = motion_score


class RollingSnapshotBuffer:

    def __init__(
        self,
        max_frames=90
    ):

        self.max_frames = max_frames

        self.frames = deque(
            maxlen=max_frames
        )

    def add_frame(
        self,
        image_bytes,
        motion_score
    ):

        # Add a frame to the rolling buffer.

        frame = SnapshotFrame(
            image_bytes=image_bytes,
            motion_score=motion_score
        )

        self.frames.append(
            frame
        )

    def get_best_frame(
        self
    ):
        # Returns the frame with the highest motion score.

        if len(self.frames) == 0:

            return None

        return max(
            self.frames,
            key=lambda frame: frame.motion_score
        )

    def clear(
        self
    ):
        # Clears the buffer after an event.

        self.frames.clear()

    def frame_count(
        self
    ):
    
        # Returns current frame count.
    
        return len(
            self.frames
        )

    def is_empty(
        self
    ):
        # Returns True if buffer is empty.

        return len(
            self.frames
        ) == 0
