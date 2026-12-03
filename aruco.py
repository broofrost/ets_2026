import cv2

CAMERA_INDEX = 0
ARUCO_DICT = cv2.aruco.DICT_4X4_50 # арука маркеры вида квадратов 4 на 4 (от 0 до 49)


def main():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    
    if not cap.isOpened():
        print(f"Ошибка: не удалось открыть камеру с индексом {CAMERA_INDEX}. Попробуйте 0.")
        return

    aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT) # загрузка словаря со  всеми готовыми арука маркерами в виде квадратов (до 49)
    parameters = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)

    print("Трансляция запущена. Нажмите клавишу 'q' (на английской раскладке) для выхода.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Не удалось получить кадр с камеры.")
            break

        corners, ids, rejected = detector.detectMarkers(frame)

        if ids is not None:
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)

            # .flatten() превращает ids в простой плоский список чисел независимо от версии OpenCV
            for marker_id, marker_corners in zip(ids.flatten(), corners):
                # reshape(4, 2) гарантирует таблицу из 4 углов (x, y)
                pts = marker_corners.reshape((4, 2))
                
                center_x = int(pts[:, 0].mean())
                center_y = int(pts[:, 1].mean())

                cv2.circle(frame, (center_x, center_y), 5, (0, 0, 255), -1)
                
                text = f"ID: {marker_id} ({center_x}, {center_y})"
                cv2.putText(frame, text, (center_x - 40, center_y - 20), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        cv2.imshow('ArUco Detection', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
