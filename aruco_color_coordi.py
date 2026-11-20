import cv2
import numpy as np

cap = cv2.VideoCapture(2)

# Настройка детектора ArUco-маркеров (словарь 4x4)
aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
aruco_params = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(aruco_dict, aruco_params)

# Точная геометрия маркеров относительно сетки клеток (X: 0..9 столбцы, Y: 0..6 ряды)
# Выверено по оригинальному чертежу поля:
# - правый верхний угол id 27 находится чуть левее линии 0 и ниже линии A
# - левый верхний угол id 28 находится у линии 8
# - правый нижний угол id 29 находится выше линии E у столбца отбоя
S = 0.72
WORLD_MARKERS = {
    27: np.array([[-0.08 - S, -0.08], [-0.08, -0.08], [-0.08, -0.08 - S], [-0.08 - S, -0.08 - S]], dtype=np.float32),
    28: np.array([[8.0, -0.08], [8.0 + S, -0.08], [8.0 + S, -0.08 - S], [8.0, -0.08 - S]], dtype=np.float32),
    29: np.array([[9.18, 6.0 + S], [9.18 + S, 6.0 + S], [9.18 + S, 6.0], [9.18, 6.0]], dtype=np.float32)
}

ROW_NAMES = ['A', 'B', 'V', 'G', 'D', 'E']

MIN_AREA = 450
MAX_AREA = 15000

# Диапазоны 6 цветов в HSV (настроены в том числе под матовые/пастельные шашки)
COLOR_RANGES = {
    'Red': [
        (np.array([0, 95, 65], dtype=np.uint8), np.array([10, 255, 255], dtype=np.uint8)),
        (np.array([170, 95, 65], dtype=np.uint8), np.array([179, 255, 255], dtype=np.uint8))
    ],
    'Yellow': [
        (np.array([18, 70, 80], dtype=np.uint8), np.array([36, 255, 255], dtype=np.uint8))
    ],
    'Green': [
        (np.array([40, 60, 55], dtype=np.uint8), np.array([85, 255, 255], dtype=np.uint8))
    ],
    'Blue': [
        (np.array([92, 65, 50], dtype=np.uint8), np.array([122, 255, 255], dtype=np.uint8))
    ],
    'Purple': [
        (np.array([123, 35, 55], dtype=np.uint8), np.array([150, 255, 255], dtype=np.uint8))
    ],
    'Pink': [
        (np.array([151, 45, 80], dtype=np.uint8), np.array([169, 255, 255], dtype=np.uint8))
    ]
}

BOX_COLORS = {
    'Red': (0, 0, 255),
    'Yellow': (0, 255, 255),
    'Green': (0, 255, 0),
    'Blue': (255, 0, 0),
    'Purple': (211, 0, 148),
    'Pink': (180, 105, 255)
}

kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))

# Заранее создаем массив всех 54 центров клеток в координатах сетки поля
GRID_CENTERS = []
GRID_LABELS = []
for r in range(6):
    for c in range(9):
        GRID_CENTERS.append([c + 0.5, r + 0.5])
        GRID_LABELS.append(f"{ROW_NAMES[r]}{c}")
GRID_CENTERS = np.array([GRID_CENTERS], dtype=np.float32) # форма (1, 54, 2)

while cap.isOpened() and (cv2.waitKey(1) & 0xFF != ord('q')):
    ret, frame = cap.read()
    if not ret:
        break

    # 1. Ищем ArUco-маркеры и находим обратную матрицу H_inv (из сетки поля в пиксели кадра)
    corners, ids, _ = detector.detectMarkers(frame)
    H_inv = None
    found_count = 0

    if ids is not None:
        src_pts = []
        dst_pts = []
        for marker_corners, marker_id in zip(corners, ids.flatten()):
            if marker_id in WORLD_MARKERS:
                src_pts.extend(marker_corners[0])
                dst_pts.extend(WORLD_MARKERS[marker_id])
                found_count += 1

        if len(src_pts) >= 8:
            # Переводим координаты из сетки поля (dst) в пиксели кадра (src)
            H_inv, _ = cv2.findHomography(np.array(dst_pts, dtype=np.float32),
                                          np.array(src_pts, dtype=np.float32))
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)

    # Статус распознавания поля
    status_text = f"Field: OK ({found_count} markers)" if H_inv is not None else "Field: NOT FOUND"
    status_color = (0, 200, 0) if H_inv is not None else (0, 0, 255)
    cv2.putText(frame, status_text, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)

    # Проецируем все 54 центра клеток на изображение с камеры
    pixel_centers = None
    if H_inv is not None:
        pixel_centers = cv2.perspectiveTransform(GRID_CENTERS, H_inv)[0] # 54 точки (x, y) в пикселях

    # 2. Ищем все цветные шашки в кадре
    blurred = cv2.GaussianBlur(frame, (7, 7), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    detected_checkers = [] # список найденных контуров: (color_name, cnt, rect)

    for color_name, ranges in COLOR_RANGES.items():
        mask = None
        for lower, upper in ranges:
            current_mask = cv2.inRange(hsv, lower, upper)
            mask = current_mask if mask is None else cv2.bitwise_or(mask, current_mask)

        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if MIN_AREA < area < MAX_AREA:
                x, y, w, h = cv2.boundingRect(cnt)
                aspect_ratio = float(w) / h
                if 0.65 < aspect_ratio < 1.35:
                    detected_checkers.append((color_name, cnt, (x, y, w, h)))

    # 3. Проверяем каждую из 54 точек поля: перекрыта ли она шашкой
    occupied_cells = {} # индекс точки -> (color_name, label)

    if pixel_centers is not None:
        for idx, (px, py) in enumerate(pixel_centers):
            pt = (float(px), float(py))
            is_covered = False

            for color_name, cnt, _ in detected_checkers:
                # Проверяем, попадает ли центр клетки внутрь контура шашки (с небольшим допуском 3 px)
                if cv2.pointPolygonTest(cnt, pt, True) >= -3.0:
                    occupied_cells[idx] = (color_name, GRID_LABELS[idx])
                    is_covered = True
                    break

            # Если точка свободна — рисуем на ней голубой прицел
            if not is_covered:
                cv2.circle(frame, (int(px), int(py)), 4, (255, 220, 0), -1)

    # 4. Отрисовываем рамки вокруг шашек и закрашиваем перекрытые центры
    for color_name, cnt, (x, y, w, h) in detected_checkers:
        box_color = BOX_COLORS[color_name]
        coord_label = ""

        # Проверяем, какую именно точку накрыла эта шашка
        if pixel_centers is not None:
            for idx, (occ_color, cell_name) in occupied_cells.items():
                px, py = pixel_centers[idx]
                if occ_color == color_name and cv2.pointPolygonTest(cnt, (float(px), float(py)), True) >= -3.0:
                    coord_label = f" {cell_name}"
                    # Закрашиваем перекрытый центр цветом шашки с белой окантовкой
                    cv2.circle(frame, (int(px), int(py)), 6, (255, 255, 255), -1)
                    cv2.circle(frame, (int(px), int(py)), 4, box_color, -1)
                    break

        # Если поле найдено, но шашка лежит мимо центров (например, справа на столе) — подписываем only если она на поле
        cv2.drawContours(frame, [cnt], -1, box_color, 2)
        cv2.rectangle(frame, (x, y), (x + w, y + h), box_color, 2)
        cv2.putText(frame, f"{color_name}{coord_label}", (x, max(15, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, box_color, 2)

    cv2.imshow('Board Checkers', frame)

cap.release()
cv2.destroyAllWindows()
