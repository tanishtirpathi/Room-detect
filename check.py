import cv2

def test_camera(index):
    cap = cv2.VideoCapture(index)

    if not cap.isOpened():
        print(f"❌ Camera {index} open nahi ho raha")
        return

    print(f"✅ Camera {index} opened")

    while True:
        ret, frame = cap.read()
        if not ret:
            print(f"❌ Camera {index} frame nahi de raha")
            break

        cv2.putText(
            frame,
            f"CAMERA INDEX: {index}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

        cv2.imshow(f"Camera {index}", frame)

        # press Q to close current camera
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

# ---- RUN TEST ----
test_camera(0)
test_camera(1)