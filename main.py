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