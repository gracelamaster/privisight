import cv2
import face_recognition

cap = cv2.VideoCapture(0)

ret, frame = cap.read()

cv2.imwrite("capture.jpg",frame)
print("Saved capture.jpg")

print("ret =", ret)

if ret:
	print("Frame shape:",frame.shape)
else:
	print("Camera capture failed")
	exit()

rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)

faces=face_recognition.face_locations(rgb)

print("Faces found:", len(faces))

cap.release()
