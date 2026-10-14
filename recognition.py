import os


def detect_faces(image_path):
    """
    Placeholder until running on Raspberry Pi.
    """

    if not os.path.exists(image_path):
        raise FileNotFoundError(image_path)

    return 1